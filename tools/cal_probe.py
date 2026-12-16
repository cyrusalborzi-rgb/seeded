"""Contrôle du calendrier Matchstat 2027 en cache (lecture seule, aucun appel, totaux seulement) :
nombre de tournois, champs tier / court / rank présents, date du relevé, premiers tournois de janvier."""
import json, collections
from pathlib import Path
for tour in ("atp", "wta"):
    f = Path("data") / f"match_dates_{tour}.json"
    if not f.exists():
        print(tour.upper(), ": pas de fichier"); continue
    cal = json.loads(f.read_text()).get("cal", {})
    for y in sorted(cal):
        c = cal[y]; ev = c.get("events", [])
        n_t = sum(1 for e in ev if e.get("tier")); n_c = sum(1 for e in ev if e.get("court")); n_r = sum(1 for e in ev if e.get("rank") is not None)
        print(f"{tour.upper()} {y} : {len(ev)} tournois (relevé {c.get('fetched', '?')[:16]}) · tier {n_t} · court {n_c} · rank {n_r}")
        if y == "2027":
            print("   tiers :", dict(collections.Counter(str(e.get('tier')) for e in ev).most_common(8)))
            print("   surfaces :", dict(collections.Counter(str(e.get('court')) for e in ev).most_common(6)))
            jan = sorted((e for e in ev if e["d"] < "2027-01-20"), key=lambda e: e["d"])
            print("   janvier :", " · ".join(f"{e['d'][5:]} {e['name']} ({e.get('tier')}, {e.get('court')})" for e in jan[:14]))
