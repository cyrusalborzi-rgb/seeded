"""
Point 17 — tableaux disponibles automatiquement.

Lit les tableaux relevés chez Matchstat par le robot (data/draws_{atp,wta}.json, cache privé, jamais commité) et,
pour chaque tournoi en cours, à venir ou fini depuis moins de VISIBLE_AFTER jours :
  1. écrit le tableau au format de tournoi.py (outputs/draws/<slug>.csv : position, joueur, pays)
     et les résultats déjà connus chez Matchstat (outputs/draws/<slug>_res.json) ;
  2. lance tournoi.py (chances de chaque joueur à chaque tour, simulateur « Et si ? », archives publiques) ;
     tournoi.py retrouve le tournoi dans nos fichiers de résultats par ses joueurs et prend nos résultats s'il y en a ;
  3. écrit l'index des tableaux du site (outputs/draws_index.json).
Jamais bloquant : un tableau en échec est simplement absent du site.
"""
import json, re, subprocess, sys, unicodedata
from datetime import date
from pathlib import Path

from paths import DATA, OUT, STATE

VISIBLE_AFTER = 14      # 18/12 (Cyrus) : un tableau reste 2 semaines sur la page Tableaux après la finale (avant : 10 jours)
SIMS = 50_000           # simulations par tableau (comme dans la Méthodologie)
SURF = {"hard": "Hard", "clay": "Clay", "grass": "Grass", "i.hard": "Indoor", "carpet": "Indoor", "i.carpet": "Indoor"}
SIZE_ROUND = {64: "R128", 32: "R64", 16: "R32", 8: "R16", 4: "QF", 2: "SF", 1: "F"}


def slug(text):
    s = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def _losers(dt, res):
    """7/12 : joueurs éliminés = perdants de nos résultats + perdants des matchs que Matchstat connaît mais que nos
    résultats n'ont pas, quand Matchstat les donne sans score ou avec W/O / abandon (forfait jamais joué : ex. Jarry
    à Bogota, déclaré forfait en quarts). Renvoie (ensemble des perdants, [(perdant, vainqueur, 'wo'|'ret')])."""
    P = dt["players"]
    idx = {slug(p["name"]): i for i, p in enumerate(P)}
    lost = {x[1] for x in dt["played"]}
    have = {frozenset(x[:2]) for x in dt["played"]}
    wo = []
    for r in res or []:
        iw, il = idx.get(slug(r[1])), idx.get(slug(r[2]))
        if iw is None or il is None or frozenset((iw, il)) in have or il in lost:
            continue
        sc = str(r[3] or "").upper()
        if not sc.strip() or any(k in sc for k in ("W/O", "WO", "WALK", "DEF", "RET", "ABD")):
            wo.append((il, iw, "ret" if ("RET" in sc or "ABD" in sc) else "wo"))
            lost.add(il)
    return lost, wo


def category(tier, tour):
    t = str(tier or "").lower()
    if "grand slam" in t:
        return "G"
    if "1000" in t or "masters" in t:
        return "M"
    if "500" in t:
        return "500"
    if "challenger" in t:
        return "C"
    return "250"


def short_name(name):
    """« Rolex Paris Masters - Paris » → « Paris » ; « Bogota Challenger » → « Bogota » ; « French Open - Paris » → « Roland-Garros »."""
    n = str(name or "").strip()
    big = {"australian open": "Australian Open", "french open": "Roland Garros", "roland garros": "Roland Garros",
           "wimbledon": "Wimbledon", "us open": "US Open"}
    for k, v in big.items():
        if n.lower().startswith(k):
            return v
    if " - " in n:
        n = n.rsplit(" - ", 1)[1]
    n = re.sub(r"\s*\bchallenger\b.*$", "", n, flags=re.I)
    n = re.sub(r"\s+\d+$", "", n)            # « Hersonissos 5 » → « Hersonissos »
    return n.strip() or str(name)


def one(tour, eid, ev, today):
    rows = ev.get("rows") or []
    if not rows:
        return None
    rids = sorted({r[1] for r in rows if r[1] is not None and r[1] >= 4})
    if not rids:
        return None
    r1 = sorted([r for r in rows if r[1] == rids[0]], key=lambda r: r[0] or 0)
    size = 2 * len(r1)
    if size not in (8, 16, 32, 64, 128) or len({r[0] for r in r1}) != len(r1):
        print(f"  {ev['name']} : tableau incomplet ({len(r1)} matchs au 1er tour) → ignoré"); return None
    lab = {rid: SIZE_ROUND.get(sum(1 for r in rows if r[1] == rid)) for rid in rids}

    def nm(s):
        if not s or not s[0] or s[5] or s[0] == "TBA":
            return "Qualifier"
        return s[0]
    def cell(s):                                              # nom, pays, tête de série, statut (Q, WC, LL, PR, SE, ALT)
        if not s or nm(s) == "Qualifier":
            return ("Qualifier", "", "", "")
        return (nm(s), s[4] or "", s[2] or "", s[3] or "")
    pos = []
    for r in r1:
        a, b = r[2], r[3]
        isb = lambda s: not s or not s[0] or str(s[0]).strip().lower() == "bye"
        if r[7] or isb(b) or (a and a[0] and isb(a)):         # exemption (bye)
            # 1/1 : dans le bas de chaque partie du tableau, l'exemption est écrite AVANT la tête de série
            # (Brisbane dames : 8 têtes de série perdues, dont Andreeva et Pegula) → on garde l'ordre de la source
            pos += [("BYE", "", "", ""), cell(b)] if isb(a) and not isb(b) else [cell(a), ("BYE", "", "", "")]
        else:
            pos += [cell(a), cell(b)]
    # 1/1 : garde-fou, mieux vaut ne rien montrer qu'un tableau faux (place vide, ou tête de série 1 à 4 absente)
    vide = [i for i in range(0, len(pos), 2) if all(str(c[0]).strip().lower() == "bye" for c in pos[i:i + 2])]
    tds = {str(c[2]) for c in pos if c[2]}
    manque = [k for k in "1234" if tds and k not in tds]
    if vide or len(manque) > 1:
        print(f"  {ev['name']} ({tour.upper()}) : tableau incohérent ({len(vide)} place(s) vide(s), têtes de série absentes : {manque}) → ignoré"); return None
    # résultats connus chez Matchstat (simple, hors exemptions) : tour, vainqueur, perdant, score, date
    res = []
    for r in rows:
        if r[1] not in lab or not r[4] or r[7] or not r[2] or not r[3] or not r[2][0] or not r[3][0]:
            continue
        w, l = (r[2], r[3]) if r[4] == r[2][1] else (r[3], r[2])
        if w[0] == "TBA" or l[0] == "TBA":
            continue
        res.append([lab[r[1]], w[0], l[0], r[5], r[6]])
    cat = category(ev.get("tier"), tour)
    year = int(ev["d"][:4])
    city = short_name(ev["name"])
    # 3/12 : « Hersonissos 4 » et « Hersonissos 5 » (deux semaines de suite) donnaient le même nom et la même adresse :
    # le 2e écrasait le 1er. Le numéro de l'épreuve est gardé pour les Challengers.
    num = re.search(r"\s(\d+)\s*(?:challenger\b.*)?$", str(ev["name"]).split(" - ")[-1].strip(), flags=re.I)
    nom = f"{city} {year}" if cat != "C" else f"{city}{' ' + num.group(1) if num else ''} Challenger {year}"
    suf = "-wta" if tour == "wta" else ""
    sl = slug(nom) + suf
    d = OUT / "draws"
    d.mkdir(parents=True, exist_ok=True)
    with open(d / f"{sl}.csv", "w", encoding="utf-8") as f:
        f.write("position,joueur,pays,tds,statut\n")
        for i, (n, c, s, e) in enumerate(pos, 1):
            f.write(f'{i},"{n}",{c},{s},{e}\n')
    (d / f"{sl}_res.json").write_text(json.dumps(res, ensure_ascii=False))
    surface = SURF.get(str(ev.get("court") or "").lower(), "Hard")
    bo = 5 if cat == "G" and tour == "atp" else 3
    args = [sys.executable, "tournoi.py", "--tableau", str(d / f"{sl}.csv"), "--nom", nom, "--surface", surface,
            "--bo", str(bo), "--circuit", tour, "--debut", ev["d"], "--resultats", str(d / f"{sl}_res.json"),
            "--niveau", cat, "--sims", str(SIMS)]
    env = dict(__import__("os").environ)
    if cat == "C":                       # Challengers : pas dans les archives publiques (circuit principal seulement)
        env["SEEDED_ARCHIVE_OFF"] = "1"
    done_f = d / f"{sl}_done.txt"                             # tournoi fini et déjà calculé : rien ne bouge plus
    _complete = lambda dt: len([i for i in range(len(dt["players"])) if i not in _losers(dt, res)[0]]) == 1
    cached = json.loads((d / f"{sl}_data.json").read_text()) if (d / f"{sl}_data.json").exists() else None
    mark = ev.get("fetched", "") + "|wo1"          # 7/12 : « |wo1 » force un dernier recalcul des tableaux finis (forfaits)
    if ev.get("final") and done_f.exists() and done_f.read_text() == mark and cached and _complete(cached):
        data, note = cached, ["déjà calculé"]
    else:                     # (3/12 : un tableau fini mais incomplet chez nous — nom mal reconnu — est recalculé)
        p = subprocess.run(args, cwd=Path(__file__).parent, capture_output=True, text=True, env=env)
        if p.returncode:
            print(f"  {nom} ({tour.upper()}) : échec du calcul\n{p.stdout[-600:]}{p.stderr[-900:]}"); return None
        note = [l.strip() for l in p.stdout.splitlines() if l.startswith(("Tournoi dans nos fichiers", "⚠", "Nom rapproché")) or " bat " in l]   # + le détail des résultats non reconnus
        data_f = OUT / f"{slug(nom)}{suf}_data.json"
        data = json.loads(data_f.read_text())
        (d / f"{sl}_data.json").write_text(data_f.read_text())
        for x in (data_f, OUT / f"{slug(nom)}{suf}.html", OUT / f"{slug(nom)}{suf}.csv"):
            x.unlink(missing_ok=True)                        # tout vit dans outputs/draws/
        if ev.get("final") and _complete(data):              # marqué « fini » seulement s'il reste un seul joueur en lice
            done_f.write_text(mark)
    pl = data["players"]
    lost, wo_ = _losers(data, res)
    alive = [i for i in range(len(pl)) if i not in lost]
    fav = max(alive or range(len(pl)), key=lambda i: pl[i]["reach"][-1])
    champ = alive[0] if len(alive) == 1 and data["meta"]["n_played"] else None
    # 5/12 (Cyrus) : un joueur sorti sur FORFAIT ou ABANDON n'a pas été battu dans le jeu → « Notre favori » non compté
    out = {}
    for r_ in data["played"]:
        s_ = str(r_[2] if len(r_) > 2 else "").upper()
        if any(k in s_ for k in ("W/O", "WO", "DEF", "ABN")):
            out[pl[r_[1]]["name"]] = "wo"
        elif any(k in s_ for k in ("RET", "ABD")):
            out[pl[r_[1]]["name"]] = "ret"
    for il, iw, k in wo_:                                    # 7/12 : forfaits absents de nos résultats (cas Jarry à Bogota)
        out.setdefault(pl[il]["name"], k)
    ends = max([r[6] for r in rows if r[6]] or [ev["d"]])
    print(f"  {nom} ({tour.upper()}, {surface}, {size} places) : {len(res)} résultat(s) Matchstat · " + " · ".join(note))
    return {"slug": sl, "circ": tour, "name": nom, "city": city, "tid": data["meta"].get("tid"), "cat": cat, "surface": surface, "size": size, "start": ev["d"],
            "last": ends, "final": bool(ev.get("final")) and champ is not None, "n_played": data["meta"]["n_played"],
            "fav": [pl[fav]["name"], pl[fav]["ioc"], round(pl[fav]["reach"][-1], 1)],
            "champ": [pl[champ]["name"], pl[champ]["ioc"]] if champ is not None else None, "ms": eid,
            "cc": ev.get("cc") or "", "updated": data["meta"]["maj_iso"], "_out": out,
            "_lostn": {pl[i]["name"] for i in lost},                 # 9/12 : joueurs déjà éliminés (pour ✗ en direct)
            "wo": [[pl[il]["name"], pl[iw]["name"]] for il, iw, k in wo_],     # affiches jamais jouées (forfait), pour match_log
            "_names": {p["name"] for p in pl},
            "_full": not any(str(p["name"]).startswith("Qualifier") for p in pl),   # 8/12 : tableau complet (qualifiés placés)              # 8/12 : pour repérer un favori figé qui a quitté le tableau (forfait avant son 1er match)
            # 8/12 : joueurs qui ont VRAIMENT joué (un match avec un score, pas un forfait) et candidats d'un éventuel remplaçant
            "_played": {pl[i]["name"] for r_ in data["played"] for i in r_[:2]
                        if not any(k in str(r_[2] if len(r_) > 2 else "").upper() for k in ("W/O", "WO", "DEF", "ABN"))},
            "_pool": [(p["name"], p["ioc"], p.get("note0") if p.get("note0") is not None else p["note"])
                      for i, p in enumerate(pl) if i not in lost and not str(p["name"]).startswith("Qualifier ") and p["name"] != "BYE"],
            # candidat « notre favori » : meilleure note du tableau AU DÉBUT du tournoi (note0, jamais les résultats)
            "_cand": max(([p["name"], p["ioc"], p.get("note0") if p.get("note0") is not None else p["note"]]
                          for p in pl if not str(p["name"]).startswith("Qualifier ")), key=lambda c: c[2], default=None)}


def main():
    today = date.today()
    index = []
    # 3/12 (demande de Cyrus) : « Notre favori » de chaque tableau, FIGÉ la 1re fois que le robot voit le tableau (jamais réécrit,
    # fichier public comme les Archives). Choisi avec les notes du début du tournoi ; pas de favori pour un tableau déjà fini.
    from datetime import datetime, timezone
    pf = STATE / "draw_picks.json"
    picks = json.loads(pf.read_text()) if pf.exists() else {}
    n_new = 0
    for tour in ("atp", "wta"):
        f = DATA / f"draws_{tour}.json"
        if not f.exists():
            continue
        for eid, ev in json.loads(f.read_text()).items():
            last = max([r[6] for r in ev.get("rows") or [] if r[6]] or [ev["d"]])
            if ev.get("final") and (today - date.fromisoformat(last)).days > VISIBLE_AFTER:
                continue
            if not ev.get("final") and (today - date.fromisoformat(ev["d"])).days > 21:
                continue      # 15/12 (répétition 2027) : tableau jamais marqué fini (finale absente des relevés) → plus « en cours » au bout de 3 semaines
            try:
                x = one(tour, eid, ev, today)
            except Exception as e:                           # jamais bloquant
                print(f"  {ev.get('name')} : erreur {e}"); x = None
            if x:
                c, out_, names_ = x.pop("_cand", None), x.pop("_out", {}), x.pop("_names", set())
                lostn_ = x.pop("_lostn", set())
                played_, pool_, full_ = x.pop("_played", set()), x.pop("_pool", []), x.pop("_full", False)
                # 8/12 (règle de Cyrus) : « Notre favori » est désigné dès que le tableau est COMPLET (qualifiés placés), et au plus
                # tard au début du tournoi (jour d'ouverture, ou dès qu'un match est joué). Puis figé.
                due = full_ or today >= date.fromisoformat(x["start"]) or x["n_played"]
                if x["slug"] not in picks and not x["final"] and not ev.get("final") and c and due:
                    import flags
                    picks[x["slug"]] = {"fav": c[0], "iso": flags.iso_player(c[1] or "") or "", "note": round(float(c[2]), 1), "pre": not x["n_played"],
                                        "at": datetime.now(timezone.utc).isoformat(timespec="minutes")}
                    n_new += 1
                if x["slug"] in picks:
                    p_ = picks[x["slug"]]
                    gone = lambda n: bool(names_) and n not in names_
                    act = p_.get("repl") or p_                       # favori actuel (le remplaçant s'il y en a un)
                    o_ = out_.get(act["fav"]) or ("wo" if gone(act["fav"]) else None)
                    # 8/12 (règle de Cyrus) : favori forfait AVANT d'avoir joué un seul match (retiré du tableau, ou W/O à son
                    # 1er match) → remplacé par le meilleur joueur (notes du début du tournoi) parmi ceux qui n'ont pas encore
                    # joué, puis figé (et ainsi de suite si le remplaçant fait pareil). Le site affiche simplement le remplaçant
                    # (sans mention, choix de Cyrus) ; la trace reste dans state/draw_picks.json (public, champ « prev »).
                    # Forfait / abandon APRÈS au moins un match joué : « non compté », pas de remplaçant (5/12).
                    # 9/12 (règle revue par Cyrus, cas Jarry à La Paz, forfait le 3e jour) : on ne remplace QUE si le forfait
                    # tombe AVANT LE DÉBUT DU TOURNOI (aucun match du tableau joué, ou on est encore au plus tard le jour du
                    # début). Tournoi commencé → « forfait — non compté », comme un abandon, sans remplaçant.
                    avant = not x["n_played"] or today <= date.fromisoformat(x["start"])
                    if o_ == "wo" and act["fav"] not in played_ and not x["final"] and avant:
                        tried = {p_["fav"], *[q["fav"] for q in p_.get("prev", [])], act["fav"]}
                        cand = [q for q in pool_ if q[0] not in played_ and q[0] not in tried and q[2] is not None]
                        if cand:
                            import flags
                            b_ = max(cand, key=lambda q: q[2])
                            if "repl" in p_:
                                p_.setdefault("prev", []).append(p_["repl"])
                            p_["repl"] = {"fav": b_[0], "iso": flags.iso_player(b_[1] or "") or "", "note": round(float(b_[2]), 1),
                                          "pre": not x["n_played"], "at": datetime.now(timezone.utc).isoformat(timespec="minutes")}
                            n_new += 1
                            act, o_ = p_["repl"], None
                    # 9/12 (Cyrus) : favori battu sur le court → ✗ tout de suite, sans attendre la fin du tournoi
                    x["pick_ko"] = 1 if act["fav"] in lostn_ and not o_ else 0
                    if "repl" in p_:
                        x["pick"] = [act["fav"], act.get("iso", ""), act["at"], act.get("pre", False), o_, p_["fav"]]
                    else:
                        x["pick"] = [p_["fav"], p_.get("iso", ""), p_["at"], p_["pre"], o_]
                index.append(x)
    order = {"G": 0, "M": 1, "500": 2, "250": 3, "C": 4}
    index.sort(key=lambda x: (x["final"], order.get(x["cat"], 5), x["start"], x["name"]))
    (OUT / "draws_index.json").write_text(json.dumps(index, ensure_ascii=False))
    if n_new:
        pf.write_text(json.dumps(picks, ensure_ascii=False, indent=0))
    print(f"Notre favori : {n_new} nouveau(x) figé(s) ou remplaçant(s) · {len(picks)} au total"
          + "".join(f" · {k} : {v['fav']} → {v['repl']['fav']} (forfait avant le tournoi)" for k, v in picks.items() if "repl" in v))
    print(f"Tableaux sur le site : {len(index)}" + (" — " + ", ".join(f"{x['name']} ({x['circ'].upper()})" for x in index) if index else ""))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:                                   # jamais bloquant : le reste du site se met à jour quand même
        print("tableaux : erreur inattendue", e)
