"""Point 6 : FORMAT des résultats WTA 125/ITF en cache (data/ms_wta_extra.json), pour écrire le convertisseur.
N'affiche que des comptes et des « formes » de score (chiffres remplacés par d) — jamais les matchs eux-mêmes."""
import json, re
from collections import Counter
from pathlib import Path
res = json.loads((Path(__file__).resolve().parent.parent / "data" / "ms_wta_extra.json").read_text()).get("res", {})
tier, court, rtype, bo, shape, rid, ids, dates = Counter(), Counter(), Counter(), Counter(), Counter(), Counter(), Counter(), Counter()
per_t = Counter()
for t in res.values():
    tier[t.get("tier")] += 1; court[t.get("court")] += 1
    cnt = Counter((r[9], r[1]) for r in t["m"])
    per_t[tuple(sorted((q, n) for (q, _), n in cnt.items()))] += 1
    for r in t["m"]:
        rtype[r[7]] += 1; bo[r[8]] += 1; rid[(r[9], r[1])] += 1
        shape[re.sub(r"\d", "d", str(r[6]))] += 1
        ids[(r[10] is not None, r[11] is not None)] += 1
        dates[bool(r[0]) and r[0] >= t["d"]] += 1
print("catégories :", tier.most_common()); print("surfaces :", court.most_common())
print("fin de match :", rtype.most_common()); print("sets gagnants :", bo.most_common())
print("tours (qualif, roundId) :", sorted(rid.items()))
print("formes de score (top 25) :", shape.most_common(25))
print("ids des joueuses présents :", ids.most_common()); print("date du match >= début du tournoi :", dates.most_common())
print("nb de matchs par (qualif, tour) — 8 profils de tournoi les plus courants :", per_t.most_common(8))
