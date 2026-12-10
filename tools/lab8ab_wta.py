"""Point 8 (v0.59) : test COMBINÉ 8a (service/retour) + 8b (incertitude) côté WTA, AVEC les WTA 125/ITF (point 6).
Côté robot, cache en lecture seule ; n'affiche que des totaux (écarts de log-loss, % de bons favoris, réglages appris).

Les deux collectes (tools/lab/unc_test.py et sr_test.py) parcourent exactement les mêmes matchs dans le même ordre,
on les aligne puis on compare, sur les MÊMES matchs :
  base  = site actuel (v0.58, 8c compris)
  S     = témoin : seule la pente réapprise chaque année
  8b    = incertitude seule : pente·logit(p) / sqrt(1 + RD²)          (RD² = a/(n12+2) + b·absence/365, par joueuse)
  8a    = service/retour seul en mélange : α·logit(p) + β·logit(p_sr)
  8a+8b = les deux : (α·logit(p) + β·logit(p_sr)) / sqrt(1 + RD²)
Tous les réglages (α, β, a, b) sont appris CHAQUE ANNÉE sur les 6 saisons d'avant seulement (jamais avec les cotes).
La ligne « 2026-2026 » est la seule période où les WTA 125/ITF existent."""
import os, sys, time
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT); os.environ["SEEDED_WTA_EXTRA"] = "1"
sys.path[:0] = [os.path.join(ROOT, "tools", "lab"), os.path.join(ROOT, "src")]
import unc_test, sr_test
from seeded_model import PROB_SLOPE

LL = lambda p: -np.log(np.clip(p, 1e-9, 1)).mean()
lg = lambda p: np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))
sg = lambda z: 1 / (1 + np.exp(-z))
PER = ((2012, 2017), (2018, 2022), (2023, 2026), (2026, 2026))
A_GRID = np.array([0, 0.25, 0.5, 1, 2, 3, 4, 6, 8])
B_GRID = np.array([0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0])


def newton(X, w):
    for _ in range(30):
        p = sg(X @ w)
        g = X.T @ (1 - p)
        H = (X * (p * (1 - p))[:, None]).T @ X
        w = w + np.linalg.solve(H + 1e-9 * np.eye(len(w)), g)
    return w


def feats(zs, zr, rd2, var):
    sc = 1 / np.sqrt(1 + rd2)
    if var == "S":
        return zs[:, None]
    if var == "8b":
        return (zs * sc)[:, None]
    if var == "8a":
        return np.stack([zs, zr], 1)
    return np.stack([zs * sc, zr * sc], 1)            # 8a+8b


def rd2_of(u, a, b):
    return a / (u[:, 3] + 2) + a / (u[:, 6] + 2) + b * (np.minimum(u[:, 5], 365) + np.minimum(u[:, 8], 365)) / 365


def fit(zs, zr, u, var, a0):
    w0 = np.array([a0, 0.3]) if var in ("8a", "8a+8b") else np.array([a0])
    grid = [(a, b) for a in A_GRID for b in B_GRID] if var in ("8b", "8a+8b") else [(0.0, 0.0)]
    best = (9, None)
    for a, b in grid:
        X = feats(zs, zr, rd2_of(u, a, b), var)
        w = newton(X, w0.copy())
        v = LL(sg(X @ w))
        if v < best[0]:
            best = (v, (w, a, b))
    return best[1]


def main():
    t0 = time.time()
    unc_test.collect("wta"); sr_test.collect("wta")
    u = np.load("lab/out/unc_wta.npz")["d"]
    s = np.load("lab/out/sr_wta.npz")["d"]
    assert len(u) == len(s) and (u[:, 0] == s[:, 0]).all(), "collectes pas alignées"
    a0 = PROB_SLOPE["wta"]
    tr0 = s[:, 0] < 2012
    ie = min(range(len(sr_test.ETAS)), key=lambda i: LL(s[tr0, 3 + i]))
    zs, zr = lg(u[:, 2]), lg(s[:, 3 + ie])
    print(f"\nWTA : {len(u)} matchs évalués · η service/retour {sr_test.ETAS[ie]} ({time.time() - t0:.0f} s)")
    pb = sg(a0 * zs)
    res, prm = {"base": pb}, {}
    for var in ("S", "8b", "8a", "8a+8b"):
        p = np.zeros(len(u)); prm[var] = {}
        for y in range(2012, 2027):
            k = u[:, 0] == y
            if not k.any():
                continue
            tr = (u[:, 0] >= y - 6) & (u[:, 0] < y)
            w, a, b = fit(zs[tr], zr[tr], u[tr], var, a0)
            prm[var][y] = (np.round(w, 3).tolist(), a, b)
            p[k] = sg(feats(zs[k], zr[k], rd2_of(u[k], a, b), var) @ w)
        res[var] = p
    print("log-loss vs site actuel (‰, négatif = mieux) · bons favoris (points) · 2012-17 / 2018-22 / 2023-26 / 2026 (avec WTA 125/ITF)")
    for var, p in res.items():
        cells = []
        for x, y in PER:
            k = (u[:, 0] >= x) & (u[:, 0] <= y)
            cells.append(f"{1000 * (LL(p[k]) - LL(pb[k])):+.2f}‰ {100 * ((p[k] > .5).mean() - (pb[k] > .5).mean()):+.2f}")
        extra = f"   réglages 2020/2025/2026 : {prm[var].get(2020)} {prm[var].get(2025)} {prm[var].get(2026)}" if var in prm else ""
        print(f"{var:<6} " + "   ".join(cells) + extra)
    k = u[:, 0] == 2026
    print(f"2026 : {k.sum()} matchs · log-loss base {LL(pb[k]):.4f} · bons favoris base {100 * (pb[k] > .5).mean():.1f} %")
    # calibration 2023-26 : par tranche de proba du favori, prévu vs réel
    k = u[:, 0] >= 2023
    for var in ("base", "8a+8b"):
        p = res[var][k]; f = np.maximum(p, 1 - p); won = (p > .5)
        rows = []
        for lo, hi in ((.5, .6), (.6, .7), (.7, .8), (.8, .9), (.9, 1.01)):
            kk = (f >= lo) & (f < hi)
            if kk.sum():
                rows.append(f"{int(lo * 100)}-{int(min(hi, 1) * 100)} % : prévu {100 * f[kk].mean():.1f} / réel {100 * won[kk].mean():.1f} (n={kk.sum()})")
        print(f"calibration 2023-26 {var:<6}: " + " · ".join(rows))
    # où ça joue : matchs avec une joueuse peu vue (< 10 matchs sur 12 mois)
    for nm, kk in (("peu de matchs (<10 sur 12 mois)", np.minimum(u[:, 3], u[:, 6]) < 10), ("retour après >90 j", np.maximum(u[:, 5], u[:, 8]) > 90)):
        kk = kk & (u[:, 0] >= 2012)
        print(f"   {nm} : {kk.sum()} matchs · log-loss base {LL(pb[kk]):.4f} → 8b {LL(res['8b'][kk]):.4f} · 8a+8b {LL(res['8a+8b'][kk]):.4f}")
    # réglages à mettre sur le site : appris sur les 6 dernières saisons (2021-2026, avec les WTA 125/ITF en fin de période)
    tr = u[:, 0] >= 2021
    for var in ("8b", "8a+8b"):
        w, a, b = fit(zs[tr], zr[tr], u[tr], var, a0)
        print(f"réglages site {var} (appris 2021-2026) : pente/α,β {np.round(w, 3).tolist()} · a {a} · b {b}")
    tr = u[:, 0] == 2026
    w, a, b = fit(zs[tr], zr[tr], u[tr], "8b", a0)
    print(f"réglages 8b appris sur 2026 seul (avec WTA 125/ITF, contrôle) : pente {np.round(w, 3).tolist()} · a {a} · b {b}")
    print(f"({time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main()
