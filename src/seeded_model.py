"""
SEEDED — modèle Elo par surface + simulateur de tableau
========================================================

Ce fichier contient tout le "moteur" :
  1. load_matches()      -> charge les CSV TennisMyLife (ATP + Challengers + qualifs)
  2. EloModel            -> calcule les notes Elo (globale + par surface)
  3. match_prob()        -> probabilité qu'un joueur batte un autre (BO3 ou BO5)
  4. build_bracket()     -> reconstruit l'ordre du tableau à partir des résultats
  5. simulate_draw()     -> joue le tableau 10 000 fois (Monte Carlo)

Données : TennisMyLife (stats.tennismylife.org) — sous licence (accord du 15/12/2026, crédit « Tennis data provided by TennisMyLife » + lien obligatoire).
"""

import re
from pathlib import Path
import numpy as np
import pandas as pd

# --------------------------------------------------------------------------
# 1. CHARGEMENT DES DONNÉES
# --------------------------------------------------------------------------

# Ordre des tours à l'intérieur d'un même tournoi (pour traiter les matchs
# dans l'ordre chronologique : qualifs, puis 1er tour, ..., puis finale)
ROUND_ORDER = {"Q1": 0, "Q2": 1, "Q3": 2, "Q4": 3, "R128": 10, "R64": 11,
               "R32": 12, "R16": 13, "RR": 14, "QF": 15, "SF": 16,
               "BR": 17, "F": 18, "ER": 9}

COLS = ["tourney_id", "tourney_name", "surface", "tourney_level",
        "tourney_date", "round", "best_of", "score",
        "winner_id", "winner_name", "winner_rank", "winner_ioc", "winner_entry",
        "loser_id", "loser_name", "loser_rank", "loser_ioc", "loser_entry",
        # stats de service (pour mesurer la domination au point près)
        "w_svpt", "w_1stWon", "w_2ndWon", "l_svpt", "l_1stWon", "l_2ndWon",
        # contexte du match (durée, salle)
        "minutes", "indoor",
        # point 8c : âge des joueurs au moment du match (prime de jeunesse dans les probabilités)
        "winner_age", "loser_age"]


# Point 26 : la source WTA ne dit pas si un tournoi se joue en salle → liste des tournois WTA en salle (dur).
# (nom exact dans les données ; années quand le tournoi a changé de lieu)
WTA_INDOOR = {"Antwerp", "Biel", "Cluj-Napoca", "Cluj-Napoca 2", "Copenhagen", "Courmayeur", "Katowice", "Limoges", "Linz",
              "Luxembourg", "Lyon", "Memphis", "Moscow", "Nur-Sultan", "Ostrava", "Paris", "Quebec City", "St. Petersburg",
              "Taipei", "Tallinn", "WTA Finals", "Shenzhen Finals", "Fort Worth Finals", "Riyadh Finals"}
WTA_INDOOR_YEARS = {"Budapest": range(2017, 2020), "Tournament of Champions": range(2012, 2016),
                    "WTA Championships": range(2011, 2014)}
# point 5 (1/12/2026) : sur gazon, la note surface emprunte 30 % à la note dur (surfaces rapides, saison de gazon très courte).
# Testé sur nos données (lab/clay_grass_test.py) : ATP meilleur sur 2012-17 / 2018-22 / 2023-26 (-0,3 / -1,6 / -3,9 ‰ de log-loss
# sur gazon) ; WTA pas régulier (+2,2 ‰ sur 2018-22) → ATP seulement. Terre battue : aucune variante meilleure → inchangé.
GRASS_HARD = {"atp": 0.3, "wta": 0.0}
CURRENT_TOUR = "atp"       # circuit chargé par le dernier load_matches (règle les réglages propres à un circuit)
# point 14e (1/12/2026, lab/ret_test.py) : un abandon compte à 50 % (Elo + domination du score joué avant l'abandon) ;
# log-loss 2012-17 / 2018-22 / 2023-26 : ATP −0,59 / −0,52 / −0,95 ‰, WTA −0,55 / −0,17 / −0,69 ‰ (25 % et 100 % moins bons).
RET_WEIGHT = 0.5
# + petit malus (points Elo) pour le 1er match d'un joueur après SON abandon : il gagne moins que prévu
# (ATP 52,4 % pour 55,6 % prévus ; WTA 53,3 % pour 59,5 %) ; en plus du 50 % : ATP −0,60 / −0,59 / −1,05 ‰, WTA −0,72 / −0,23 / −0,85 ‰.
RET_BACK = {"atp": 15.0, "wta": 30.0}
# Point 8c (v0.57, 9/12/2026) : jeunes et tendance récente, DANS LES PROBABILITÉS SEULEMENT (jamais dans les notes).
# logit(p) += βA·(A_a − A_b) + βT·(T_a − T_b) ; A = max(0, 23 − âge)/5 (jeunesse), T = évolution de l'Elo général sur
# ~180 jours /100 (tendance : β négatif, une forte hausse récente est un peu sur-cotée). β appris sur les 6 saisons
# d'avant (2020-2025, lab/young_test.py) — à réapprendre chaque janvier. WTA : rien tant que le point 6 n'est pas fait.
# WTA (v0.58, avec les WTA 125/ITF) : β appris sur 2019-2024 (dernière valeur du labo) — à réapprendre en janvier.
YOUNG = {"atp": (0.417, -0.063), "wta": (0.24, -0.035)}
BASE_SLOPE = {"atp": 1.0, "wta": 0.81}    # pente de calibration SANS incertitude (v0.39) : β du 8c appris avec elle, et Elo seul de comparaison
INDOOR_MIX = 0.5           # en salle : note surface = moitié dur, moitié salle (test 2012-26, cf. lab/indoor_test.py)


def is_indoor(row):
    """Match sur dur en salle (le Carpet est déjà rangé avec le dur)."""
    return row.surface == "Hard" and str(getattr(row, "indoor", "")) == "I"


def psurf(row):
    """Surface utilisée pour PRÉDIRE un match : « Indoor » pour le dur en salle."""
    return "Indoor" if is_indoor(row) else row.surface



# --------------------------------------------------------------------------
# Point 6 (9/12/2026) : résultats WTA 125 + ITF W100/W75 relevés chez Matchstat (data/ms_wta_extra.json, cache privé du
# robot, JAMAIS commité). Convertis au format de nos fichiers et comptés comme les Challengers côté ATP : ils font bouger
# les notes (poids « Challenger »), mais ne servent jamais à mesurer la précision du modèle (source ≠ "main").
# WTA_EXTRA : 0 = pas utilisés, 1 = tableaux principaux, 2 = + qualifications (réglé par les tests ; env SEEDED_WTA_EXTRA).
# --------------------------------------------------------------------------
import os as _os
import json as _json
import unicodedata as _ud
WTA_EXTRA = int(_os.environ.get("SEEDED_WTA_EXTRA", "1"))     # v0.58 en ligne (« go » de Cyrus, 9/12 18h36) : tableaux principaux
UNC_ON = int(_os.environ.get("SEEDED_UNC", "1"))              # point 8b : v0.59 en ligne (« go » de Cyrus, 10/12 11h35)
WTA_EXTRA_STATS = {}
MS_ROUND = {(0, 4): "R32", (0, 5): "R16", (0, 9): "QF", (0, 10): "SF", (0, 12): "F", (1, 1): "Q1", (1, 3): "Q2",
            (0, 3): "R64", (1, 2): "Q2"}
_MS_SURF = {"Clay": ("Clay", "O"), "Hard": ("Hard", "O"), "I.hard": ("Hard", "I"), "Grass": ("Grass", "O"), "Carpet": ("Hard", "I")}


def _nm(n):
    n = _ud.normalize("NFKD", str(n)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z ]", " ", n.replace("-", " ")).split()


def _ms_score(sc, rtype):
    sc, rt = str(sc or "").strip(), str(rtype or "").lower()
    if rt == "walkover" or sc.lower() in ("w/o", "wo"):
        return "W/O"
    if rt == "default":
        return "DEF"
    sc = re.sub(r"\s*ret\.?$", " RET", sc, flags=re.I)
    return sc + (" RET" if rt == "retired" and "RET" not in sc else "")


def wta_extra_frame(path, known, level_mode=None):
    """known : DataFrame de nos matchs WTA (noms + ids + pays) pour rapprocher les joueuses déjà connues.
    Renvoie (DataFrame au format de nos fichiers, stats du rapprochement)."""
    mode = WTA_EXTRA if level_mode is None else level_mode
    if not mode or not Path(path).exists():
        return None, {}
    res = _json.loads(Path(path).read_text()).get("res", {})
    full, short, first = {}, {}, {}
    for col in ("winner", "loser"):
        for n, i, c in zip(known[f"{col}_name"], known[f"{col}_id"], known.get(f"{col}_ioc", pd.Series(None, index=known.index))):
            t = _nm(n)
            if not t:
                continue
            full[" ".join(t)] = i
            short.setdefault((t[-1], t[0][0]), set()).add(i)
            first.setdefault(t[0], set()).add((i, tuple(t), c))
    cache, st = {}, {"connues": 0, "nouvelles": 0}

    def pid(name, msid, cc):
        if msid in cache:
            return cache[msid]
        t = _nm(name)
        i = full.get(" ".join(t))
        if i is None and len(t) >= 2:
            c = short.get((t[-1], t[0][0]), set())
            if len(c) == 1:
                i = next(iter(c))
        if i is None and len(t) >= 2:            # « Prénom Nom1 Nom2 » chez Matchstat, « Prénom Nom1 » chez nous (et inversement)
            c = {j for j, tt, cc_ in first.get(t[0], ()) if len(tt) >= 2 and (tt[-1] in t[1:] or t[-1] in tt[1:]) and (not cc or not cc_ or cc_ == cc)}
            if len(c) == 1:
                i = next(iter(c))
        st["connues" if i is not None else "nouvelles"] += 1
        cache[msid] = i if i is not None else f"MS{msid}"
        return cache[msid]

    rows = []
    for eid, t in res.items():
        surf, ind = _MS_SURF.get(t.get("court") or "Hard", ("Hard", "O"))
        lvl = "C"
        for r in t["m"]:
            q = int(r[9] or 0)
            if q and mode < 2:
                continue
            rd = MS_ROUND.get((q, r[1]))
            if rd is None:
                continue
            rows.append({"tourney_id": f"MS-{eid}", "tourney_name": t.get("name") or "", "surface": surf, "indoor": ind,
                         "tourney_level": lvl, "tourney_date": int(str(t["d"]).replace("-", "")), "match_num": 0,
                         "winner_id": pid(r[2], r[10], r[4]), "winner_name": r[2], "winner_ioc": r[4],
                         "loser_id": pid(r[3], r[11], r[5]), "loser_name": r[3], "loser_ioc": r[5],
                         "score": _ms_score(r[6], r[7]), "best_of": int(r[8] or 3), "round": rd,
                         "source": "quali" if q else "challenger", "ms_tier": t.get("tier") or "",
                         # vraie date du match (Matchstat la donne) → affichée sans « ≈ »
                         "mday": pd.Timestamp(r[0]).toordinal() if r[0] else None})
    try:                                   # drapeau de chaque tournoi WTA 125/ITF : pays donné par Matchstat
        import flags as _fl
        for t in res.values():
            k, iso = _fl._key(t.get("name") or ""), _fl.iso_player(t.get("cc"))
            if k and iso and k not in _fl.TOURNEYS:
                _fl.TOURNEYS[k] = iso
    except ImportError:
        pass
    return (pd.DataFrame(rows) if rows else None), st


def load_matches(data_dir="data", start_year=1995, end_year=2026, tour="atp"):
    """Charge tous les matchs ATP (circuit principal + Challengers + qualifs),
    ou WTA avec tour="wta" (circuit principal seulement : la source n'a pas les WTA 125 / ITF)."""
    global CURRENT_TOUR
    CURRENT_TOUR = tour
    data_dir = Path(data_dir)
    frames = []
    wta = tour == "wta"
    for year in range(start_year, end_year + 1):
        for path in ([data_dir / f"{year}_wta.csv"] if wta else
                     [data_dir / f"{year}.csv",
                     data_dir / f"{year}_challenger.csv",
                     data_dir / "atp_quali" / f"{year}_atp_quali.csv"]):
            if path.exists():
                df = pd.read_csv(path, usecols=lambda c: c in COLS,
                                 dtype={"winner_id": str, "loser_id": str, "tourney_level": str})
                df["source"] = ("challenger" if "challenger" in path.name
                                else "quali" if "quali" in path.name else "main")
                frames.append(df)
    # (3/12, répétition du passage à 2027 : un fichier de début d'année ne contient que des « 250 » → pandas les lisait
    #  comme des nombres et les filtres sur la catégorie, qui attendent du texte, ne les voyaient plus : catégorie lue en texte)
    # Tournois en cours (ex : ATP Finals cette semaine)
    for name, src in ([("wta_ongoing_tourneys.csv", "main")] if wta else
                      [("ongoing_tourneys.csv", "main"),
                       ("challenger_ongoing_tourneys.csv", "challenger")]):
        path = data_dir / name
        if path.exists():
            df = pd.read_csv(path, usecols=lambda c: c in COLS,
                             dtype={"winner_id": str, "loser_id": str, "tourney_level": str})
            df["source"] = src
            frames.append(df)

    m = pd.concat(frames, ignore_index=True)
    if wta:      # point 6 : WTA 125 / ITF (Matchstat), joueuses rapprochées de nos données par le nom
        ex, st_ = wta_extra_frame(data_dir / "ms_wta_extra.json", m)
        global WTA_EXTRA_STATS
        WTA_EXTRA_STATS = st_
        if ex is not None:
            m = pd.concat([m, ex], ignore_index=True)
    if wta:      # WTA 1000 = même rang que les Masters 1000 (poids un peu plus fort, comme côté ATP)
        m["tourney_level"] = m["tourney_level"].astype(str).replace({"1000": "M", "PM": "M", "P5": "M", "T1": "M"})
    m = m.drop_duplicates(subset=["tourney_id", "round", "winner_id", "loser_id"])

    # On retire les forfaits (W/O, le match n'a pas eu lieu) et les disqualifications (DEF).
    # Point 14e (1/12/2026) : les abandons (RET) sont GARDÉS, marqués ret = True ; ils comptent à moitié dans la note
    # (cf. RET_WEIGHT) et ne servent jamais à mesurer la précision du modèle.
    score = m["score"].fillna("")
    keep = ~score.str.contains("W/O|DEF|Def|unfinished|NA", regex=True) & (score.str.len() > 0)
    m = m[keep].copy()
    m["ret"] = m["score"].str.contains("RET", regex=False)

    # Surface : le "Carpet" (indoor) est rangé avec le dur
    if wta:      # point 26 : la source WTA n'a pas l'info salle/extérieur
        yr = pd.to_numeric(m["tourney_date"], errors="coerce") // 10000
        inn = m["tourney_name"].isin(WTA_INDOOR) | pd.Series([n in WTA_INDOOR_YEARS and y in WTA_INDOOR_YEARS[n] for n, y in zip(m["tourney_name"], yr)], index=m.index)
        m["indoor"] = np.where(inn | m.get("indoor", pd.Series(None, index=m.index)).astype(str).eq("I"), "I", "O")
    elif "indoor" not in m:
        m["indoor"] = None
    # (Carpet : testé comme « salle », moins bon → reste du dur seulement)
    m["surface"] = m["surface"].replace({"Carpet": "Hard"}).fillna("Hard")
    m["best_of"] = m["best_of"].fillna(3).astype(int)
    m["round_order"] = m["round"].map(ROUND_ORDER).fillna(9)
    m["dom"] = dominance(m)
    # date en "numéro de jour" pour mesurer les absences entre deux matchs
    m["day"] = pd.to_datetime(m["tourney_date"].astype(str), format="%Y%m%d").map(pd.Timestamp.toordinal)
    m = m.sort_values(["tourney_date", "tourney_id", "round_order"],
                      kind="stable").reset_index(drop=True)
    return m


def clean_minutes(minutes, best_of=3):
    """Durée d'un match en minutes, ou None si absente ou visiblement fausse (ex. 1356 min en Challenger)."""
    try:
        v = float(minutes)
    except (TypeError, ValueError):
        return None
    if v != v or v < 10 or v > (420 if int(best_of or 3) == 5 else 300):
        return None
    return int(round(v))


def _games_share(score):
    """Part des jeux gagnés par le vainqueur, à partir du score (ex. '6-4 7-6(5)')."""
    w = l = 0
    for s in str(score).split():
        m = re.match(r"(\d+)-(\d+)", s)
        if m:
            w, l = w + int(m.group(1)), l + int(m.group(2))
    return w / (w + l) if w + l else np.nan


def dominance(m):
    """
    Domination du vainqueur dans chaque match :
      - % de points gagnés quand les stats existent (le plus précis)
      - sinon % de jeux gagnés, ramené sur l'échelle des points
    """
    won = m.w_1stWon + m.w_2ndWon + (m.l_svpt - m.l_1stWon - m.l_2ndWon)
    total = m.w_svpt + m.l_svpt
    pts = (won / total).where((total > 20) & (won > 0))
    games = m.score.map(_games_share)
    # 1 jeu de plus en % ≈ moins d'écart en points : on comprime (pente mesurée : 0.44)
    approx = 0.5 + 0.44 * (games - 0.5)
    return pts.fillna(approx).clip(0.30, 0.85)


# --------------------------------------------------------------------------
# 2. MODÈLE ELO
# --------------------------------------------------------------------------

def expected(r_a, r_b):
    """Probabilité Elo que A batte B (sert aux MISES À JOUR des notes : jamais calibrée)."""
    return 1.0 / (1.0 + 10 ** ((r_b - r_a) / 400.0))


# point 16f (1/12/2026) : calibration des PROBABILITÉS AFFICHÉES. Côté WTA, le modèle était trop sûr de lui (annonçait 75 %,
# ça arrivait 70 %). On multiplie l'écart de niveau par PROB_SLOPE avant de le convertir en probabilité. Valeur apprise
# chaque année sur les 6 saisons d'avant (lab/calibration_test.py) : WTA 0,79-0,82 depuis 2019 → 0,81 ; log-loss meilleure
# sur 2012-17 / 2018-22 / 2023-26 (-3,1 / -3,4 / -3,6 ‰). ATP : autour de 1 et pas régulier → inchangé.
PROB_SLOPE = {"atp": 1.0, "wta": 0.81}

# Point 8b (v0.59) : INCERTITUDE de la note (façon Glicko), WTA seulement. Une note bâtie sur peu de matchs récents, ou
# après une longue absence, est moins sûre → proba plus prudente (rapprochée de 50 %) :
#   logit(p) = pente × écart / sqrt(1 + RD²_A + RD²_B),  RD² = a / (n12 + 2) + b × min(absence, 365) / 365
#   n12 = matchs sur les 365 derniers jours (WTA 125/ITF compris), absence = jours depuis le dernier match.
# Test combiné 8a + 8b (tools/lab8ab_wta.py, robot, avec les WTA 125/ITF ; réglages réappris chaque année sur les 6
# saisons d'avant) : log-loss 2012-17 / 2018-22 / 2023-26 / 2026 −0,94 / −0,55 / −1,50 / −2,23 ‰ (témoin « pente seule »
# −0,11 / −0,03 / −0,11 / −0,57), favoris jamais changés. ATP : rien de régulier (lab/unc_test.py) → non.
# Réglages appris sur 2021-2026 : pente 0,943 (remplace 0,81, qui corrigeait en bloc l'excès de confiance), a 0,25, b 1,25.
# UNC_ON (env SEEDED_UNC) : 1 depuis le « go » de Cyrus (10/12 11h35) ; 0 = retour à la v0.58.
UNC = {"atp": (0.0, 0.0), "wta": (0.25, 1.25)}
UNC_SLOPE = {"wta": 0.943}
if UNC_ON and WTA_EXTRA:
    PROB_SLOPE["wta"] = UNC_SLOPE["wta"]                        # pente réapprise avec l'incertitude (remplace 0,81)


def unc_active():
    return bool(UNC_ON) and CURRENT_TOUR == "wta" and bool(WTA_EXTRA) and any(UNC.get(CURRENT_TOUR, (0, 0)))


def unc_rd2(n12, gap):
    """RD² d'une joueuse (0 si le point 8b n'est pas actif pour ce circuit)."""
    if not unc_active():
        return 0.0
    a, b = UNC[CURRENT_TOUR]
    return a / (n12 + 2) + b * min(gap, 365) / 365


def pwin(r_a, r_b, u_a=0.0, u_b=0.0):
    """Probabilité AFFICHÉE / SIMULÉE que A batte B (calibrée selon le circuit ; u = RD² du point 8b)."""
    return 1.0 / (1.0 + 10 ** ((r_b - r_a) * PROB_SLOPE.get(CURRENT_TOUR, 1.0) / 400.0 / np.sqrt(1.0 + u_a + u_b)))


# Réglage vérifié sur 59 Grands Chelems : avec l'Elo seul (v0.2), il fallait
# compresser l'écart (0.85) ; avec le Seeded Rating (v0.4), la conversion
# "pure" (1.0) donne les meilleures prédictions, tour par tour et pour le titre.
BO5_SHRINK = 1.0


def bo3_to_bo5(p):
    """Convertit une proba de match en 2 sets gagnants en proba en 3 sets
    gagnants (un écart de niveau pèse plus lourd sur un match plus long)."""
    p = np.clip(p, 1e-6, 1 - 1e-6)
    p = 1 / (1 + np.exp(-BO5_SHRINK * np.log(p / (1 - p))))
    # 1) on retrouve la proba de gagner un set : s²(3-2s) = p  (par dichotomie)
    lo, hi = np.zeros_like(p), np.ones_like(p)
    for _ in range(40):
        s = (lo + hi) / 2
        too_high = s * s * (3 - 2 * s) > p
        hi = np.where(too_high, s, hi)
        lo = np.where(too_high, lo, s)
    s = (lo + hi) / 2
    # 2) proba de gagner 3 sets avant l'adversaire
    q = 1 - s
    return s ** 3 * (1 + 3 * q + 6 * q * q)


class EloModel:
    """
    Elo "à la Tennis Abstract / FiveThirtyEight" :
      - K dynamique : un joueur qui a peu de matchs voit sa note bouger vite,
        un joueur installé bouge moins  ->  K = 250 / (n + 5) ** 0.4
      - Bonus d'importance pour les Grands Chelems
      - Poids réduit pour Challengers / qualifs
      - Une note globale + une note par surface ; la prédiction mélange les deux
      - v0.2 : RETOUR DE BLESSURE / PAUSE. Après 90 jours sans jouer, la note
        du joueur devient plus "mobile" (K x 1.5) pendant ses 10 matchs suivants :
        le modèle se recale plus vite sur son vrai niveau du moment.
        (testé sur 59 Grands Chelems 2012-2026 : améliore les prédictions)
    """

    def __init__(self, surface_weight=0.4, k_challenger=1.0, k_slam=1.1,
                 start=1500.0, layoff_days=90, layoff_boost=1.5, layoff_matches=10):
        self.w = surface_weight        # part de la note surface dans le mélange
        self.k_chal = k_challenger
        self.k_slam = k_slam
        self.start = start
        self.overall, self.n_overall = {}, {}
        self.surf = {"Hard": {}, "Clay": {}, "Grass": {}, "Indoor": {}}
        self.n_surf = {"Hard": {}, "Clay": {}, "Grass": {}, "Indoor": {}}
        self.names = {}
        self.layoff_days, self.layoff_boost, self.layoff_matches = layoff_days, layoff_boost, layoff_matches
        self.last_day, self.boost_left = {}, {}
        self.grass_hard = GRASS_HARD.get(CURRENT_TOUR, 0.0)

    # --- accès aux notes ---------------------------------------------------
    def rating(self, pid, surface):
        """Note utilisée pour prédire sur une surface donnée (mélange)."""
        o = self.overall.get(pid, self.start)
        if surface == "Indoor":      # point 26 : en salle = moitié note dur, moitié note salle
            s = (1 - INDOOR_MIX) * self.surf["Hard"].get(pid, self.start) + INDOOR_MIX * self.surf["Indoor"].get(pid, self.start)
        elif surface == "Grass" and self.grass_hard:   # point 5 : le gazon emprunte au dur (ATP)
            s = (1 - self.grass_hard) * self.surf["Grass"].get(pid, self.start) + self.grass_hard * self.surf["Hard"].get(pid, self.start)
        else:
            s = self.surf.get(surface, self.surf["Hard"]).get(pid, self.start)
        return (1 - self.w) * o + self.w * s

    def prob(self, pid_a, pid_b, surface, best_of=3):
        p = 1.0 / (1.0 + 10 ** ((self.rating(pid_b, surface) - self.rating(pid_a, surface)) * BASE_SLOPE.get(CURRENT_TOUR, 1.0) / 400.0))   # point 8b : Elo seul garde sa pente
        return float(bo3_to_bo5(np.array([p]))[0]) if best_of == 5 else p

    # --- mise à jour après un match -----------------------------------------
    @staticmethod
    def _k(n):
        return 250.0 / (n + 5) ** 0.4

    def _comeback(self, pid, day):
        """Renvoie le multiplicateur de K du joueur (1.5 s'il revient de pause)."""
        last = self.last_day.get(pid)
        if day is not None:
            if last is not None and day - last >= self.layoff_days:
                self.boost_left[pid] = self.layoff_matches
            self.last_day[pid] = day
        if self.boost_left.get(pid, 0) > 0:
            self.boost_left[pid] -= 1
            return self.layoff_boost
        return 1.0

    def update(self, w_id, l_id, surface, mult=1.0, day=None, indoor=False):
        bw, bl = self._comeback(w_id, day), self._comeback(l_id, day)
        if surface == "Indoor":
            surface, indoor = "Hard", True
        tracks = [(self.overall, self.n_overall)]                 # note globale
        if surface in self.surf:
            tracks.append((self.surf[surface], self.n_surf[surface]))  # note surface
        if indoor and surface == "Hard":                          # point 26 : un match en salle compte aussi pour la note « salle »
            S, N = self.surf["Indoor"], self.n_surf["Indoor"]      # (sans le bonus de retour de pause : testé, moins bon)
            rw, rl = S.get(w_id, self.start), S.get(l_id, self.start)
            e = expected(rw, rl)
            nw, nl = N.get(w_id, 0), N.get(l_id, 0)
            S[w_id], S[l_id] = rw + mult * self._k(nw) * (1 - e), rl - mult * self._k(nl) * (1 - e)
            N[w_id], N[l_id] = nw + 1, nl + 1
        for S, N in tracks:
            rw, rl = S.get(w_id, self.start), S.get(l_id, self.start)
            e = expected(rw, rl)
            nw, nl = N.get(w_id, 0), N.get(l_id, 0)
            S[w_id] = rw + mult * bw * self._k(nw) * (1 - e)
            S[l_id] = rl - mult * bl * self._k(nl) * (1 - e)
            N[w_id], N[l_id] = nw + 1, nl + 1

    def multiplier(self, row):
        if row.tourney_level == "G":
            return self.k_slam
        if row.source in ("challenger", "quali"):
            return self.k_chal
        return 1.0

    # --- passage sur tout l'historique ---------------------------------------
    def snapshot(self):
        """Copie figée des notes (pour simuler un tableau à une date donnée)."""
        c = EloModel.__new__(EloModel)
        c.__dict__ = dict(self.__dict__)
        c.overall = dict(self.overall)
        c.surf = {k: dict(v) for k, v in self.surf.items()}
        c.names = self.names
        return c

    def fit(self, matches, record_from=None, stop_before_tourney=None, snapshots_for=()):
        """
        Traite les matchs dans l'ordre. Pour chaque match à partir de
        `record_from` (date AAAAMMJJ), on enregistre la proba AVANT le match
        (c'est ce qui sert à mesurer la précision, sans tricher).
        Si `stop_before_tourney` est donné, on s'arrête juste avant le
        1er match du TABLEAU PRINCIPAL de ce tournoi (les qualifs sont prises).
        `snapshots_for` : liste de tournois pour lesquels on garde une copie des
        notes juste avant le tableau principal (dispo ensuite dans self.snaps).
        """
        preds = []
        targets, self.snaps = set(snapshots_for), {}
        for row in matches.itertuples(index=False):
            if row.tourney_id in targets and row.source == "main" and row.tourney_id not in self.snaps:
                self.snaps[row.tourney_id] = self.snapshot()
            if (stop_before_tourney is not None and row.tourney_id == stop_before_tourney
                    and row.source == "main"):
                break
            self.names[row.winner_id] = row.winner_name
            self.names[row.loser_id] = row.loser_name
            if record_from is not None and row.tourney_date >= record_from:
                p = self.prob(row.winner_id, row.loser_id, psurf(row), row.best_of)
                preds.append((row.tourney_date, row.tourney_id, row.tourney_name,
                              row.tourney_level, row.source, row.round, p,
                              row.winner_rank, row.loser_rank))
            self.update(row.winner_id, row.loser_id, row.surface, self.multiplier(row), row.day, is_indoor(row))
        cols = ["date", "tourney_id", "tourney_name", "level", "source", "round",
                "p_winner", "winner_rank", "loser_rank"]
        return pd.DataFrame(preds, columns=cols)

    def top(self, surface, n=20, min_matches=20):
        rows = [(pid, self.names.get(pid, pid), self.rating(pid, surface))
                for pid, cnt in self.n_overall.items() if cnt >= min_matches]
        df = pd.DataFrame(rows, columns=["id", "player", "elo"])
        return df.sort_values("elo", ascending=False).head(n).reset_index(drop=True)


# --------------------------------------------------------------------------
# 3. TABLEAU : reconstruction + simulation
# --------------------------------------------------------------------------

def build_bracket(tourney_matches):
    """
    Reconstruit l'ordre du tableau (positions 1 à N) à partir des résultats
    du tournoi : en partant de la finale, on remonte match par match.
    Retourne la liste des joueurs dans l'ordre du tableau.
    (Quand le tableau est publié AVANT le tournoi, on remplacera cette
    fonction par la saisie directe de l'ordre du tableau.)
    """
    rounds = ["R128", "R64", "R32", "R16", "QF", "SF", "F"]
    t = tourney_matches[tourney_matches["round"].isin(rounds)]
    present = [r for r in rounds if r in set(t["round"])]
    by_round = {r: t[t["round"] == r] for r in present}

    def find(player, rnd):
        d = by_round[rnd]
        hit = d[(d.winner_id == player) | (d.loser_id == player)]
        return None if hit.empty else hit.iloc[0]

    def expand(player, idx):
        """Liste des joueurs de la 'branche' qui a produit `player` au tour idx."""
        if idx < 0:
            return [player]
        m = find(player, present[idx])
        if m is None:            # bye
            return [player] + [None] * (2 ** (idx + 1) - 1)
        opp = m.loser_id if m.winner_id == player else m.winner_id
        return expand(player, idx - 1) + expand(opp, idx - 1)

    final = by_round[present[-1]].iloc[0]
    k = len(present) - 2
    return expand(final.winner_id, k) + expand(final.loser_id, k)


def simulate_draw(model, bracket, surface, best_of=3, n_sims=10_000, seed=42,
                  played=(), ratings_override=None):
    """
    Joue le tableau n_sims fois. Retourne un DataFrame :
    une ligne par joueur, une colonne par tour atteint (en %), + 'Titre'.
    `played` : liste de (vainqueur_id, perdant_id) déjà joués -> résultat imposé.
    `ratings_override` : {id: note} pour des joueurs sans historique (qualifiés…)
    """
    rng = np.random.default_rng(seed)
    players = list(bracket)
    ids = sorted({p for p in players if p is not None})
    index = {p: i for i, p in enumerate(ids)}
    ro = ratings_override or {}
    ratings = np.array([ro[p] if p in ro else model.rating(p, surface) for p in ids])
    _u = getattr(model, "unc", None)                                   # point 8b : incertitude de chaque joueuse
    uncs = np.array([_u(p) if _u and p not in ro and not str(p).startswith("QUALIF-") else 0.0 for p in ids] + [0.0])
    # Résultats déjà connus : F[a, b] = 1 si a a battu b, 0 si a a perdu, -1 sinon
    F = -np.ones((len(ids), len(ids)))
    for w, l in played:
        if w in index and l in index:
            F[index[w], index[l]], F[index[l], index[w]] = 1, 0

    size = len(players)
    n_rounds = int(np.log2(size))
    labels = {128: "R128", 64: "R64", 32: "R32", 16: "R16", 8: "QF", 4: "SF", 2: "F"}

    # field[s, j] = index du joueur à la position j dans la simulation s
    field = np.array([index[p] if p is not None else -1 for p in players])
    field = np.tile(field, (n_sims, 1))
    reached = {}
    for r in range(n_rounds):
        cur = field.shape[1]
        a, b = field[:, 0::2], field[:, 1::2]
        ra = np.where(a >= 0, ratings[np.maximum(a, 0)], -1e9)
        rb = np.where(b >= 0, ratings[np.maximum(b, 0)], -1e9)
        sc = np.sqrt(1.0 + uncs[a] + uncs[b])                          # point 8b (index -1 = case vide → 0)
        p = 1.0 / (1.0 + 10 ** ((rb - ra) * PROB_SLOPE.get(CURRENT_TOUR, 1.0) / 400.0 / sc))   # point 16f
        if best_of == 5:
            p = bo3_to_bo5(p)
        known = F[np.maximum(a, 0), np.maximum(b, 0)]
        p = np.where((known >= 0) & (a >= 0) & (b >= 0), known, p)
        a_wins = rng.random(p.shape) < p
        field = np.where(a_wins, a, b)
        reached[labels.get(cur // 2, f"R{cur // 2}") if cur > 2 else "Titre"] = field.copy()

    out = pd.DataFrame({"id": ids, "player": [model.names.get(p, p) for p in ids],
                        "elo": ratings.round(0)})
    for col, arr in reached.items():
        counts = np.bincount(arr[arr >= 0].ravel(), minlength=len(ids))
        out[col] = 100 * counts / n_sims
    return out.sort_values("Titre", ascending=False).reset_index(drop=True)
