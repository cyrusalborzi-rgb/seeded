"""Point 8b : incertitude de la note (façon Glicko) — test sur NOS données seulement (jamais les cotes).

Idée : une note bâtie sur peu de matchs récents, ou après une longue absence, est moins sûre → probabilité plus prudente
(rapprochée de 50 %). Comme dans Glicko : logit(p') = pente × logit(p) / sqrt(1 + RD1² + RD2²), avec pour chaque joueur
RD² = a / (n12 + 2) + b × min(absence, 365) / 365
  n12 = matchs joués sur les 365 derniers jours, absence = jours depuis son dernier match.
a et b sont appris CHAQUE ANNÉE sur les 6 saisons d'avant seulement, puis appliqués à l'année testée (comme la calibration 9f).
Variantes : base = site actuel ; S = témoin (seule la pente globale réapprise chaque année, sans incertitude) ;
N = a seul (peu de matchs) ; G = b seul (absence) ; NG = a + b ; NGS = a + b + pente réapprise (à comparer à S) ;
C = a sur le nombre de matchs en CARRIÈRE au lieu de 12 mois.
Usage : python lab/unc_test.py <atp|wta>   (collecte, ~1 min)   puis   python lab/unc_test.py report"""
import sys, os
sys.path.insert(0, "src")
import numpy as np
from collections import deque, defaultdict
import seeded_model as sm
from seeded_model import expected, bo3_to_bo5, psurf, PROB_SLOPE
from seeded_rating import SeededRating
from paths import DATA, YEAR

OUT = "lab/out"; os.makedirs(OUT, exist_ok=True)
LL = lambda p: -np.log(np.clip(p, 1e-9, 1)).mean()
lg = lambda p: np.log(p / (1 - p))
sg = lambda z: 1 / (1 + np.exp(-z))
PER = ((2012, 2017), (2018, 2022), (2023, 2026), (2026, 2026))   # 2026 = avec les WTA 125/ITF (point 6)


def collect(tour):
    m = sm.load_matches(DATA, 1995, YEAR, tour=tour)
    sr = SeededRating()
    days, tot = defaultdict(deque), defaultdict(int)
    out = []
    for r in m.itertuples(index=False):
        if not r.ret and r.tourney_date >= 20050101 and r.source == "main":
            s = psurf(r)
            p3 = expected(sr.level_match(r.winner_id, r.day, s, r.tourney_id), sr.level_match(r.loser_id, r.day, s, r.tourney_id))
            row = [r.tourney_date // 10000, r.best_of, p3]
            for pid in (r.winner_id, r.loser_id):
                dq = days[pid]
                while dq and r.day - dq[0] > 365:
                    dq.popleft()
                gap = (r.day - dq[-1]) if dq else 730          # aucun match sur 12 mois → absence longue
                row += [len(dq), tot[pid], min(gap, 730)]
            out.append(row)
        for pid in (r.winner_id, r.loser_id):
            days[pid].append(r.day); tot[pid] += 1
        sr.update(r)
    d = np.array(out, float)
    np.savez(f"{OUT}/unc_{tour}.npz", d=d)
    print(tour, len(d), "matchs évalués ; n12 médian", np.median(d[:, 3]), "· absence > 60 j :", f"{100 * (d[:, 5] > 60).mean():.1f} %")


def prob(d, slope, a=0.0, b=0.0, career=False):
    """Proba du vainqueur avec incertitude. colonnes : y, bo, p3, n12_w, tot_w, gap_w, n12_l, tot_l, gap_l."""
    nw, nl = (d[:, 4], d[:, 7]) if career else (d[:, 3], d[:, 6])
    rd2 = a / (nw + 2) + a / (nl + 2) + b * (np.minimum(d[:, 5], 365) + np.minimum(d[:, 8], 365)) / 365
    q = sg(slope * lg(np.clip(d[:, 2], 1e-6, 1 - 1e-6)) / np.sqrt(1 + rd2))
    return np.where(d[:, 1] == 5, bo3_to_bo5(q), q)


A_GRID = np.array([0, 0.5, 1, 2, 3, 4, 6, 8, 12, 16])
B_GRID = np.array([0, 0.05, 0.1, 0.2, 0.3, 0.5, 0.8])
S_GRID = np.arange(0.70, 1.21, 0.02)


def fit(d, var, slope0):
    best = (9, None)
    for s in (S_GRID if "S" in var else [slope0]):
        for a in (A_GRID if ("N" in var or "C" in var) else [0]):
            for b in (B_GRID if "G" in var else [0]):
                v = LL(prob(d, s, a, b, career="C" in var))
                if v < best[0]:
                    best = (v, (s, a, b))
    return best[1]


def report():
    for tour in [t for t in ("atp", "wta") if os.path.exists(f"{OUT}/unc_{t}.npz")]:
        d = np.load(f"{OUT}/unc_{tour}.npz")["d"]
        s0 = PROB_SLOPE[tour]
        res = {}
        for var in ("base", "S", "N", "G", "NG", "NGS", "C"):
            p = np.zeros(len(d)); prm = {}
            for y in range(2012, 2027):
                k = d[:, 0] == y
                if not k.any():
                    continue
                if var == "base":
                    s, a, b = s0, 0, 0
                else:
                    tr = (d[:, 0] >= y - 6) & (d[:, 0] < y)
                    s, a, b = fit(d[tr], var, s0)
                prm[y] = (round(float(s), 2), float(a), float(b))
                p[k] = prob(d[k], s, a, b, career=var == "C")
            res[var] = (p, prm)
        pb = res["base"][0]
        print(f"\n=== {tour.upper()} === log-loss vs site actuel (‰, négatif = mieux) · bons favoris (points) · 2012-17 / 2018-22 / 2023-26")
        for var, (p, prm) in res.items():
            cells = []
            for x, y in PER:
                k = (d[:, 0] >= x) & (d[:, 0] <= y)
                cells.append(f"{1000 * (LL(p[k]) - LL(pb[k])):+.2f}‰ {100 * ((p[k] > .5).mean() - (pb[k] > .5).mean()):+.2f}")
            print(f"{var:<5} " + "   ".join(cells) + f"   réglages 2016/2020/2025 : {prm.get(2016)} {prm.get(2020)} {prm.get(2025)}")
        # où ça joue : matchs avec un joueur peu connu (n12 < 10) ou de retour (absence > 90 j)
        k = np.minimum(d[:, 3], d[:, 6]) < 10
        g = np.maximum(d[:, 5], d[:, 8]) > 90
        for nm, kk in (("peu de matchs (<10 sur 12 mois)", k), ("retour après >90 j", g)):
            kk = kk & (d[:, 0] >= 2012)
            print(f"   {nm} : {kk.sum()} matchs · log-loss base {LL(pb[kk]):.4f} → NG {LL(res['NG'][0][kk]):.4f}")


if __name__ == "__main__":
    report() if sys.argv[1] == "report" else collect(sys.argv[1])
