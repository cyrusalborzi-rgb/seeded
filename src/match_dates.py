"""Point 16 : date estimée de chaque match, pour l'AFFICHAGE seulement (jamais pour le modèle).

Notre source ne donne souvent qu'une date par tournoi (le premier jour du tableau final) : tous les matchs
d'un même tournoi avaient alors la même date sur le site. Quand c'est le cas, on estime le jour de chaque
match d'après le tour : la finale tombe le dimanche qui suit la durée normale du tournoi (samedi pour les
Grands Chelems féminins), demi-finale la veille, quart l'avant-veille, et les premiers tours sont répartis
entre le début du tournoi et les quarts. Les qualifications passent les jours d'avant.
Quand la source donne déjà une date par match (fichiers « en cours »), on la garde telle quelle.
"""
from collections import defaultdict

MAIN = ["R128", "R64", "R32", "R16", "QF", "SF", "F"]
QUALI = ["Q1", "Q2", "Q3", "Q4"]


def _sunday_on_or_after(d):
    from datetime import date
    return d + (6 - date.fromordinal(d).weekday()) % 7


def estimate(rows, wta=False):
    """rows : itérable de (tourney_id, round, day, level). Renvoie {(tourney_id, round): (jour, estimé ?)}.

    Seuls les tournois dont tous les matchs ont la même date sont estimés."""
    days, rounds, lvl = defaultdict(set), defaultdict(set), {}
    for tid, rd, day, lv in rows:
        rounds[tid].add(str(rd))
        if str(rd) in QUALI:                                 # les qualifs ont parfois leur propre date : on se cale sur le tableau final
            continue
        days[tid].add(int(day))
        lvl[tid] = str(lv)
    out = {}
    for tid, ds in days.items():
        if len(ds) != 1 or str(lvl.get(tid)) == "D":         # vraies dates par match, ou Coupe Davis / BJK Cup : on ne touche à rien
            continue
        s, rs = next(iter(ds)), rounds[tid]
        main = [r for r in MAIN if r in rs]
        if len(main) + ("RR" in rs) <= 1 and not (rs & set(QUALI)):
            continue
        first = main[0] if main else "F"
        if "RR" in rs:                                       # Masters de fin d'année : 8 jours, poules sur les 5 premiers
            E = _sunday_on_or_after(s + 6)
            out[(tid, "RR")] = (s + 2, True)
            off = {"SF": -1, "F": 0}
        elif lvl[tid] == "G":                                # Grand Chelem : 2 semaines, un tour tous les 2 jours
            E = _sunday_on_or_after(s + 13) - (1 if wta else 0)   # finale dames le samedi
            off = {"R128": -12, "R64": -10, "R32": -8, "R16": -6, "QF": -4, "SF": -2, "BR": -1, "F": 0}
        elif first == "R128":                                # tableau de 96/128 (Masters 1000, WTA 1000) : ~12 jours
            E = _sunday_on_or_after(s + 10)
            off = {"R128": -9, "R64": -7, "R32": -5, "R16": -3, "QF": -2, "SF": -1, "BR": -1, "F": 0}
        else:                                                # tournoi d'une semaine (finale le dimanche, ou 7 jours après un début en milieu de semaine)
            E = _sunday_on_or_after(s + 5)
            if E > s + 8:
                E = s + 7
            off = {"R64": -6, "R32": -5 if first == "R32" else -4, "R16": -3, "QF": -2, "SF": -1, "BR": -1, "F": 0}
        for r in main + ["BR"]:
            if r in rs and r in off:
                out[(tid, r)] = (max(s, E + off[r]), True)
        qs = [r for r in QUALI if r in rs]
        for k, r in enumerate(qs):
            out[(tid, r)] = (s - len(qs) + k, True)
    return out


# ---- vraies dates (Matchstat) ----
def _norm(n):
    import re, unicodedata
    n = unicodedata.normalize("NFKD", str(n or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]+", " ", n).strip()


def load_real(path):
    """{(vainqueur, perdant) normalisés: [jours triés]} depuis data/match_dates_{tour}.json (vide si absent)."""
    import json
    from datetime import date
    out = defaultdict(list)
    try:
        st = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    for s in st.get("seasons", {}).values():
        for d, _rd, w, l in s.get("m", []):
            try:
                out[(_norm(w), _norm(l))].append(date.fromisoformat(d).toordinal())
            except ValueError:
                pass
    return {k: sorted(v) for k, v in out.items()}


def real_day(msd, winner, loser, start, guess):
    """Date Matchstat du match (mêmes vainqueur et perdant, entre 4 jours avant et 21 jours après le début du tournoi),
    la plus proche de l'estimation si plusieurs (ex. poule puis finale aux Masters). None si introuvable."""
    c = [d for d in msd.get((_norm(winner), _norm(loser)), []) if start - 4 <= d <= start + 21]
    return min(c, key=lambda d: abs(d - guess)) if c else None
