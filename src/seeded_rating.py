"""
SEEDED RATING — le "vrai niveau" d'un joueur, noté sur 100 (façon UTR, à notre sauce)
=====================================================================================

Principe, match par match :
  1. On mesure la DOMINATION : % de points gagnés (ou de jeux si pas de stats).
  2. On la compare au niveau de l'adversaire -> "note de performance" du match.
     Ex : gagner 45 % des points contre Sinner = performance d'un très bon joueur.
  3. La note du joueur = moyenne pondérée de ses performances des 12 derniers mois
     (30 matchs max), les plus récentes pesant plus.
  4. Fiabilité : un joueur avec peu de matchs récents est "provisoire" ;
     sans match depuis 12 mois, il n'est plus classé.

La note finale mélange cette "note de domination" (30 %) et notre Elo (70 %) :
c'est le mélange qui prédit le mieux les matchs (testé sur 2023-2026, voir backtest).

Échelle : note sur 100. Repère : 10 points d'écart ≈ 70 % de chances de gagner
(sur un match en 2 sets gagnants).
"""

from collections import deque
import numpy as np
import pandas as pd
from seeded_model import EloModel, expected, is_indoor, pwin, RET_WEIGHT
import seeded_model as _sm

# ---- réglages (testés dans le backtest) ------------------------------------
WINDOW_DAYS = 365          # fenêtre glissante
MAX_MATCHES = 30           # nb max de matchs pris en compte
HALF_LIFE = 120            # un match de 4 mois pèse 2 fois moins qu'un match d'hier
SURFACE_BOOST = 2.0        # dans la note surface, un match sur la surface pèse x2
LEVEL_WEIGHT = {"G": 1.2, "M": 1.1, "F": 1.1}   # Grands Chelems / Masters un peu plus
SOURCE_WEIGHT = {"challenger": 0.85, "quali": 0.85}
RELIABLE_MIN = 15          # nb de matchs (12 mois) pour une note "fiable"
PROVISIONAL_MIN = 5        # en dessous : non classé

# Mesurés sur les données (2010-2022) — ne pas toucher sans relancer le backtest
C_SLOPE = 0.000659         # logit(% points gagnés) ≈ C_SLOPE × écart Elo
K_EQUIV = 0.65             # 1 point de "note de domination" ≈ 0.65 point Elo
BLEND = 0.30               # part de la note de domination dans la note finale

# Rythme (testé : seul effet de contexte retenu, v0.6) : chaque match joué sur les
# 14 derniers jours (tournoi en cours compris, qualifs comprises) ajoute ce bonus au
# niveau utilisé pour PRÉDIRE un match. Il n'entre pas dans la note affichée.
RHYTHM_ELO = 6.25
RHYTHM_DAYS = 14

# point 9d (7/12/2026) : écart de score dans l'Elo. Une victoire nette fait bouger l'Elo plus qu'une victoire serrée :
# K × (1 + 0,3 × z) (borné 0,3-2), z = part des points du vainqueur (row.dom) centrée-réduite avec la moyenne / l'écart-type
# mesurés AVANT 2005 ; × frein façon FiveThirtyEight 2,2 / (0,001 × écart Elo + 2,2) : quand le favori écrase un joueur bien
# plus faible, ça compte peu (on le savait déjà). Testé sur nos données (lab/mov_test.py, variante P30b) : log-loss
# ATP −1,0 / −1,6 / −1,2 ‰, WTA −1,3 / −1,9 / −1,7 ‰ (2012-17 / 2018-22 / 2023-26). Pas pour les abandons (poids réduit seul).
MOV_A = 0.30
MOV_REF = {"atp": (0.5564, 0.0409), "wta": (0.5703, 0.0468)}


def mov_factor(dom, d_elo, tour):
    """Multiplicateur du K de l'Elo selon la netteté de la victoire (dom = part des points du vainqueur)."""
    if dom != dom:
        return 1.0
    mu, sd = MOV_REF.get(tour, MOV_REF["atp"])
    return float(np.clip(1 + MOV_A * (dom - mu) / sd, 0.3, 2.0) * 2.2 / (0.001 * d_elo + 2.2))


# échelle /100 :  note = (niveau - OFFSET) / SCALE   (15 pts Elo = 1 point)
OFFSET, SCALE = 1000.0, 15.0


# point 12 (1/12/2026) : notes WTA décalées de +7 à l'affichage, pour que la n°1 et le haut du classement WTA
# ressemblent à ceux de l'ATP (écart moyen des tops 10 / 20 / 50 : 7,0 / 6,4 / 6,7). Simple décalage : la pente ne change pas,
# donc « 10 points d'écart ≈ 70 % » reste vrai et AUCUNE probabilité ne bouge (elles viennent des niveaux, pas des notes).
# point 9d (7/12/2026) : l'écart de score dans l'Elo écarte un peu les notes (top 10 / 20 / 50 : ATP +1,1, WTA +0,5 en moyenne)
# → décalage d'affichage ajusté pour garder la même échelle qu'avant (Sinner ~98,7 au lieu d'être bloqué à 100). Simple décalage :
# aucune probabilité ne change, l'écart ATP-WTA du point 12 reste le même.
NOTE_SHIFT = {"atp": -1.1, "wta": 6.5}


def to_100(r):
    import seeded_model
    return np.clip((np.asarray(r, dtype=float) - OFFSET) / SCALE + NOTE_SHIFT.get(seeded_model.CURRENT_TOUR, 0.0), 0, 100)


class SeededRating:
    def __init__(self, c=C_SLOPE, half_life=HALF_LIFE, surface_boost=SURFACE_BOOST,
                 max_matches=MAX_MATCHES, window=WINDOW_DAYS):
        """
        c : pente "écart de niveau -> domination" (mesurée sur les données) :
            logit(% de points) ≈ c × écart de note.
        """
        self.c = c
        self.half_life, self.surface_boost = half_life, surface_boost
        self.max_matches, self.window = max_matches, window
        self.hist = {}       # joueur -> deque de (jour, note_perf, poids, surface)
        self.recent = {}     # joueur -> deque de (jour, tournoi) pour le rythme
        self.back = {}       # point 14e : joueur -> 1 si son dernier match s'est fini par SON abandon
        self.age = {}        # point 8c : joueur -> (jour, âge) au dernier match connu
        self.otrend = {}     # point 8c : joueur -> deque de (jour, Elo général après le match)
        self.seen = {}       # point 8b : joueur -> deque des jours de ses matchs (365 derniers jours)
        self.elo = EloModel()

    # --- note actuelle d'un joueur -----------------------------------------
    def rating(self, pid, day, surface=None):
        if surface == "Indoor":      # note de domination : la salle compte comme du dur (testé : pas mieux à part)
            surface = "Hard"
        h = self.hist.get(pid)
        if h:
            vals, wts = [], []
            for d, perf, w, surf in h:
                age = day - d
                if age > self.window:
                    continue
                wt = w * 0.5 ** (age / self.half_life)
                if surface is not None and surf == surface:
                    wt *= self.surface_boost
                vals.append(perf); wts.append(wt)
            if wts:
                return float(np.average(vals, weights=wts))
        # pas de match récent : on se rabat sur l'Elo (sert de point de départ)
        return self.elo.rating(pid, surface or "Hard")

    def level(self, pid, day, surface=None):
        """NIVEAU FINAL (échelle Elo) = 70 % Elo + 30 % domination. Sert au
        classement ET aux simulations. surface=None -> niveau toutes surfaces."""
        elo = self.elo.overall.get(pid, self.elo.start) if surface is None else self.elo.rating(pid, surface)
        return (1 - BLEND) * elo + BLEND * K_EQUIV * self.rating(pid, day, surface)

    def n_rhythm(self, pid, day, tid=None):
        """Nb de matchs joués sur les 14 derniers jours (+ ceux déjà joués dans ce tournoi)."""
        return sum(1 for d, t in self.recent.get(pid, ()) if (tid is not None and t == tid) or 0 < day - d <= RHYTHM_DAYS)

    def level_match(self, pid, day, surface, tid=None):
        """Niveau utilisé pour prédire un match : niveau + bonus de rythme."""
        return (self.level(pid, day, surface) + RHYTHM_ELO * self.n_rhythm(pid, day, tid)
                - _sm.RET_BACK.get(_sm.CURRENT_TOUR, 0.0) * self.back.get(pid, 0)       # point 14e : 1er match après un abandon
                + self.young_bonus(pid, day))                                            # point 8c : jeunesse + tendance

    def young_feats(self, pid, day):
        """Point 8c : (A, T) = jeunesse max(0, 23 − âge)/5 et tendance de l'Elo général sur ~180 jours (/100)."""
        a = self.age.get(pid)
        A = max(0.0, 23 - (a[1] + (day - a[0]) / 365.25)) / 5 if a else 0.0
        h, T = self.otrend.get(pid), 0.0
        if h:
            old = h[0]
            for e in h:                       # dernière entrée à plus de 180 jours (sinon la plus ancienne)
                if day - e[0] > 180:
                    old = e
            if day - old[0] >= 120:           # tendance seulement avec au moins 4 mois de recul
                T = (self.elo.overall.get(pid, self.elo.start) - old[1]) / 100
        return A, T

    def young_bonus(self, pid, day):
        """Point 8c : bonus (échelle Elo) qui donne exactement βA·A + βT·T en logit après la pente de calibration."""
        bA, bT = _sm.YOUNG.get(_sm.CURRENT_TOUR, (0.0, 0.0))
        if _sm.CURRENT_TOUR == "wta" and not _sm.WTA_EXTRA:      # v0.58 : 8c WTA seulement avec les WTA 125/ITF
            return 0.0
        if not (bA or bT):
            return 0.0
        A, T = self.young_feats(pid, day)
        return (bA * A + bT * T) * 400 / np.log(10) / _sm.BASE_SLOPE.get(_sm.CURRENT_TOUR, 1.0)

    def unc(self, pid, day):
        """Point 8b : RD² de la note (peu de matchs sur 12 mois et/ou longue absence) ; 0 si inactif (ATP, ou pas validé)."""
        if not _sm.unc_active():
            return 0.0
        dq = self.seen.get(pid, ())
        n12 = sum(1 for d in dq if 0 <= day - d <= 365)
        last = max((d for d in dq if d <= day), default=None)
        gap = day - last if (last is not None and n12) else 365
        return _sm.unc_rd2(n12, gap)

    def note(self, pid, day, surface=None):
        """Le Seeded Rating sur 100."""
        return float(to_100(self.level(pid, day, surface)))

    def view(self, day, tid=None):
        """Objet compatible avec simulate_draw (niveaux figés au jour `day`, rythme compris)."""
        return _LevelView(self, day, tid)

    def fit(self, matches, stop_before_tourney=None):
        """Traite tout l'historique (s'arrête avant le tableau principal d'un tournoi)."""
        day = None
        for row in matches.itertuples(index=False):
            if (stop_before_tourney is not None and row.tourney_id == stop_before_tourney
                    and row.source == "main"):
                return row.day
            self.update(row)
            day = row.day
        return day

    @property
    def names(self):
        return self.elo.names

    def n_recent(self, pid, day):
        return sum(1 for d, *_ in self.hist.get(pid, ()) if day - d <= self.window)

    def last_day(self, pid):
        h = self.hist.get(pid)
        return h[-1][0] if h else None

    def prob(self, a, b, day, surface, slope=1.0):
        """Proba que a batte b (match en 2 sets gagnants)."""
        ra, rb = self.rating(a, day, surface), self.rating(b, day, surface)
        return pwin(slope * ra, slope * rb)

    # --- mise à jour après un match -----------------------------------------
    def update(self, row):
        day, surf = row.day, row.surface
        self.elo.names[row.winner_id], self.elo.names[row.loser_id] = row.winner_name, row.loser_name
        ret = bool(getattr(row, "ret", False))           # point 14e : abandon = compte à moitié
        rw_ = RET_WEIGHT if ret else 1.0
        dom = float(row.dom)
        if dom == dom:                                   # (un abandon avant le 1er jeu n'a pas de score : pas de domination)
            rw, rl = self.rating(row.winner_id, day), self.rating(row.loser_id, day)
            gap = np.log(dom / (1 - dom)) / self.c          # domination -> écart de niveau
            perf_w, perf_l = rl + gap, rw - gap
            w = rw_ * LEVEL_WEIGHT.get(row.tourney_level, 1.0) * SOURCE_WEIGHT.get(row.source, 1.0)
            for pid, perf in ((row.winner_id, perf_w), (row.loser_id, perf_l)):
                self.hist.setdefault(pid, deque(maxlen=self.max_matches)).append((day, perf, w, surf))
        for pid in (row.winner_id, row.loser_id):
            self.recent.setdefault(pid, deque(maxlen=25)).append((day, row.tourney_id))
        self.back[row.winner_id], self.back[row.loser_id] = 0, int(ret)
        mov = 1.0 if ret else mov_factor(dom, self.elo.overall.get(row.winner_id, self.elo.start)
                                         - self.elo.overall.get(row.loser_id, self.elo.start), _sm.CURRENT_TOUR)   # point 9d
        self.elo.update(row.winner_id, row.loser_id, surf, rw_ * mov * self.elo.multiplier(row), day, is_indoor(row))
        for pid, age in ((row.winner_id, getattr(row, "winner_age", None)), (row.loser_id, getattr(row, "loser_age", None))):
            if age is not None and age == age:                                   # point 8c
                self.age[pid] = (day, float(age))
            self.otrend.setdefault(pid, deque(maxlen=120)).append((day, self.elo.overall.get(pid, self.elo.start)))
        for pid in (row.winner_id, row.loser_id):                                 # point 8b
            dq = self.seen.setdefault(pid, deque())
            dq.append(day)
            while dq and day - dq[0] > 365:
                dq.popleft()


def fit_slope(matches, until=20190101, since=20100101):
    """Mesure c : de combien la domination aux points varie avec l'écart Elo."""
    e = EloModel()
    xs, ys = [], []
    for r in matches.itertuples(index=False):
        if since <= r.tourney_date < until and pd.notna(r.dom):
            diff = e.rating(r.winner_id, r.surface) - e.rating(r.loser_id, r.surface)
            xs.append(diff); ys.append(np.log(r.dom / (1 - r.dom)))
            xs.append(-diff); ys.append(-np.log(r.dom / (1 - r.dom)))
        e.update(r.winner_id, r.loser_id, r.surface, e.multiplier(r), r.day)
    xs, ys = np.array(xs), np.array(ys)
    return float((xs * ys).sum() / (xs * xs).sum())


class _LevelView:
    """Vue figée des niveaux à une date (utilisée par le simulateur de tableau)."""
    def __init__(self, sr, day, tid=None):
        self.sr, self.day, self.tid, self.names, self._cache = sr, day, tid, sr.elo.names, {}

    def rating(self, pid, surface):
        key = (pid, surface)
        if key not in self._cache:
            self._cache[key] = self.sr.level_match(pid, self.day, surface, self.tid)
        return self._cache[key]

    def unc(self, pid):
        """Point 8b : incertitude (RD²) figée au jour de la vue."""
        key = ("unc", pid)
        if key not in self._cache:
            self._cache[key] = self.sr.unc(pid, self.day)
        return self._cache[key]

    def display_level(self, pid, surface):
        """Niveau sans le bonus de rythme (pour afficher la note)."""
        key = ("disp", pid, surface)
        if key not in self._cache:
            self._cache[key] = self.sr.level(pid, self.day, surface)
        return self._cache[key]
