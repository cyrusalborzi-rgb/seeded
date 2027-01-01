"""
SEEDED — page tournoi (mode "tableau publié")
==============================================
Calcule les chances de chaque joueur d'atteindre chaque tour, en tenant compte
des matchs déjà joués, puis écrit :
  outputs/<tournoi>.csv    -> les chiffres
  outputs/<tournoi>.html   -> la page web brute (à ouvrir dans ton navigateur)

UTILISATION
-----------
1) Le jour du tirage : remplir un fichier tableaux/<tournoi>.csv avec 2 colonnes
   position,joueur   (position 1 = tout en haut du tableau officiel)
   - un qualifié pas encore connu :  Qualifier
   - une exemption (tournois 250/500) :  BYE
2) Lancer :
   python3 tournoi.py --tableau tableaux/ao2027.csv --nom "Australian Open 2027" --surface Hard --bo 5
3) Chaque soir : re-télécharger les données TennisMyLife (les résultats du jour
   sont dans ongoing_tourneys.csv) et relancer la même commande.
   La colonne "+/-" montre l'évolution des chances de titre depuis la dernière mise à jour.

Démo sur un tournoi passé (rejoué "comme si") :
   python3 tournoi.py --exporter-tableau 2026-580 --sortie tableaux/ao2026.csv
   python3 tournoi.py --tableau tableaux/ao2026.csv --nom "Australian Open 2026" \\
       --surface Hard --bo 5 --id 2026-580 --tours-joues R128
"""

import argparse, html, json, os, re, unicodedata
from datetime import datetime
from difflib import get_close_matches
from pathlib import Path

import numpy as np
import pandas as pd
from seeded_model import load_matches, build_bracket, simulate_draw, clean_minutes, bo3_to_bo5, PROB_SLOPE
from seeded_rating import SeededRating, to_100
from page_tournoi import build_page

from paths import DATA, OUT, STATE, TOURNAMENTS
import archive
ROUNDS = ["R128", "R64", "R32", "R16", "QF", "SF", "F"]
CIRCUIT = "atp"        # "wta" avec --circuit wta (fichiers *_wta.csv)


# ------------------------------------------------------------------ outils
def norm(name):
    s = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z ]", "", s.lower().replace("-", " ")).strip()


def slug(text):
    s = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def raw_files(year):
    return ([DATA / f"{year}_wta.csv", DATA / "wta_ongoing_tourneys.csv"] if CIRCUIT == "wta"
            else [DATA / f"{year}.csv", DATA / "ongoing_tourneys.csv",
                  DATA / f"{year}_challenger.csv", DATA / "challenger_ongoing_tourneys.csv"])   # point 17 : Challengers aussi


def read_raw(tourney_id):
    """Tous les matchs (forfaits compris) d'un tournoi, depuis les fichiers bruts."""
    year = tourney_id[:4]
    frames = []
    for f in raw_files(year):
        if f.exists():
            d = pd.read_csv(f, dtype={"winner_id": str, "loser_id": str, "tourney_level": str})
            frames.append(d[d.tourney_id == tourney_id])
    raw = pd.concat(frames).drop_duplicates(["round", "winner_id", "loser_id"])
    return raw[raw["round"].isin(ROUNDS)]


def find_by_players(names, start):
    """Point 17 : retrouve le tournoi dans nos fichiers de résultats à partir des joueurs du tableau (les noms de
    tournoi diffèrent d'une source à l'autre). Tournoi commencé à ±3 jours de la date prévue, au moins 4 joueurs en commun.
    (7/12 : ±10 jours faisait prendre le tournoi de la SEMAINE D'AVANT, qui a souvent 4 joueurs en commun → résultats faux.)"""
    want = {norm(n) for n in names if n}
    best, best_n = None, 0
    d0 = pd.Timestamp(start)
    for y in {d0.year, (d0 - pd.Timedelta(days=3)).year}:
        for f in raw_files(y):
            if not f.exists():
                continue
            d = pd.read_csv(f, usecols=["tourney_id", "tourney_date", "round", "winner_name", "loser_name"], dtype=str)
            d = d[d["round"].isin(ROUNDS)]
            dt = pd.to_datetime(d.tourney_date, format="%Y%m%d", errors="coerce")
            d = d[(dt - d0).abs() <= pd.Timedelta(days=3)]
            for tid, g in d.groupby("tourney_id"):
                n = len(want & ({norm(x) for x in g.winner_name} | {norm(x) for x in g.loser_name}))
                if n > best_n:
                    best, best_n = str(tid), n
    return best if best_n >= 4 else None


def ms_raw(path, bracket, draw_names):
    """Point 17 : résultats tirés du tableau Matchstat, quand le tournoi n'est pas (encore) dans nos fichiers.
    Mêmes colonnes que read_raw ; les joueurs sont ceux du tableau (même position → même joueur)."""
    res = json.loads(Path(path).read_text())
    pid = {}
    for p, n in zip(bracket, draw_names):
        if p is not None:
            pid.setdefault(norm(n), p)
    rows = [{"round": r, "winner_id": pid.get(norm(w)), "loser_id": pid.get(norm(l)), "winner_name": w, "loser_name": l,
             "score": sc, "minutes": None, "winner_rank": np.nan, "loser_rank": np.nan, "winner_ioc": None, "loser_ioc": None}
            for r, w, l, sc, _ in res]
    raw = pd.DataFrame(rows, columns=["round", "winner_id", "loser_id", "winner_name", "loser_name", "score", "minutes",
                                      "winner_rank", "loser_rank", "winner_ioc", "loser_ioc"])
    return raw.dropna(subset=["winner_id", "loser_id"])


def ms_days(path):
    """Point 14 : jour de chaque match d'après les résultats du tableau Matchstat (tour, vainqueur, perdant, score, date)."""
    try:
        res = json.loads(Path(path).read_text())
    except Exception:
        return {}
    return {(norm(w), norm(l)): str(d)[:10] for r, w, l, sc, d in res if d and len(str(d)) >= 10}


def tml_day(v):
    """Date AAAAMMJJ d'une ligne TennisMyLife → AAAA-MM-JJ (dans les fichiers « en cours », c'est le jour du match)."""
    try:
        s = str(int(float(v)))
        return f"{s[:4]}-{s[4:6]}-{s[6:8]}" if len(s) == 8 else None
    except (TypeError, ValueError):
        return None


def find_tourney_id(nom):
    """Cherche le tournoi en cours portant ce nom (sans l'année)."""
    f = DATA / ("wta_ongoing_tourneys.csv" if CIRCUIT == "wta" else "ongoing_tourneys.csv")
    if not f.exists():
        return None
    d = pd.read_csv(f, dtype={"tourney_level": str})
    base = norm(re.sub(r"\d{4}", "", nom))
    hit = d[d.tourney_name.map(norm) == base]
    return None if hit.empty else str(hit.tourney_id.iloc[0])


# ------------------------------------------------------------ export démo
def export_draw(tourney_id, path):
    raw = read_raw(tourney_id)
    names = dict(zip(raw.winner_id, raw.winner_name)) | dict(zip(raw.loser_id, raw.loser_name))
    order = build_bracket(raw)
    Path(path).parent.mkdir(exist_ok=True)
    pd.DataFrame({"position": range(1, len(order) + 1),
                  "joueur": [names.get(p, "BYE") if p else "BYE" for p in order]}
                 ).to_csv(path, index=False)
    print(f"Tableau exporté : {path} ({len(order)} positions)")


# ------------------------------------------------------- correspondance noms
def match_players(draw, model, matches):
    """Associe chaque nom du tableau à un joueur connu de la base."""
    # nom -> joueur ; en cas d'homonymes (ex. deux "Martin Damm"), on garde
    # celui qui a joué le plus récemment
    seen = pd.concat([
        matches[["winner_id", "winner_name", "tourney_date"]].set_axis(["id", "name", "date"], axis=1),
        matches[["loser_id", "loser_name", "tourney_date"]].set_axis(["id", "name", "date"], axis=1)])
    seen = seen.sort_values("date").drop_duplicates("id", keep="last")
    seen["n"] = seen.name.map(norm)
    by_norm = dict(zip(seen.n, seen.id))          # trié par date : le plus récent gagne
    # variante "J. Sinner" / "Sinner J."
    by_short = {}
    for n, pid in by_norm.items():
        parts = n.split()
        if len(parts) >= 2:
            by_short.setdefault(f"{parts[0][0]} {parts[-1]}", pid)
    # 1/1 : « Leylah Annie Fernandez » (Canada) était prise pour « Lya Fernandez » (Mexique), même initiale et même nom.
    # L'initiale seule ne sert plus qu'aux noms vraiment abrégés ; pour un nom complet, en dernier recours et avec le pays.
    all_short, ioc = {}, {}
    for n, pid in by_norm.items():
        parts = n.split()
        if len(parts) >= 2:
            all_short.setdefault(f"{parts[0][0]} {parts[-1]}", {})[pid] = n
    for c in ("winner", "loser"):
        if f"{c}_ioc" in matches:
            k = matches.dropna(subset=[f"{c}_ioc"])
            ioc.update(zip(k[f"{c}_id"], k[f"{c}_ioc"].astype(str)))
    pays = list(draw.pays.fillna("").astype(str)) if "pays" in draw else [""] * len(draw)

    bracket, unknown, n_q = [], [], 0
    for name, cc in zip(draw.joueur, pays):
        n = norm(name)
        if n in ("bye", ""):
            bracket.append(None); continue
        if n in ("qualifier", "q", "lucky loser", "ll", "tbd"):
            n_q += 1
            pid = f"QUALIF-{n_q}"
            model.names[pid] = f"Qualifier {n_q}"
            bracket.append(pid); continue
        pid = by_norm.get(n)
        if pid is None:
            parts = n.split()
            if len(parts) >= 2 and min(len(parts[0]), len(parts[-1])) == 1:      # « J. Sinner », « Sinner J. »
                pid = by_short.get(f"{parts[0][0]} {parts[-1]}") or by_short.get(f"{parts[-1][0]} {parts[0]}")
        if pid is None:
            close = get_close_matches(n, by_norm.keys(), n=1, cutoff=0.85)
            pid = by_norm[close[0]] if close else None
        if pid is None and len(n.split()) >= 2:      # 17/12 : mots dans un autre ordre + une lettre près (« Fitriadi M Rifqi » = « M Rifki Fitriadi »)
            srt = lambda x: " ".join(sorted(x.split()))
            by_sorted = {}
            for k, v in by_norm.items():
                by_sorted.setdefault(srt(k), set()).add(v)
            close = get_close_matches(srt(n), by_sorted.keys(), n=2, cutoff=0.9)
            if close and len(by_sorted[close[0]]) == 1 and (len(close) == 1 or by_sorted[close[1]] == by_sorted[close[0]]):
                pid = next(iter(by_sorted[close[0]]))
        if pid is None:      # point 17 : nom plus long ou plus court selon la source (« Daniel Merida Aguilar » / « Daniel Merida »)
            tk = set(n.split())
            cand = {k: by_norm[k] for k in by_norm if len(tk) >= 2 and len(k.split()) >= 2
                    and (set(k.split()) <= tk or tk <= set(k.split()))}
            if len(set(cand.values())) > 1:      # plusieurs candidats : celui qui partage le plus de mots (« Luis Carlos Alvarez » plutôt que « Carlos Alvarez »)
                best = max(len(set(k.split()) & tk) for k in cand)
                top = {v for k, v in cand.items() if len(set(k.split()) & tk) == best}
                if len(top) > 1 or best < 3:
                    print(f"  nom ambigu « {name} » : {', '.join(sorted(cand))[:200]}")
                cand = {k: v for k, v in cand.items() if len(set(k.split()) & tk) == best} if len(top) == 1 and best >= 3 else {}
            pid = next(iter(set(cand.values()))) if len(set(cand.values())) == 1 else None
        if pid is None and len(n.split()) >= 2:      # même initiale et même nom : seulement si un seul joueur colle (pays compris)
            parts = n.split()
            c_ = all_short.get(f"{parts[0][0]} {parts[-1]}", {})
            same = {p for p in c_ if cc and ioc.get(p) == cc}
            from difflib import SequenceMatcher
            near = {p for p, k in c_.items() if SequenceMatcher(None, k, n).ratio() >= 0.7}
            pid = next(iter(same)) if len(same) == 1 else next(iter(near)) if not same and len(near) == 1 and len(c_) == 1 else None
        if pid is not None and by_norm.get(n) != pid:
            print(f"Nom rapproché : {name} ({cc}) = {model.names.get(pid, pid)} ({ioc.get(pid, '?')})")
        if pid is None:
            pid = f"NOUVEAU-{n}"
            model.names[pid] = name
            unknown.append(name)
        bracket.append(pid)
    return bracket, unknown


def qualifier_rating(model, matches, surface, level="G"):
    """Note "typique" d'un qualifié : médiane des qualifiés des 8 derniers Grands Chelems
    (point 17 : des 8 derniers tournois du même niveau pour un ATP 250/500, un Masters ou un Challenger)."""
    g = matches[(matches.tourney_level == level) & (matches.source == "main")]
    if g.empty:
        g = matches[(matches.tourney_level == "G") & (matches.source == "main")]
    recent = g[g.tourney_id.isin(g.tourney_id.drop_duplicates().tail(8))]
    ids = set(recent.loc[recent.winner_entry == "Q", "winner_id"]) | \
          set(recent.loc[recent.loser_entry == "Q", "loser_id"])
    vals = [model.rating(p, surface) for p in ids]
    return float(np.median(vals)) if vals else 1800.0



# ------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description="Seeded – page tournoi")
    ap.add_argument("--tableau", help="CSV position,joueur")
    ap.add_argument("--nom", default="Tournament")
    ap.add_argument("--surface", default="Hard", choices=["Hard", "Clay", "Grass", "Indoor"])   # Indoor = dur en salle (point 26)
    ap.add_argument("--bo", type=int, default=3, choices=[3, 5])
    ap.add_argument("--id", help="identifiant TennisMyLife du tournoi (sinon détecté)")
    ap.add_argument("--tours-joues", help='démo : ne prendre que ces tours, ex. R128,R64 ("aucun" = avant tournoi)')
    ap.add_argument("--sims", type=int, default=50_000)
    ap.add_argument("--exporter-tableau", help="démo : exporter le tableau d'un tournoi passé")
    ap.add_argument("--sortie", default="tableaux/tableau.csv")
    ap.add_argument("--circuit", default="atp", choices=["atp", "wta"])
    ap.add_argument("--debut", help="point 17 : date de début prévue (AAAA-MM-JJ) → tournoi retrouvé par ses joueurs")
    ap.add_argument("--resultats", help="point 17 : résultats Matchstat (JSON) si le tournoi n'est pas dans nos fichiers")
    ap.add_argument("--niveau", default="G", help="point 17 : niveau des qualifiés de référence (G, M, A, C…)")
    a = ap.parse_args()
    global CIRCUIT
    CIRCUIT = a.circuit

    if a.exporter_tableau:
        export_draw(a.exporter_tableau, a.sortie); return

    OUT.mkdir(exist_ok=True)
    SUFX = "-wta" if CIRCUIT == "wta" else ""
    draw = pd.read_csv(a.tableau).sort_values("position")
    year = int(re.search(r"\d{4}", a.nom).group()) if re.search(r"\d{4}", a.nom) else datetime.now().year

    print("Chargement des matchs…")
    matches = load_matches(DATA, 1995, year, tour=CIRCUIT)
    tid = a.id or (find_by_players(draw.joueur, a.debut) if a.debut else find_tourney_id(a.nom))
    if a.debut:
        print("Tournoi dans nos fichiers :", tid or "pas encore (résultats Matchstat)")

    engine = SeededRating()
    day0 = engine.fit(matches, stop_before_tourney=tid)   # niveaux au début du tableau principal
    model = engine.view(day0, tid)
    bracket, unknown = match_players(draw, model, matches)
    if unknown:
        print("⚠ Joueurs inconnus de la base (note de départ 1500) :", ", ".join(unknown))
    if tid:   # point 17 : place de qualifié encore vide dans le tableau, alors que le qualifié a déjà joué chez notre source
        r0 = read_raw(tid)
        if a.tours_joues:
            r0 = r0[r0["round"].isin(a.tours_joues.split(","))]
        # 3/12 : même joueur écrit autrement selon la source (« Demetris Azoides » / « Dimitris Azoidis »,
        # « Paulo Andre Saraiva Dos Santos » / …) : ses résultats ne trouvaient pas sa place dans le tableau.
        # Les résultats du tournoi font foi : un joueur des résultats absent du tableau prend la place dont le nom
        # lui ressemble le plus, si ce joueur du tableau n'apparaît dans aucun résultat.
        from difflib import SequenceMatcher
        rn = dict(zip(r0.winner_id, r0.winner_name)) | dict(zip(r0.loser_id, r0.loser_name))
        dn = list(draw.joueur)
        for rid, rname in rn.items():
            if rid in bracket:
                continue
            best, sc = None, 0.0
            for i, b in enumerate(bracket):
                if not b or str(b).startswith("QUALIF-") or b in rn or i >= len(dn):
                    continue
                x, y = norm(rname), norm(dn[i])
                r = SequenceMatcher(None, x, y).ratio()
                if x.split() and y.split() and x.split()[-1] == y.split()[-1]:
                    r = max(r, 0.8)                                     # même nom de famille
                if r > sc:
                    best, sc = i, r
            if best is not None and sc >= 0.75:
                print(f"Joueur reconnu d'après les résultats : {dn[best]} = {rname}")
                bracket[best] = rid; model.names[rid] = rname
        inb = set(bracket)
        r1 = f"R{len(bracket)}"                                # 1er tour du tableau (R32 pour 32 places…)
        for w, l, wn, ln_, rd in zip(r0.winner_id, r0.loser_id, r0.winner_name, r0.loser_name, r0["round"]):
            for me, other, oname in ((w, l, ln_), (l, w, wn)):
                if me in inb and other not in inb:
                    j = bracket.index(me) ^ 1                  # son adversaire du 1er tour
                    if j < len(bracket) and isinstance(bracket[j], str) and bracket[j].startswith("QUALIF-"):
                        bracket[j] = other; model.names[other] = oname; inb.add(other)
                        print(f"Qualifié placé d'après les résultats : {oname}")
                    # 9/12 (cas La Paz : « Felipe De Dios bat Nicolas Jarry ») : un repêché (LL) a pris la place d'un joueur
                    # retiré après notre relevé du tableau → au 1er tour, l'inconnu prend la place de l'adversaire prévu,
                    # si celui-ci n'a aucun résultat dans le tournoi.
                    elif rd == r1 and j < len(bracket) and bracket[j] and bracket[j] not in rn and bracket[j] != "BYE":
                        old = model.names.get(bracket[j], bracket[j])
                        bracket[j] = other; model.names[other] = oname; inb.add(other)
                        print(f"Remplaçant placé d'après les résultats : {oname} (à la place de {old})")

    q_rating = qualifier_rating(model, matches, a.surface, a.niveau)
    override = {p: q_rating for p in bracket if p and p.startswith("QUALIF-")}
    real = [p for p in dict.fromkeys(bracket) if p and not p.startswith("QUALIF-")]
    note0 = {p: float(to_100(model.display_level(p, a.surface))) for p in real}   # note au début du tournoi

    # Résultats déjà joués
    played, n_played, last_round = [], 0, None
    if tid:
        raw = read_raw(tid)
        if a.tours_joues:   # "aucun" = comme avant le 1er match
            raw = raw[raw["round"].isin(a.tours_joues.split(","))]
        played = list(zip(raw.winner_id, raw.loser_id))
        n_played = len(played)
        in_draw = set(bracket)
        orphans = [(w, l) for w, l in played if w not in in_draw or l not in in_draw]
        if orphans:
            names = dict(zip(raw.winner_id, raw.winner_name)) | dict(zip(raw.loser_id, raw.loser_name))
            print("⚠ Résultats dont un joueur n'est pas reconnu dans ton tableau (vérifie l'orthographe) :")
            for w, l in orphans:
                print(f"   {names.get(w, w)} bat {names.get(l, l)}")
        if n_played:
            last_round = max(raw["round"], key=ROUNDS.index)
        # Point 7 : les notes vivent pendant le tournoi. Chaque match déjà joué met à jour les niveaux
        # (Elo + domination + rythme), exactement comme pour nos prédictions match par match.
        # Backtest 2012-26 : neutre en Grand Chelem (-0,1 ‰ de log-loss), mieux ailleurs (+1,5 ‰, 12 années sur 15).
        done = matches[(matches.tourney_id == tid) & (matches.source == "main")]
        if a.tours_joues:
            done = done[done["round"].isin(a.tours_joues.split(","))]
        day_now = day0
        for r in done.sort_values(["day", "round_order"]).itertuples(index=False):
            engine.update(r)
            day_now = max(day_now, r.day)
        if len(done):
            model = engine.view(day_now, tid)
        # 7/12 : forfaits que TennisMyLife n'enregistre pas (ex. Jarry à Bogota, Vasilev à Hersonissos) : on les prend dans
        # les résultats Matchstat du tableau (match sans score ou W/O) → le joueur n'apparaît plus « encore en lice ».
        # Aucun effet sur les notes (elles viennent de load_matches, qui ignore les forfaits).
        if a.resultats and Path(a.resultats).exists() and not a.tours_joues:
            msr = ms_raw(a.resultats, bracket, list(draw.joueur))
            have, lost = {frozenset(x) for x in played}, {l for _, l in played}
            wo_ = msr[msr.apply(lambda r: frozenset((r.winner_id, r.loser_id)) not in have and r.loser_id not in lost
                                and (not (r.score if isinstance(r.score, str) else "").strip()
                                     or any(k in r.score.upper() for k in ("W/O", "WO", "WALK", "DEF"))), axis=1)] if len(msr) else msr
            if len(wo_):
                wo_ = wo_.assign(score="W/O", minutes=None)
                raw = pd.concat([raw, wo_], ignore_index=True)
                played += list(zip(wo_.winner_id, wo_.loser_id))
                n_played = len(played)
                last_round = max(raw["round"], key=ROUNDS.index)
                print(f"Forfait(s) repris de Matchstat : {len(wo_)}")
    elif a.resultats and Path(a.resultats).exists():          # point 17 : résultats du tableau Matchstat
        raw = ms_raw(a.resultats, bracket, list(draw.joueur))
        played = list(zip(raw.winner_id, raw.loser_id))
        n_played = len(played)
        if n_played:
            last_round = max(raw["round"], key=ROUNDS.index)
        day_now = day0
    else:
        day_now = day0

    sim = simulate_draw(model, bracket, a.surface, best_of=a.bo, n_sims=a.sims,
                        played=played, ratings_override=override)

    # infos joueurs : classement ATP + pays (ceux du tournoi s'il a commencé,
    # sinon les plus récents)
    info = {}
    for side in ("winner", "loser"):
        d = matches.dropna(subset=[f"{side}_rank"])[[f"{side}_id", f"{side}_rank", f"{side}_ioc", "tourney_date"]]
        for pid, rk, ioc, dt in d.itertuples(index=False):
            if pid not in info or dt >= info[pid][2]:
                info[pid] = (rk, ioc, dt)
    if tid:
        for side in ("winner", "loser"):
            for pid, rk, ioc in read_raw(tid)[[f"{side}_id", f"{side}_rank", f"{side}_ioc"]].itertuples(index=False):
                info[pid] = (rk, ioc, 99999999)
    if "pays" in draw.columns:                                 # point 17 : pays donné par le tableau Matchstat (nouveaux venus)
        for p, c in zip(bracket, draw.pays):
            if p and isinstance(c, str) and c and (p not in info or not isinstance(info[p][1], str) or not info[p][1]):
                info[p] = (info.get(p, (np.nan,))[0], c, info.get(p, (0, 0, 0))[2])
    sim["atp"] = sim.id.map(lambda p: info.get(p, (np.nan,))[0])
    sim["ioc"] = sim.id.map(lambda p: info.get(p, (None, ""))[1])
    losers = {l for _, l in played}
    sim["alive"] = ~sim.id.isin(losers)

    # évolution depuis la dernière mise à jour
    hist_path = STATE / f"{slug(a.nom)}{SUFX}_historique.json"
    hist = json.loads(hist_path.read_text()) if hist_path.exists() else {}
    previous = [int(k) for k in hist if int(k) < n_played]
    if previous:
        prev = hist[str(max(previous))]
        sim["delta"] = [t - prev[p] if p in prev else np.nan for p, t in zip(sim.player, sim.Titre)]
    else:
        sim["delta"] = np.nan
    hist[str(n_played)] = dict(zip(sim.player, sim.Titre.round(3)))
    if not os.environ.get("SEEDED_NO_HIST"):                   # outil de démo des archives : ne touche pas à l'historique
        hist_path.write_text(json.dumps(hist))

    sim = sim.sort_values(["alive", "Titre"], ascending=[False, False]).reset_index(drop=True)
    etat = ("before the first ball" if n_played == 0 else
            f"{n_played} matches played (through {last_round})")
    fr_names = {"Australian Open": "Open d'Australie", "Roland Garros": "Roland-Garros", "French Open": "Roland-Garros"}
    nom_fr = a.nom
    for en, fr in fr_names.items():
        nom_fr = nom_fr.replace(en, fr)
    meta = {"nom": a.nom, "nom_l": {"en": a.nom, "fr": nom_fr}, "maj_iso": datetime.now().isoformat(timespec="minutes"),
            "maj": datetime.now().strftime("%d %b %Y, %H:%M"), "etat": etat, "n_played": n_played,
            "last_round": last_round, "sims": a.sims, "tid": str(tid) if tid else None}

    # ---- point 16 : archives publiques (vraies prédictions seulement ; jamais pour un tournoi rejoué en démo)
    arch_env, arch_path = os.environ.get("SEEDED_ARCHIVE"), None
    played_r = list(zip(raw["round"], raw.winner_id, raw.loser_id)) if n_played else []
    names_all = (dict(zip(raw.winner_id, raw.winner_name)) | dict(zip(raw.loser_id, raw.loser_name)) if n_played else {}) \
        | dict(zip(sim.id, sim.player))
    if (arch_env or not a.tours_joues) and not os.environ.get("SEEDED_ARCHIVE_OFF"):
        arch_path = Path(arch_env) if arch_env else STATE / f"archive{'_wta' if CIRCUIT == 'wta' else ''}.json"
        try:
            known = slug(a.nom) + SUFX in json.loads(arch_path.read_text()).get("tournaments", {})
        except (OSError, ValueError):
            known = False
        if not known and sim.alive.sum() <= 1:               # point 17 : tableau découvert une fois le tournoi fini → aucune vraie prédiction à archiver
            arch_path = None
        by_title = sim.sort_values("Titre", ascending=False)
    _unc = lambda q: model.unc(q) if hasattr(model, "unc") and not str(q).startswith("QUALIF-") and q not in (override or {}) else 0.0   # point 8b
    if arch_path:
        archive.update(arch_path, slug(a.nom) + SUFX,
                       {"name": a.nom, "name_fr": nom_fr, "circuit": CIRCUIT, "surface": a.surface, "bo": a.bo, "year": year},
                       bracket, played_r, names_all,
                       lambda x, y: (lambda p_: float(bo3_to_bo5(np.array([p_]))[0]) if a.bo == 5 else p_)(
                           1.0 / (1.0 + 10 ** ((model.rating(y, a.surface) - model.rating(x, a.surface)) * PROB_SLOPE.get(CIRCUIT, 1.0) / 400.0
                                              / np.sqrt(1.0 + _unc(x) + _unc(y))))),   # comme le simulateur (+ point 8b)
                       [[str(n), round(float(t_), 1)] for n, t_ in zip(by_title.player, by_title.Titre)], n_played)

    cols = ["player", "ioc", "atp", "elo"] + [c for c in ["R64", "R32", "R16", "QF", "SF", "F", "Titre"]
                                               if c in sim.columns] + ["delta", "alive"]
    sim[cols].round(2).to_csv(OUT / f"{slug(a.nom)}{SUFX}.csv", index=False)
    # ---- données de la page (rendue en JavaScript, avec le simulateur "What if")
    size = len(bracket)
    n_rounds = int(np.log2(size))
    count_label = {64: "R64", 32: "R32", 16: "R16", 8: "QF", 4: "SF", 2: "F", 1: "Titre"}
    S = sim.set_index("id")
    ids = [p for p in dict.fromkeys(bracket) if p is not None]
    idx = {p: i for i, p in enumerate(ids)}
    def num(v):
        return None if pd.isna(v) else round(float(v), 3)
    players = [{"name": str(S.at[p, "player"]), "ioc": __import__("flags").fix_ioc(str(S.at[p, "player"]), str(S.at[p, "ioc"] or "") if pd.notna(S.at[p, "ioc"]) else "") or "",
                "atp": None if pd.isna(S.at[p, "atp"]) else int(S.at[p, "atp"]),
                "level": round(float(S.at[p, "elo"]) * PROB_SLOPE.get(CIRCUIT, 1.0), 2),   # point 16f : niveau prêt pour le calcul des % (calibré)
                "u": round(_unc(p), 3),                                                       # point 8b : incertitude (RD²)
                "delta": num(S.at[p, "delta"]),
                "note": round(float(to_100(model.display_level(p, a.surface))), 1) if not p.startswith("QUALIF-") else round(float(to_100(S.at[p, "elo"])), 1),
                "note0": round(note0[p], 1) if p in note0 else None,
                "n14": engine.n_rhythm(p, day_now, tid) if not p.startswith("QUALIF-") else 0,
                "reach": [100.0] + [round(float(S.at[p, count_label[size >> k]]), 3) for k in range(1, n_rounds + 1)]}
               for p in ids]
    played_js = []
    court = {}       # point 23 : temps passé sur le court dans ce tournoi (info brute, abandons compris)
    msd = ms_days(a.resultats) if a.resultats and Path(a.resultats).exists() else {}
    if n_played:
        for r in raw.itertuples(index=False):
            if r.winner_id in idx and r.loser_id in idx:
                mn = clean_minutes(getattr(r, "minutes", None), a.bo)
                # point 14 : jour du match (date Matchstat du tableau, sinon date de la ligne TennisMyLife, sinon rien)
                day = msd.get((norm(str(r.winner_name)), norm(str(r.loser_name)))) or tml_day(getattr(r, "tourney_date", None))
                played_js.append([idx[r.winner_id], idx[r.loser_id], str(r.score), mn, day])
                if mn:
                    for p_ in (r.winner_id, r.loser_id):
                        court[p_] = court.get(p_, 0) + mn
    for p_, pl in zip(ids, players):
        pl["court"] = court.get(p_)
    if "tds" in draw.columns:                                  # point 17 : tête de série [1] et statut (Q, WC, LL…) du tableau officiel
        sd = {}
        for p_, s_, e_ in zip(bracket, draw.tds, draw.statut):
            if p_ and not str(p_).startswith("QUALIF-"):
                sd[p_] = (str(int(s_)) if pd.notna(s_) and str(s_).strip() not in ("", "nan") else None,
                          str(e_).strip() if pd.notna(e_) and str(e_).strip() not in ("", "nan") else None)
        for p_, pl in zip(ids, players):
            if p_ in sd:
                pl["seed"], pl["entry"] = sd[p_]
    data = {"meta": meta, "bo": a.bo, "wi_sims": 20000, "players": players,
            "bracket": [idx[p] if p is not None else -1 for p in bracket], "played": played_js}
    (OUT / f"{slug(a.nom)}{SUFX}.html").write_text(build_page(data, a.nom), encoding="utf-8")
    (OUT / f"{slug(a.nom)}{SUFX}_data.json").write_text(json.dumps(data))      # utilisé par la maquette
    print(f"\n{a.nom} — {etat}")
    print(sim[["player", "QF", "SF", "F", "Titre", "delta"]].head(10).round(1).to_string(index=False))
    print(f"\nPage écrite : {OUT / (slug(a.nom) + SUFX + '.html')}")


if __name__ == "__main__":
    main()
