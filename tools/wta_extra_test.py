"""Point 6 : test côté robot (cache privé en lecture seule, n'affiche que des totaux).
Les résultats WTA 125 / ITF (Matchstat, 12 derniers mois) améliorent-ils les prédictions du circuit principal WTA ?
Modes : 0 = sans, 1 = tableaux principaux, 2 = + qualifications. Mesure sur les matchs du circuit principal depuis le
1/12/2025 (début de la collecte), et sur ceux où au moins une joueuse a joué des WTA 125/ITF dans l'année d'avant."""
import sys
from collections import defaultdict, deque
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import seeded_model as sm
from seeded_rating import SeededRating
from seeded_model import pwin, psurf, bo3_to_bo5

def run(mode):
    sm.WTA_EXTRA = mode
    m = sm.load_matches(ROOT / "data", 1995, 2026, tour="wta")
    sr, ext, allm = SeededRating(), defaultdict(deque), defaultdict(deque)
    out = []
    for r in m.itertuples(index=False):
        if r.source == "main" and not r.ret and r.tourney_date >= 20251201:
            p = pwin(sr.level_match(r.winner_id, r.day, psurf(r), r.tourney_id), sr.level_match(r.loser_id, r.day, psurf(r), r.tourney_id))
            if r.best_of == 5:
                p = float(bo3_to_bo5(np.array([p]))[0])
            touched = any(sum(1 for d in ext[x] if r.day - d <= 365) for x in (r.winner_id, r.loser_id))
            out.append((r.tourney_date, p, touched))
        sr.update(r)
        for x in (r.winner_id, r.loser_id):
            allm[x].append(r.day)
            if r.source != "main":
                ext[x].append(r.day)
    last = m.day.max()
    rel = sum(1 for x, ds in allm.items() if sum(1 for d in ds if last - d <= 365) >= 15)
    return np.array([(d, p, t) for d, p, t in out], dtype=float), rel, sm.WTA_EXTRA_STATS

res = {}
for mode in (0, 1, 2):
    a, rel, st = run(mode)
    res[mode] = a
    print(f"mode {mode} : joueuses fiables (≥ 15 matchs sur 12 mois) {rel} · rapprochement des noms {st}")
lab = {0: "sans WTA 125/ITF", 1: "+ tableaux principaux", 2: "+ qualifications"}
for name, sel in (("circuit principal depuis déc. 2025", lambda a: np.ones(len(a), bool)),
                  ("… depuis juin 2026", lambda a: a[:, 0] >= 20260601),
                  ("… matchs avec une joueuse passée par les WTA 125/ITF", lambda a: a[:, 2] > 0)):
    print(f"\n{name}")
    base = None
    for mode in (0, 1, 2):
        a = res[mode]; s = sel(res[1]) if mode != 1 else sel(a)       # mêmes matchs pour les 3 modes
        p = a[s, 1]; ll = -np.log(np.clip(p, 1e-6, 1)).mean(); acc = 100 * (p > .5).mean()
        base = ll if base is None else base
        print(f"  {lab[mode]:24s} {len(p):5d} matchs · bons favoris {acc:.2f} % · log-loss {ll:.4f} ({1000 * (ll - base):+.2f} ‰)")
