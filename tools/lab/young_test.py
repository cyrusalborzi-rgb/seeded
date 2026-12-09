"""Point 8c : jeunes en pleine progression — test sur NOS données seulement (jamais les cotes).

Idée : l'Elo « court après » les jeunes qui progressent vite → on sous-estime les 18-21 ans en pleine montée.
Correction testée : logit(p') = logit(p_site) + β·(x_vainqueur − x_perdant), β appris CHAQUE ANNÉE sur les 6 saisons d'avant.
Variantes (x) :
  A  = jeunesse : max(0, 23 − âge) / 5
  T  = tendance : évolution de l'Elo général sur les 180 derniers jours (/100)
  AT = jeunesse × tendance (seulement les jeunes qui montent)
  A+T, A+AT = deux termes ensemble
Âge = colonne winner_age / loser_age de nos fichiers. Usage : python lab/young_test.py <atp|wta> puis report."""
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
    sm.COLS = list(sm.COLS) + ["winner_age", "loser_age"]
    m = sm.load_matches(DATA, 1995, YEAR, tour=tour)
    sr = SeededRating()
    hist = defaultdict(deque)          # joueur -> (jour, Elo général après le match)
    out = []
    for r in m.itertuples(index=False):
        if not r.ret and r.tourney_date >= 20050101 and r.source == "main":
            s = psurf(r)
            p3 = expected(sr.level_match(r.winner_id, r.day, s, r.tourney_id), sr.level_match(r.loser_id, r.day, s, r.tourney_id))
            ps = float(bo3_to_bo5(np.array([p3]))[0]) if r.best_of == 5 else p3
            row = [r.tourney_date // 10000, r.best_of, ps]
            for pid, age in ((r.winner_id, r.winner_age), (r.loser_id, r.loser_age)):
                h = hist[pid]
                while len(h) > 1 and r.day - h[1][0] > 180:
                    h.popleft()
                now = sr.elo.overall.get(pid, sr.elo.start)
                old = h[0][1] if h and r.day - h[0][0] >= 120 else now      # tendance seulement avec ≥ 4 mois de recul
                row += [float(age) if age == age else 26.0, (now - old) / 100]
            out.append(row)
        sr.update(r)
        for pid in (r.winner_id, r.loser_id):
            hist[pid].append((r.day, sr.elo.overall.get(pid, sr.elo.start)))
    d = np.array(out, float)
    np.savez(f"{OUT}/young_{tour}.npz", d=d)
    print(tour, len(d), "matchs ;", f"{100 * ((d[:, 3] < 21) | (d[:, 5] < 21)).mean():.1f} % avec un joueur de moins de 21 ans")


def feats(d, var):
    A = lambda c: np.maximum(0, 23 - d[:, c]) / 5
    aw, al, tw, tl = A(3), A(5), d[:, 4], d[:, 6]
    cols = {"A": aw - al, "T": tw - tl, "AT": aw * np.maximum(tw, 0) - al * np.maximum(tl, 0)}
    return np.stack([cols[v] for v in var.split("+")], 1)


def fit(z0, X):
    w = np.zeros(X.shape[1])
    for _ in range(25):
        p = sg(z0 + X @ w)
        g = X.T @ (1 - p); H = (X * (p * (1 - p))[:, None]).T @ X
        w = w + np.linalg.solve(H + 1e-9 * np.eye(len(w)), g)
    return w


def report():
    for tour in [t for t in ("atp", "wta") if os.path.exists(f"{OUT}/young_{t}.npz")]:
        d = np.load(f"{OUT}/young_{tour}.npz")["d"]
        z0 = PROB_SLOPE[tour] * lg(np.clip(d[:, 2], 1e-6, 1 - 1e-6))
        pb = sg(z0)
        print(f"\n=== {tour.upper()} === log-loss vs site actuel (‰, négatif = mieux) · bons favoris (points) · 2012-17 / 2018-22 / 2023-26")
        young = (np.minimum(d[:, 3], d[:, 5]) < 21) & (d[:, 0] >= 2012)
        print(f"   matchs avec un moins de 21 ans depuis 2012 : {young.sum()} ; le plus jeune gagne "
              f"{100 * np.mean(np.where(d[young, 3] < d[young, 5], 1, 0)):.1f} % pour {100 * np.mean(np.where(d[young, 3] < d[young, 5], pb[young], 1 - pb[young])):.1f} % prévus")
        for var in ("A", "T", "AT", "A+T", "A+AT"):
            p = np.zeros(len(d)); prm = {}
            for y in range(2012, 2027):
                k = d[:, 0] == y
                if not k.any(): continue
                tr = (d[:, 0] >= y - 6) & (d[:, 0] < y)
                w = fit(z0[tr], feats(d[tr], var))
                prm[y] = np.round(w, 3).tolist()
                p[k] = sg(z0[k] + feats(d[k], var) @ w)
            cells = []
            for x, y in PER:
                k = (d[:, 0] >= x) & (d[:, 0] <= y)
                cells.append(f"{1000 * (LL(p[k]) - LL(pb[k])):+.2f}‰ {100 * ((p[k] > .5).mean() - (pb[k] > .5).mean()):+.2f}")
            print(f"{var:<5} " + "   ".join(cells) + f"   β 2016/2020/2025 : {prm.get(2016)} {prm.get(2020)} {prm.get(2025)}"
                  + f"   | jeunes : {1000 * (LL(p[young]) - LL(pb[young])):+.2f}‰")


if __name__ == "__main__":
    report() if sys.argv[1] == "report" else collect(sys.argv[1])
