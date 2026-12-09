"""Point 6 (300 joueuses WTA) : comptage côté robot, AVANT toute intégration.
Combien de joueuses ont une note fiable (>= 15 matchs sur 12 mois) avec le circuit WTA seul,
et combien en plus si on ajoute les WTA 125 + ITF W100/W75 relevés chez Matchstat (data/ms_wta_extra.json).
N'affiche que des totaux et quelques noms (jamais les données brutes) ; ne modifie rien, n'écrit rien."""
import json, re, sys, unicodedata
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"
RELIABLE, PROVISIONAL = 15, 5


def norm(n):
    n = unicodedata.normalize("NFKD", str(n)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z ]", " ", n.replace("-", " ")).split()


def key_full(n):
    return " ".join(norm(n))


def key_short(n):            # « nom + initiale », pour les noms écrits autrement d'une source à l'autre
    p = norm(n)
    return f"{p[-1]} {p[0][0]}" if len(p) >= 2 else " ".join(p)


ext = DATA / "ms_wta_extra.json"
if not ext.exists():
    sys.exit("ms_wta_extra.json absent du cache : rien à compter")
res = json.loads(ext.read_text()).get("res", {})

frames = []
for f in sorted(DATA.glob("20[0-9][0-9]_wta.csv"))[-2:] + [DATA / "wta_ongoing_tourneys.csv"]:
    if f.exists():
        frames.append(pd.read_csv(f, usecols=["tourney_id", "tourney_date", "round", "score", "winner_name", "loser_name"], dtype=str))
m = pd.concat(frames).drop_duplicates(["tourney_id", "round", "winner_name", "loser_name"])
m = m[~m.score.fillna("W/O").str.contains("W/O|DEF|unfinished", regex=True)]
m["d"] = pd.to_datetime(m.tourney_date, format="%Y%m%d", errors="coerce")
end = max(m.d.max().date(), max(date.fromisoformat(v["d"]) for v in res.values()))
start = end - timedelta(days=365)
m = m[m.d.dt.date >= start]

main = Counter()
full2name, short2full = {}, {}
for w, l in zip(m.winner_name, m.loser_name):
    for n in (w, l):
        main[key_full(n)] += 1
        full2name[key_full(n)] = n
        short2full.setdefault(key_short(n), set()).add(key_full(n))

extra_md, extra_q = Counter(), Counter()
seen_names, matched, wo = set(), set(), 0
for t in res.values():
    for r in t["m"]:
        day, w, l, score, rtype, q = r[0], r[2], r[3], str(r[6] or ""), str(r[7] or ""), r[9]
        if not day or date.fromisoformat(day[:10]) < start:
            continue
        if re.search(r"w/?o|walk", score + " " + rtype, re.I):
            wo += 1
            continue
        for n in (w, l):
            k = key_full(n)
            if k not in main:                                        # nom écrit autrement : nom + initiale, si un seul candidat
                c = short2full.get(key_short(n), set())
                if len(c) == 1:
                    k = next(iter(c))
            seen_names.add(n)
            if k in main:
                matched.add(n)
            (extra_q if q else extra_md)[k] += 1

def count(cnt, lo):
    return sum(1 for v in cnt.values() if v >= lo)

both = main + extra_md
both_q = both + extra_q
print(f"Fenêtre : {start} → {end} (12 mois)")
print(f"WTA 125/ITF en cache : {len(res)} tournois · forfaits écartés : {wo}")
print(f"Noms Matchstat reconnus dans nos données WTA : {len(matched)} sur {len(seen_names)}")
for lbl, c in (("Circuit WTA seul (aujourd'hui)", main), ("+ WTA 125/ITF, tableaux principaux", both), ("+ qualifications", both_q)):
    print(f"{lbl:40s} : fiables (>= {RELIABLE}) {count(c, RELIABLE):4d} · provisoires ({PROVISIONAL}-{RELIABLE - 1}) "
          f"{count(c, PROVISIONAL) - count(c, RELIABLE):4d}")
gain = [k for k in both if main.get(k, 0) < RELIABLE <= both[k]]
print(f"Joueuses qui deviennent fiables grâce aux WTA 125/ITF : {len(gain)}")
print("  ex. : " + ", ".join(sorted((full2name.get(k, k) for k in gain), key=lambda k: -both[key_full(k)])[:15]))
