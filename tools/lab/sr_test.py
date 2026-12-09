"""Point 8a : modèle « service / retour » mélangé avec la note Seeded — test sur NOS données seulement (jamais les cotes).

Modèle service/retour (façon Barnett-Clarke, mis à jour match après match) :
  part des points gagnés au service par A contre B = moyenne de la surface + service(A) − retour(B)
  service et retour = écarts à la moyenne, corrigés de l'adversaire, mis à jour après chaque match avec les vraies stats
  (pas η, pondéré par le nombre de points). Puis proba de gagner le match à partir des deux % de points au service
  (formules jeu → tie-break → set → match, 2 ou 3 sets gagnants, points supposés indépendants).
Mélange : logit(p) = α·logit(p_Seeded) + β·logit(p_service/retour), α et β appris CHAQUE ANNÉE sur les 6 saisons d'avant.
Variantes : base = site actuel ; S = témoin (α seul réappris) ; SR = service/retour seul (β seul) ; MIX = α + β.
η choisi sur 2005-2011 seulement (avant toutes les périodes testées).
Usage : python lab/sr_test.py <atp|wta>   puis   python lab/sr_test.py report"""
import sys, os
sys.path.insert(0, "src")
import numpy as np
from functools import lru_cache
from collections import defaultdict
import seeded_model as sm
from seeded_model import expected, bo3_to_bo5, psurf, PROB_SLOPE
from seeded_rating import SeededRating
from paths import DATA, YEAR

OUT = "lab/out"; os.makedirs(OUT, exist_ok=True)
LL = lambda p: -np.log(np.clip(p, 1e-9, 1)).mean()
lg = lambda p: np.log(p / (1 - p))
sg = lambda z: 1 / (1 + np.exp(-z))
PER = ((2012, 2017), (2018, 2022), (2023, 2026), (2026, 2026))   # 2026 = avec les WTA 125/ITF (point 6)
ETAS = (0.01, 0.015, 0.02, 0.03, 0.06, 0.10)


# --- proba de match à partir des % de points gagnés au service --------------------------------------------------
def p_game(p):
    q = 1 - p
    deuce = p * p / (1 - 2 * p * q)
    return p ** 4 * (1 + 4 * q + 10 * q * q) + 20 * p ** 3 * q ** 3 * deuce


@lru_cache(maxsize=None)
def p_tb(pa, pb):
    """Tie-break à 7 points, A sert le 1er point puis alternance 2 par 2 (DP)."""
    @lru_cache(maxsize=None)
    def f(a, b):
        if a >= 7 and a - b >= 2: return 1.0
        if b >= 7 and b - a >= 2: return 0.0
        if a == b and a >= 6:      # égalité à 6-6 ou plus : 2 points (un service chacun) pour faire la différence
            w2, l2 = pa * (1 - pb), (1 - pa) * pb
            return w2 / (w2 + l2)
        n = a + b
        srv_a = (n % 4 == 0) or (n % 4 == 3)
        p = pa if srv_a else 1 - pb
        return p * f(a + 1, b) + (1 - p) * f(a, b + 1)
    return f(0, 0)


@lru_cache(maxsize=None)
def p_set(pa, pb):
    ga, gb = p_game(pa), 1 - p_game(pb)          # A gagne son jeu de service / A gagne le jeu de service de B
    tb = p_tb(pa, pb)

    @lru_cache(maxsize=None)
    def f(a, b):
        if a == 6 and b <= 4 or a == 7: return 1.0
        if b == 6 and a <= 4 or b == 7: return 0.0
        if a == 6 and b == 6: return tb
        p = ga if (a + b) % 2 == 0 else gb
        return p * f(a + 1, b) + (1 - p) * f(a, b + 1)
    return f(0, 0)


@lru_cache(maxsize=None)
def p_match(pa, pb, bo):
    s = p_set(pa, pb)                            # on néglige qui sert en premier à chaque set (effet minime)
    if bo == 5:
        return s ** 3 * (1 + 3 * (1 - s) + 6 * (1 - s) ** 2)
    return s * s * (1 + 2 * (1 - s))


def pm(fa, fb, bo):
    r = lambda x: round(min(max(x, 0.30), 0.90) * 500) / 500        # grille 0,002 → cache efficace
    return p_match(r(fa), r(fb), 5 if bo == 5 else 3)


# --- collecte ------------------------------------------------------------------------------------------------------
def collect(tour):
    m = sm.load_matches(DATA, 1995, YEAR, tour=tour)
    sr = SeededRating()
    S = {e: (defaultdict(float), defaultdict(float)) for e in ETAS}      # service, retour
    mu = defaultdict(lambda: [0.0, 0.0])                                  # surface -> [points gagnés, joués] (décroissance)
    out = []
    for r in m.itertuples(index=False):
        surf = "Hard" if r.surface in ("Carpet", None) or r.surface != r.surface else r.surface
        if not r.ret and r.tourney_date >= 20050101 and r.source == "main":
            s = psurf(r)
            p3 = expected(sr.level_match(r.winner_id, r.day, s, r.tourney_id), sr.level_match(r.loser_id, r.day, s, r.tourney_id))
            ps = float(bo3_to_bo5(np.array([p3]))[0]) if r.best_of == 5 else p3
            mm = mu[surf][0] / mu[surf][1] if mu[surf][1] else 0.62
            row = [r.tourney_date // 10000, r.best_of, ps]
            for e in ETAS:
                sv, rt = S[e]
                fw = mm + sv[r.winner_id] - rt[r.loser_id]
                fl = mm + sv[r.loser_id] - rt[r.winner_id]
                row.append(pm(fw, fl, r.best_of))
            out.append(row)
        # mise à jour service/retour avec les vraies stats du match
        try:
            wp, lp = float(r.w_svpt), float(r.l_svpt)
            ww, lw = float(r.w_1stWon) + float(r.w_2ndWon), float(r.l_1stWon) + float(r.l_2ndWon)
        except (TypeError, ValueError):
            wp = lp = 0
        if wp == wp and lp == lp and wp >= 20 and lp >= 20 and ww <= wp and lw <= lp:
            mm = mu[surf][0] / mu[surf][1] if mu[surf][1] else 0.62
            for e in ETAS:
                sv, rt = S[e]
                for a, b, won, pts in ((r.winner_id, r.loser_id, ww, wp), (r.loser_id, r.winner_id, lw, lp)):
                    err = won / pts - (mm + sv[a] - rt[b])
                    k = e * min(pts / 80, 2.0)
                    sv[a] += k * err; rt[b] -= k * err
            mu[surf][0] = 0.999 * mu[surf][0] + ww + lw
            mu[surf][1] = 0.999 * mu[surf][1] + wp + lp
        sr.update(r)
    d = np.array(out, float)
    np.savez(f"{OUT}/sr_{tour}.npz", d=d)
    print(tour, len(d), "matchs évalués")


def fitab(zs, zr, var, a0):
    """α, β par descente de Newton (régression logistique sans constante) ; le vainqueur est toujours « 1 »."""
    X = np.stack([zs, zr], 1) if var == "MIX" else (zs[:, None] if var == "S" else zr[:, None])
    w = np.array([a0, 0.5]) if var == "MIX" else np.array([a0 if var == "S" else 0.8])
    for _ in range(25):
        p = sg(X @ w)
        g = X.T @ (1 - p)
        H = (X * (p * (1 - p))[:, None]).T @ X
        w = w + np.linalg.solve(H + 1e-9 * np.eye(len(w)), g)
    return w


def report():
    for tour in [t for t in ("atp", "wta") if os.path.exists(f"{OUT}/sr_{t}.npz")]:
        d = np.load(f"{OUT}/sr_{tour}.npz")["d"]
        a0 = PROB_SLOPE[tour]
        zs = a0 * lg(np.clip(d[:, 2], 1e-6, 1 - 1e-6))           # proba du site (déjà calibrée) — pas exact en bo5, suffit ici
        zs_raw = lg(np.clip(d[:, 2], 1e-6, 1 - 1e-6))
        tr0 = d[:, 0] < 2012
        ll_eta = {e: LL(d[tr0, 3 + i]) for i, e in enumerate(ETAS)}
        ie = min(range(len(ETAS)), key=lambda i: ll_eta[ETAS[i]])
        zr = lg(np.clip(d[:, 3 + ie], 1e-6, 1 - 1e-6))
        print(f"\n=== {tour.upper()} === η retenu {ETAS[ie]} (log-loss 2005-11 du service/retour seul : " + ", ".join(f"{e}: {v:.4f}" for e, v in ll_eta.items()) + ")")
        pb = sg(zs)
        res = {"base": pb}
        prm = {}
        for var in ("S", "SR", "MIX"):
            p = np.zeros(len(d)); prm[var] = {}
            for y in range(2012, 2027):
                k = d[:, 0] == y
                if not k.any(): continue
                tr = (d[:, 0] >= y - 6) & (d[:, 0] < y)
                w = fitab(zs_raw[tr], zr[tr], var, a0)
                prm[var][y] = np.round(w, 2).tolist()
                X = np.stack([zs_raw[k], zr[k]], 1) if var == "MIX" else (zs_raw[k][:, None] if var == "S" else zr[k][:, None])
                p[k] = sg(X @ w)
            res[var] = p
        print("log-loss vs site actuel (‰, négatif = mieux) · bons favoris (points) · 2012-17 / 2018-22 / 2023-26")
        for var, p in res.items():
            cells = []
            for x, y in PER:
                k = (d[:, 0] >= x) & (d[:, 0] <= y)
                cells.append(f"{1000 * (LL(p[k]) - LL(pb[k])):+.2f}‰ {100 * ((p[k] > .5).mean() - (pb[k] > .5).mean()):+.2f}")
            extra = f"   α,β 2016/2020/2025 : {prm[var].get(2016)} {prm[var].get(2020)} {prm[var].get(2025)}" if var in prm else ""
            print(f"{var:<5} " + "   ".join(cells) + extra)
        k = d[:, 0] >= 2012
        print(f"   accord sur le favori Seeded vs service/retour : {100 * ((d[k, 2] > .5) == (d[k, 3 + ie] > .5)).mean():.1f} % ; "
              f"service/retour seul : {100 * (d[k, 3 + ie] > .5).mean():.1f} % de bons favoris (Seeded {100 * (d[k, 2] > .5).mean():.1f} %)")


if __name__ == "__main__":
    report() if sys.argv[1] == "report" else collect(sys.argv[1])
