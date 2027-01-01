"""Prépare les données du site (outputs/site_data.json) à partir des données TennisMyLife et des sorties du backtest.
python build_data.py --wta  ->  outputs/site_data_wta.json (circuit féminin : fichiers *_wta, pas de WTA 125 / ITF dans la source)"""
import json, re, sys
import flags
from datetime import date
from pathlib import Path
import numpy as np
import pandas as pd
from seeded_model import load_matches, clean_minutes, psurf, is_indoor
import seeded_model as sm
from seeded_rating import SeededRating, to_100, RELIABLE_MIN, PROVISIONAL_MIN

from paths import STATE, DATA, OUT, YEAR, TOURNAMENTS
TOUR = "wta" if "--wta" in sys.argv else "atp"
SUF = "_wta" if TOUR == "wta" else ""
CONFIG = [t for t in json.loads((TOURNAMENTS / "tournaments.json").read_text()) if t.get("circuit", "atp") == TOUR]
FEATURED = next(t for t in CONFIG if t.get("featured"))
RAW_FILES = (lambda y: [DATA / f"{y}_wta.csv"]) if TOUR == "wta" else \
            (lambda y: [DATA / f"{y}.csv", DATA / f"{y}_challenger.csv", DATA / "atp_quali" / f"{y}_atp_quali.csv"])
ONGOING = [DATA / "wta_ongoing_tourneys.csv"] if TOUR == "wta" else [DATA / "ongoing_tourneys.csv", DATA / "challenger_ongoing_tourneys.csv"]

m = load_matches(DATA, 1995, YEAR, tour=TOUR)
# 8/12 (Cyrus) : pendant un tournoi (et parfois quelques jours après), la source donne le nom brut ou sponsorisé
# (« KJOBENHAVN OPEN », « Satul German Open », « Dove Men+Care Challenger de Temuco ») au lieu du nom habituel.
# 1) tournoi en cours qui a déjà eu lieu : nom de ses éditions précédentes (même fin de tourney_id, même circuit, < 4 ans) ;
# 2) sinon (tournoi nouveau, en cours ou fini depuis moins de 45 jours) : la ville du tableau relevé pour la page Tableaux,
#    reconnu par la date de début (± 3 jours) et les joueurs (au moins la moitié en commun) ;
# 3) sinon : nom brut, juste sans les MAJUSCULES.
def _clean_names():
    on, prev, out = {}, {}, {}
    for f in ONGOING:
        if f.exists():
            for r in pd.read_csv(f, usecols=["tourney_id", "tourney_name"], dtype=str).dropna().drop_duplicates("tourney_id").itertuples():
                on[r.tourney_id] = ("ch" if "challenger" in f.name else "m", r.tourney_name)
    for y in range(YEAR - 3, YEAR + 1):
        for f in RAW_FILES(y):
            if f.exists() and "quali" not in f.name:
                for r in pd.read_csv(f, usecols=["tourney_id", "tourney_name", "tourney_date"], dtype=str).dropna().drop_duplicates("tourney_id").itertuples():
                    k = ("ch" if "challenger" in f.name else "m", r.tourney_id.split("-")[-1])
                    prev.setdefault(k, []).append((r.tourney_date, r.tourney_id, r.tourney_name))
    draws = []
    _dx = OUT / "draws_index.json"
    for x in (json.loads(_dx.read_text()) if _dx.exists() else []):
        _f = OUT / "draws" / f"{x.get('slug')}_data.json"
        if x.get("circ") == TOUR and x.get("city") and _f.exists():
            pl = {p["name"] for p in json.loads(_f.read_text()).get("players", []) if not str(p["name"]).startswith("Qualifier")}
            draws.append((date.fromisoformat(x["start"]).toordinal(), pl, x["city"]))
    rec = m[m.day >= m.day.max() - 45]
    for tid, g in rec.groupby("tourney_id"):
        tid = str(tid)
        fam = "ch" if g.source.iloc[0] == "challenger" else "m"
        raw = str(g.tourney_name.iloc[0])
        if re.search(r"davis cup|billie jean|bjk cup|fed cup|united cup|atp cup|laver cup|hopman", raw, re.I):
            continue                                   # rencontres par équipes : même identifiant pour toutes, nom gardé tel quel
        olds = [e for e in prev.get((fam, tid.split("-")[-1]), []) if e[1] != tid and e[0][:4] < tid[:4]]
        if olds and tid in on:
            nm = max(olds)[2]
        elif olds:
            continue                                   # tournoi archivé qui a déjà eu lieu : on garde le nom de la source
        else:
            pl, d0 = set(g.winner_name) | set(g.loser_name), int(g.day.min())
            hit = [c for d_, p_, c in draws if abs(d_ - d0) <= 3 and len(pl & p_) >= 0.5 * len(pl)]
            nm = hit[0] if hit else (raw.title() if raw.isupper() else raw)
        if nm != raw:
            out[tid] = nm
    return out
TNAME = _clean_names()
if TNAME:
    m["tourney_name"] = [TNAME.get(str(t), n) for t, n in zip(m.tourney_id, m.tourney_name)]
    print("noms des tournois corrigés : " + ", ".join(sorted(set(TNAME.values()))))
# point 16 : date estimée de chaque match (affichage seulement ; le modèle garde la date de la source)
import match_dates
_recent = m[m.day >= m.day.max() - 400]
EST = match_dates.estimate(zip(_recent.tourney_id, _recent["round"], _recent.day, _recent.tourney_level), wta=(TOUR == "wta"))
# vraies dates relevées chez Matchstat (fetch_match_dates.py, cache privé) : (vainqueur, perdant) → dates des matchs
MSD = match_dates.load_real(DATA / f"match_dates_{TOUR}.json")
_msd_hit = _msd_try = 0
sr = SeededRating()
today = int(m.day.max())

# relevés mensuels de la note (24 derniers mois) pour la courbe des pages joueurs
t0 = date.fromordinal(today)
month_marks = []
for k in range(24, 0, -1):
    y, mo = t0.year, t0.month - k + 1
    while mo <= 0:
        y, mo = y - 1, mo + 12
    month_marks.append(date(y, mo, 1).toordinal())
monthly, mi = [], 0
# saison en cours : pour chaque tournoi du circuit principal, niveaux des inscrits juste avant le 1er match
SEASON_LV = ("G", "M", "500", "250", "F")
cur = m[(m.tourney_date // 10000 == YEAR) & (((m.source == "main") & m.tourney_level.isin(SEASON_LV)) | (m.source == "challenger"))]
entrants = {tid: set(g.winner_id) | set(g.loser_id) for tid, g in cur.groupby("tourney_id")}
season_snap = {}
pmatches = {}          # joueur -> ses matchs des 12 derniers mois (pour les pages joueurs)
snap30 = None
snap7 = None
# relevés hebdomadaires de la note (26 semaines) pour les mini-courbes de tendance
week_marks = [today - 7 * k for k in range(26, 0, -1)]
weekly, wi = [], 0
for r in m.itertuples(index=False):
    while wi < len(week_marks) and r.day >= week_marks[wi]:
        d0 = week_marks[wi]
        weekly.append({pid: sr.note(pid, d0) for pid in sr.hist if sr.n_recent(pid, d0) >= 5})
        wi += 1
    while mi < len(month_marks) and r.day >= month_marks[mi]:
        d0 = month_marks[mi]
        monthly.append({pid: round(sr.note(pid, d0), 1) for pid in sr.hist if sr.n_recent(pid, d0) >= 5})
        mi += 1
    if r.tourney_id in entrants and r.tourney_id not in season_snap and r.source != "quali":
        # même niveau que pour nos prédictions : note + bonus de rythme (matchs des 14 derniers jours)
        season_snap[r.tourney_id] = {pid: sr.level_match(pid, r.day, psurf(r)) for pid in entrants[r.tourney_id]}
    if snap7 is None and r.day >= today - 7:           # point 12 : notes d'il y a 7 jours (places gagnées / perdues)
        snap7 = {pid: sr.note(pid, r.day) for pid in sr.hist if sr.n_recent(pid, r.day) >= RELIABLE_MIN}
    if snap30 is None and r.day >= today - 30:
        snap30 = {pid: sr.note(pid, r.day) for pid in sr.hist if sr.n_recent(pid, r.day) >= RELIABLE_MIN}
    if r.day >= today - 365:
        for me, opp, won, opp_name, opp_rank in ((r.winner_id, r.loser_id, True, r.loser_name, r.loser_rank),
                                                  (r.loser_id, r.winner_id, False, r.winner_name, r.winner_rank)):
            pmatches.setdefault(me, []).append({
                "day": int(r.day), "t": r.tourney_name, "tid": None if str(r.tourney_id).startswith("MS-") else str(r.tourney_id), "lvl": r.tourney_level, "rd": r.round, "surf": r.surface, "in": is_indoor(r),
                "opp_id": opp, "opp": opp_name, "opp_note": round(float(to_100(sr.level(opp, r.day))), 1),
                "opp_atp": None if pd.isna(opp_rank) else int(opp_rank),
                "res": "W" if won else "L", "score": r.score, "src": r.source, "dom": round(100 * (r.dom if won else 1 - r.dom), 1),
                "bo": int(r.best_of), "min": None if r.ret else clean_minutes(r.minutes, r.best_of), **({"ret": 1} if r.ret else {}),   # point 14e : abandons affichés
                **dict(zip(("dday", "est"), EST.get((r.tourney_id, r.round), (int(r.day), False))))})
            _md = getattr(r, "mday", None)
            if _md is not None and _md == _md:                  # point 6 : WTA 125/ITF → vraie date du match (Matchstat)
                pmatches[me][-1].update(dday=int(_md), est=False)
            if pmatches[me][-1]["est"] and won:                 # une fois par match (côté vainqueur), puis recopié chez le perdant
                _msd_try += 1
                _real = match_dates.real_day(MSD, r.winner_name, r.loser_name, int(r.day), pmatches[me][-1]["dday"])
                if _real:
                    _msd_hit += 1
                    pmatches[me][-1].update(dday=_real, est=False)
            elif pmatches[me][-1]["est"]:
                _real = match_dates.real_day(MSD, r.winner_name, r.loser_name, int(r.day), pmatches[me][-1]["dday"])
                if _real:
                    pmatches[me][-1].update(dday=_real, est=False)
            if r.round == "RR" and pmatches[me][-1]["est"]:      # poules : 3 matchs étalés (début +1, +3, +5 jours)
                _k = sum(1 for x in pmatches[me][:-1] if x["t"] == r.tourney_name and x["rd"] == "RR" and x["est"] and x["day"] == int(r.day))
                pmatches[me][-1]["dday"] = int(r.day) + 1 + 2 * _k
    sr.update(r)
print(f"dates des matchs : {_msd_hit} sur {_msd_try} matchs sans date dans la source retrouvés chez Matchstat ({len(MSD)} paires en cache)")
while len(monthly) < len(month_marks):          # mois pas encore atteints (sécurité)
    monthly.append({})

both = pd.concat([
    m[["winner_id", "winner_rank", "winner_ioc", "day"]].set_axis(["id", "rank", "ioc", "day"], axis=1),
    m[["loser_id", "loser_rank", "loser_ioc", "day"]].set_axis(["id", "rank", "ioc", "day"], axis=1)])
last = both.sort_values("day").drop_duplicates("id", keep="last").set_index("id")
# point 5 : rang ATP/WTA = celui du dernier match où il est connu ; « ancien » s'il date de plus de 3 semaines
# avant le dernier match du circuit principal dans nos données (on n'a pas de source de classement officiel : on le signale au lieu de le cacher)
last_rk = both.dropna(subset=["rank"]).sort_values("day").drop_duplicates("id", keep="last").set_index("id")
DATA_DAY, RANK_STALE = int(m[m.source == "main"].day.max()), 21     # dernier match du circuit principal (hors saison : les rangs bougent peu)

def avg_min(pm):
    out = {}
    for bo in (3, 5):
        v = [x["min"] for x in pm if x["bo"] == bo and x["min"]]
        out[f"m{bo}"] = round(sum(v) / len(v)) if len(v) >= 3 else None
        out[f"n{bo}"] = len(v)
    return out

rows = []
for pid in sr.hist:
    n = sr.n_recent(pid, today)
    if n < RELIABLE_MIN:
        continue
    rows.append({"id": pid, "name": sr.names[pid], "ioc": str(last.at[pid, "ioc"]) if pid in last.index else "",
                 "note": round(sr.note(pid, today), 1), "hard": round(sr.note(pid, today, "Hard"), 1),
                 "clay": round(sr.note(pid, today, "Clay"), 1), "grass": round(sr.note(pid, today, "Grass"), 1),
                 "indoor": round(sr.note(pid, today, "Indoor"), 1),      # point 26 : dur en salle
                 "atp": int(last_rk.at[pid, "rank"]) if pid in last_rk.index else None,
                 "atp_d": date.fromordinal(int(last_rk.at[pid, "day"])).isoformat() if pid in last_rk.index else None,
                 "atp_old": bool(pid in last_rk.index and DATA_DAY - int(last_rk.at[pid, "day"]) > RANK_STALE),
                 "d30": round(sr.note(pid, today) - snap30[pid], 1) if snap30 and pid in snap30 else None,
                 "inactive": bool(today - sr.last_day(pid) > 90),
                 "n14": sr.n_rhythm(pid, today),
                 "rb": int(sr.back.get(pid, 0)),     # point 14e : son dernier match s'est fini par son abandon
                 "yb": round(sr.young_bonus(pid, today), 1),   # point 8c : prime jeunesse / tendance (Elo, probabilités seulement)
                 "u": round(sr.unc(pid, today), 3),             # point 8b : incertitude (RD²), WTA seulement (0 sinon)
                 # point 23 : durée moyenne d'un match terminé (12 mois), séparément en 2 et 3 sets gagnants — info brute
                 **avg_min(pmatches.get(pid, [])),
                 "spark": [round(w[pid], 1) if pid in w else None for w in weekly] + [round(sr.note(pid, today), 1)]})
df = pd.DataFrame(rows).sort_values("note", ascending=False).reset_index(drop=True)
df["rank"] = df.index + 1
# point 12 : places gagnées (+) / perdues (−) en 7 jours dans le classement Seeded (None = pas classé il y a 7 jours)
if snap7 is None:                                      # aucun match depuis 7 jours : rien n'a bougé
    snap7 = {pid: sr.note(pid, today) for pid in df.id}
_r7 = {pid: i + 1 for i, pid in enumerate(sorted(snap7, key=lambda q: -snap7[q]))}
df["mv"] = pd.array([(_r7[pid] - rk) if pid in _r7 else None for pid, rk in zip(df.id, df["rank"])], dtype="Int64")
# point 5 : classement OFFICIEL du jour (Matchstat, data/rankings_*.json, cache privé du robot) quand il existe ;
# sinon (joueur hors top 500 ou nom pas retrouvé) on garde le rang du dernier match, avec « ≈ » s'il est ancien.
import unicodedata
_n = lambda x: "".join(c for c in unicodedata.normalize("NFKD", str(x)).lower() if c.isalnum())
RANK_OFF = None
_rf = DATA / f"rankings_{TOUR}.json"
try:
    _rj = json.loads(_rf.read_text()) if _rf.exists() else None
    if _rj and (today - date.fromisoformat(_rj["date"]).toordinal()) <= 14:
        RANK_OFF = _rj["date"]
        _by = {_n(x["name"]): x["pos"] for x in _rj["rows"]}
        _ln = {}
        for x in _rj["rows"]:                                   # secours : nom de famille + pays (s'il est unique)
            _ln.setdefault((_n(x["name"].split()[-1]), x.get("ioc")), []).append(x["pos"])
        def _off(name, ioc):
            if _n(name) in _by:
                return _by[_n(name)]
            c = _ln.get((_n(str(name).split()[-1]), ioc), [])
            return c[0] if len(c) == 1 else None
        _pos = [_off(r.name, r.ioc) for r in df.itertuples(index=False)]
        _hit = [p_ is not None for p_ in _pos]
        df.loc[_hit, "atp"] = [p_ for p_ in _pos if p_ is not None]
        df.loc[_hit, "atp_d"] = RANK_OFF
        df.loc[_hit, "atp_old"] = False
        df["atp_off"] = _hit
        print(f"classement officiel du {RANK_OFF} : {sum(_hit)} joueurs retrouvés sur {len(df)}")
except Exception as e:                                          # jamais bloquant
    print("classement officiel ignoré :", e)
if "atp_off" not in df:
    df["atp_off"] = False
df["atp"] = df["atp"].astype("Int64")
df["gap"] = (df.atp - df["rank"]).where(~df.atp_old)          # pas d'écart calculé sur un rang ancien (point 5)
top = df.head(300)

ao = pd.read_csv(OUT / f"{FEATURED['slug']}.csv").head(16)
bilan = pd.read_csv(OUT / f"bilan_grands_chelems{SUF}.csv")
calib = pd.read_csv(OUT / f"calibration_titres{SUF}.csv")

# ---- comparateur : face-à-face (tous niveaux, abandons compris, forfaits exclus) + forme récente
idx = {pid: i for i, pid in enumerate(top.id)}
# ---- 18/12 (point 13, demande de Cyrus) : un joueur qui sort du top 300 garde sa page Google (mise à jour chaque nuit, mention
# « hors top 300 »). state/seo_keep*.json = la liste de tous les joueurs passés par le top 300 (id, nom, dates : rien d'autre).
_kf = STATE / f"seo_keep{SUF}.json"
try:
    KEEP = json.loads(_kf.read_text()) if _kf.exists() else {}
except ValueError:
    KEEP = {}
# 21/12 : date de sortie = jour réel du passage du robot (pas le dernier jour des données, qui peut dater de plusieurs jours)
_tdi = date.fromordinal(today).isoformat() if __import__("os").environ.get("SEEDED_TODAY") else date.today().isoformat()
for _r in top.itertuples(index=False):
    _k = KEEP.setdefault(_r.id, {"n": _r.name, "in": _tdi})
    _k["n"], _k["out"] = _r.name, None
for _pid, _k in KEEP.items():
    if _pid not in idx and not _k.get("out"):
        _k["out"] = _tdi
FORMER = [p_ for p_, k_ in KEEP.items() if k_.get("out") and p_ in sr.hist]
FSET = set(FORMER)
if not __import__("os").environ.get("SEEDED_TODAY"):          # aperçu à date simulée : rien n'est enregistré
    _kf.write_text(json.dumps(KEEP, ensure_ascii=False, indent=0, sort_keys=True))
if __import__("os").environ.get("SEEDED_FORMER_DEMO"):     # APERÇU UNIQUEMENT : les joueurs juste derrière le 300e font comme s'ils étaient sortis
    for _pid in list(df.id[300:300 + int(__import__("os").environ["SEEDED_FORMER_DEMO"])]):
        KEEP[_pid] = {"n": sr.names[_pid], "in": _tdi, "out": _tdi}; FORMER.append(_pid); FSET.add(_pid)
print("fiches gardées hors top 300 :", len(FORMER))
RAWCOLS = {"tourney_id", "tourney_name", "tourney_level", "surface", "indoor", "tourney_date", "round", "winner_id", "loser_id", "score",
           "winner_age", "winner_hand", "winner_ht", "loser_age", "loser_hand", "loser_ht", "winner_name", "loser_name", "winner_ioc", "loser_ioc", "winner_rank", "loser_rank",
           "winner_seed", "loser_seed", "winner_entry", "loser_entry"}                 # point 9 : têtes de série et statuts des tableaux passés
frames = []
for y in range(1990, YEAR + 1):
    for f in RAW_FILES(y):
        if f.exists():
            frames.append(pd.read_csv(f, usecols=lambda c: c in RAWCOLS, dtype={"winner_id": str, "loser_id": str, "tourney_level": str}))
for f in ONGOING:
    if f.exists():
        frames.append(pd.read_csv(f, usecols=lambda c: c in RAWCOLS, dtype={"winner_id": str, "loser_id": str, "tourney_level": str}))
allm = pd.concat(frames).drop_duplicates(["tourney_date", "tourney_name", "round", "winner_id", "loser_id"])
if TNAME:
    allm["tourney_name"] = [TNAME.get(str(t), n) for t, n in zip(allm.tourney_id, allm.tourney_name)]
# point 26 : « Indoor » pour le dur en salle (face-à-face et forme : la page compte le dur ET la salle sur « Dur »)
from seeded_model import WTA_INDOOR, WTA_INDOOR_YEARS
_yr = pd.to_numeric(allm.tourney_date, errors="coerce") // 10000
_in = allm.get("indoor", pd.Series(None, index=allm.index)).astype(str).eq("I")
if TOUR == "wta":
    _in |= allm.tourney_name.isin(WTA_INDOOR) | pd.Series([n in WTA_INDOOR_YEARS and y in WTA_INDOOR_YEARS[n] for n, y in zip(allm.tourney_name, _yr)], index=allm.index)
allm.loc[allm.surface.isin(["Hard", "Carpet"]) & _in, "surface"] = "Indoor"
allm_all = allm.copy()                          # finales gagnées par abandon ou forfait comprises
allm = allm[~allm.score.fillna("W/O").str.contains("W/O|unfinished")]
both_top = allm[allm.winner_id.isin(idx) & allm.loser_id.isin(idx)].sort_values("tourney_date")
h2h = {}
for r in both_top.itertuples(index=False):
    a, b = idx[r.winner_id], idx[r.loser_id]
    key = f"{min(a, b)}-{max(a, b)}"
    d = str(r.tourney_date)
    h2h.setdefault(key, []).append([f"{d[:4]}-{d[4:6]}-{d[6:]}", r.tourney_name, r.round, str(r.surface),
                                    0 if a < b else 1, str(r.score)])      # 0 = le plus petit index a gagné
# pays de tous les joueurs vus dans les données (dernier pays connu) → drapeau aussi pour les adversaires hors top 300
_io = pd.concat([allm_all[["tourney_date", "winner_id", "winner_name", "winner_ioc"]].set_axis(["d", "id", "n", "ioc"], axis=1),
                 allm_all[["tourney_date", "loser_id", "loser_name", "loser_ioc"]].set_axis(["d", "id", "n", "ioc"], axis=1)])
_io = _io.sort_values("d").drop_duplicates("id", keep="last")
PISO = {pid: flags.iso_player(flags.fix_ioc(n, ioc)) for pid, n, ioc in zip(_io.id, _io.n, _io.ioc)}
PISO = {k: v for k, v in PISO.items() if v}
form = {}
recent_all = allm[(allm.winner_id.isin(idx) | allm.loser_id.isin(idx))].sort_values("tourney_date", ascending=False)
names = dict(zip(m.winner_id, m.winner_name)) | dict(zip(m.loser_id, m.loser_name))
for pid, i in idx.items():
    g = recent_all[(recent_all.winner_id == pid) | (recent_all.loser_id == pid)].head(10)
    form[i] = [[f"{str(r.tourney_date)[:4]}-{str(r.tourney_date)[4:6]}-{str(r.tourney_date)[6:]}", r.tourney_name, r.round,
                str(r.surface), names.get(r.loser_id if r.winner_id == pid else r.winner_id, "?"),
                "W" if r.winner_id == pid else "L", str(r.score), PISO.get(r.loser_id if r.winner_id == pid else r.winner_id)] for r in g.itertuples(index=False)]
print("face-à-face :", len(h2h), "paires,", sum(len(v) for v in h2h.values()), "matchs")

# ---- point 10 : palmarès (finales depuis 1990, gagnées ET perdues ; titres par abandon ou forfait compris)
# Épreuves par équipes et exhibitions retirées (pas des titres) : Coupe Davis / BJK Cup, United Cup, ATP Cup,
# World Team Cup, Next Gen Finals, Grand Slam Cup, Laver Cup, Hopman Cup.
_TEAM = r"United Cup|ATP Cup|World Team|Next ?Gen|Grand Slam Cup|Laver Cup|Hopman|BJK Cup|Fed Cup|Davis Cup"
_fin = allm_all[(allm_all["round"] == "F") & (allm_all.tourney_level.astype(str) != "D")
                & ~allm_all.tourney_name.astype(str).str.contains(_TEAM, regex=True)]
_fin = _fin.sort_values("tourney_date", ascending=False).drop_duplicates(["tourney_name", "winner_id", "loser_id", "tourney_date"])
_PD_OK = set(_fin.tourney_id.astype(str))        # point 9 : tous les tournois finis depuis 1990 ont leur tableau complet
# Pays hôte des Masters de fin d'année et des JO (le nom seul ne suffit pas : « Tour Finals », « Olympics »…)
_HOST_F = ({**{y: "de" for y in range(1990, 2000)}, 2000: "pt", 2001: "au", 2002: "cn", 2003: "us", 2004: "us",
            **{y: "cn" for y in range(2005, 2009)}, **{y: "gb" for y in range(2009, 2021)}, **{y: "it" for y in range(2021, 2031)}}
           if TOUR != "wta" else
           {**{y: "us" for y in range(1990, 2001)}, 2001: "de", **{y: "us" for y in range(2002, 2006)}, 2006: "es", 2007: "es",
            **{y: "qa" for y in range(2008, 2011)}, **{y: "tr" for y in range(2011, 2014)}, **{y: "sg" for y in range(2014, 2019)},
            2019: "cn", 2021: "mx", 2022: "us", 2023: "mx", **{y: "sa" for y in range(2024, 2031)}})
_HOST_O = {1992: "es", 1996: "us", 2000: "au", 2004: "gr", 2008: "cn", 2012: "gb", 2016: "br", 2021: "jp", 2024: "fr", 2028: "us"}
def evkey(n):            # clé d'un tournoi pour son historique : « Adelaide-1 », « Nottingham 1 », « Lyon (Decines-Charpieu) » → même tournoi
    import unicodedata as _u
    n = _u.normalize("NFKD", str(n)).encode("ascii", "ignore").decode().lower().strip()
    n = re.sub(r"[-\s]+\d+$", "", n)
    return re.sub(r"\s*\(.*\)$", "", n)
EV_ALIAS = {"london": "queen's club"} if TOUR == "wta" else {}      # WTA : le tournoi de Londres = Queen's Club
palm, pal_isos, evh, _pd_meta = {}, set(), {}, {}
for r in _fin.itertuples(index=False):
    d = str(r.tourney_date)
    lv = str(r.tourney_level)
    if lv in ("A", "W", "YEC"):        # anciens codes : A (ATP) = tournoi « classique », W / YEC (WTA) = Masters de fin d'année
        lv = "250" if lv == "A" else ("F" if re.search(r"Championship|Finals", str(r.tourney_name)) else "W")   # W : ancien tournoi WTA sans catégorie connue
    tn, y = str(r.tourney_name), int(d[:4])
    tn = re.sub(r"-\d$", "", tn)       # « Adelaide-1 » → « Adelaide »
    if lv == "F" and not re.search(r"Zhuhai|Elite|Tournament of Champions", tn):     # attention : « Championship » contient « Champions »
        tn, iso = ("WTA Finals" if TOUR == "wta" else "ATP Finals"), _HOST_F.get(y)
    elif lv == "F":
        iso = "cn" if re.search(r"Zhuhai|Elite", tn) else ("id" if y <= 2012 else "bg")
    elif lv == "O":
        tn, iso = "Olympics", _HOST_O.get(y)
    else:
        iso = flags.iso_tourney(tn)
    pal_isos.add(iso)
    _pd_meta[str(r.tourney_id)] = (tn, lv, iso)        # point 9 : nom, catégorie et pays du tournoi pour son tableau
    wn, ln = ("?" if pd.isna(r.winner_name) else str(r.winner_name)), ("?" if pd.isna(r.loser_name) else str(r.loser_name))
    # point 10 bis : historique de chaque tournoi (anciens vainqueurs), séparé Challenger / circuit principal
    evh.setdefault(("C|" if lv == "C" else "") + evkey(tn), []).append(
        [y, wn, idx.get(r.winner_id), PISO.get(r.winner_id), ln, idx.get(r.loser_id), PISO.get(r.loser_id),
         "" if pd.isna(r.score) else str(r.score), "" if pd.isna(r.surface) else str(r.surface), lv, iso, str(r.tourney_id)])
    pal_isos |= {PISO.get(r.winner_id), PISO.get(r.loser_id)}
    for me, opp, won in ((r.winner_id, r.loser_id, 1), (r.loser_id, r.winner_id, 0)):
        if me in idx or me in FSET:
            on = r.loser_name if won else r.winner_name
            palm.setdefault(me, []).append([f"{d[:4]}-{d[4:6]}-{d[6:8]}", tn, lv, "" if pd.isna(r.surface) else str(r.surface),
                                            "?" if pd.isna(on) else str(on), idx.get(opp), "" if pd.isna(r.score) else str(r.score), won, iso, PISO.get(opp), ("C|" if lv == "C" else "") + evkey(tn),
                                            str(r.tourney_id)])
print("palmarès :", sum(sum(x[7] for x in v) for v in palm.values()), "titres et",
      sum(sum(1 - x[7] for x in v) for v in palm.values()), "finales perdues pour", len(palm), "joueurs")

# ---- pages joueurs (tout le top 300)
bio_rows = pd.concat([
    allm[["tourney_date", "winner_id", "winner_age", "winner_hand", "winner_ht"]].set_axis(["d", "id", "age", "hand", "ht"], axis=1),
    allm[["tourney_date", "loser_id", "loser_age", "loser_hand", "loser_ht"]].set_axis(["d", "id", "age", "hand", "ht"], axis=1)])
bio_rows = bio_rows[bio_rows.id.isin(set(idx) | FSET)].sort_values("d")
bio = {}
for pid, g in bio_rows.groupby("id"):
    ag = g.dropna(subset=["age"])
    age = None
    if len(ag):
        d = str(int(ag.d.iloc[-1]))
        age = float(ag.age.iloc[-1]) + (today - date(int(d[:4]), int(d[4:6]), int(d[6:])).toordinal()) / 365.25
    hand = g.hand.dropna()
    ht = g.ht.dropna()
    bio[pid] = {"age": None if age is None else int(age), "hand": hand.iloc[-1] if len(hand) and hand.iloc[-1] in ("R", "L") else None,
                "ht": int(ht.iloc[-1]) if len(ht) else None}
# ---- point 20 : fiche complète — meilleur classement et bilan en carrière (nos données, depuis 1990) + fiche Matchstat
_rk = pd.concat([allm_all[["tourney_date", "winner_id", "winner_rank"]].set_axis(["d", "id", "rk"], axis=1),
                 allm_all[["tourney_date", "loser_id", "loser_rank"]].set_axis(["d", "id", "rk"], axis=1)])
_rk = _rk[_rk.id.isin(idx)].dropna(subset=["rk"]).sort_values(["rk", "d"])
BEST = {pid: (int(g.rk.iloc[0]), str(int(g.d.iloc[0]))) for pid, g in _rk.groupby("id")}
_car = allm[(allm.tourney_level.astype(str) != "C") & ~allm["round"].astype(str).str.startswith("Q")]
CAREER = {pid: [int((_car.winner_id == pid).sum()), int((_car.loser_id == pid).sum())] for pid in list(idx) + FORMER}
try:
    _pf = json.loads((DATA / f"ms_profiles_{TOUR}.json").read_text())
except (OSError, ValueError):
    _pf = {}
PROF = {_n(k): v for k, v in _pf.items() if "error" not in v}
_avec = [r.name for r in top.itertuples(index=False) if _n(r.name) in PROF]
print("fiches joueurs :", len(_avec), "fiches Matchstat sur", len(top), ("· " + ", ".join(_avec[:40])) if _avec else "")
def _fiche(r):
    p = PROF.get(_n(r.name), {})
    b, f = BEST.get(r.id), {k: p.get(k) for k in ("birthday", "birthplace", "residence", "plays", "coach", "turned_pro", "weight", "height") if p.get(k)}
    if b:
        f["best"], f["best_d"] = b[0], f"{b[1][:4]}-{b[1][4:6]}-{b[1][6:8]}"
    f["car"] = CAREER.get(r.id)
    return f
mlabels = [date.fromordinal(d).strftime("%b %y") for d in month_marks]
SURFS = ["Hard", "Clay", "Grass"]
def _pentry(r):
    pm = pmatches.get(r.id, [])
    wl = lambda ms: [sum(x["res"] == "W" for x in ms), sum(x["res"] == "L" for x in ms)]
    wins = [x for x in pm if x["res"] == "W"]
    _wr = [x for x in wins if not x.get("ret")]                      # point 14e : plus belle victoire jamais sur abandon
    best = max(_wr, key=lambda x: x["opp_note"]) if _wr else None
    rec = sorted(pm, key=lambda x: (x["dday"], x["day"]), reverse=True)[:15]
    fmt_m = lambda x: {**{k: v for k, v in x.items() if k not in ("day", "dday", "est", "opp_id", "lvl", "src", "bo", "in")
                          and not (k == "tid" and v not in _PD_OK)},     # (point 9 : tid gardé seulement si le tournoi est fini → lien vers son tableau)
                       "date": date.fromordinal(x["dday"]).strftime("%d %b %y"), **({"e": 1} if x["est"] else {}), "opp_iso": PISO.get(x["opp_id"]),
                       "opp_i": idx.get(x["opp_id"])}
    return {
        "id": r.id, "bio": bio.get(r.id, {}), "fiche": _fiche(r),
        "history": [[lb, mm.get(r.id)] for lb, mm in zip(mlabels, monthly)] + [["Now", r.note]],
        "record": {"all": wl(pm), **{s.lower(): wl([x for x in pm if x["surf"] == s]) for s in SURFS}, "indoor": wl([x for x in pm if x["in"]]),
                   "top10": wl([x for x in pm if x["opp_atp"] and x["opp_atp"] <= 10]),
                   "main": wl([x for x in pm if x["src"] == "main" and x["lvl"] != "D"])},
        "titles": sum(1 for x in pm if x["res"] == "W" and x["rd"] == "F"),
        "pal": palm.get(r.id, []),
        "best": None if best is None else fmt_m(best),
        "last_day": date.fromordinal(max(x["dday"] for x in pm)).strftime("%d %b %Y") if pm else None,
        "last_e": bool(pm) and max(pm, key=lambda x: x["dday"])["est"],
        "recent": [fmt_m(x) for x in rec]}
players = [_pentry(r) for r in top.itertuples(index=False)]
# ---- point 6a : Service / Retour (12 mois, corrigés du niveau de l'adversaire ; hors note Seeded)
import skills, flags
_skf = [f for y in (YEAR - 1, YEAR) for f in RAW_FILES(y)] + ONGOING
SK, _skr = skills.compute(_skf, today, list(top.id), scale=0.8 if TOUR == "wta" else 1.0)
_SKK = ("sv", "rt", "bps", "bpc")
def _skrow(pid):          # compact pour le classement : {surface: [service, retour, balles de break sauvées, converties]}
    return {sk: [v.get(k) for k in _SKK] for sk, v in SK.get(pid, {}).items()} or None
print("compartiments :", len(SK), "joueurs classés (service/retour)")
print("pages joueurs :", len(players), "| ex.", top.iloc[0]["name"], players[0]["record"], "titres", players[0]["titles"])

# ---- saison en cours : vainqueurs et place du vainqueur dans nos favoris d'avant-tournoi
season = []
for tid, g in cur.groupby("tourney_id"):
    g = g.sort_values("day")
    fin = allm_all[(allm_all.tourney_id == tid) & (allm_all["round"] == "F")]
    sn = season_snap.get(tid, {})
    order = sorted(sn, key=sn.get, reverse=True)
    row = {"d": date.fromordinal(int(g.day.min())).strftime("%Y-%m-%d"), "name": g.tourney_name.iloc[0],
           "cat": "C" if g.source.iloc[0] == "challenger" else g.tourney_level.iloc[0],
           "surf": "IH" if (g.surface.iloc[0] == "Hard" and str(g.indoor.iloc[0]) == "I") else {"Hard": "H", "Clay": "CL", "Grass": "G"}.get(g.surface.iloc[0], "H"),
           "fav": names.get(order[0]) if order else None, "fav_i": idx.get(order[0]) if order else None}
    if len(fin):
        f = fin.iloc[-1]
        row.update({"win": names.get(f.winner_id, "?"), "win_i": idx.get(f.winner_id), "fin": names.get(f.loser_id, "?"), "fin_i": idx.get(f.loser_id), "score": f.score,
                    "win_rk": order.index(f.winner_id) + 1 if f.winner_id in order else None, "n": len(order)})
    season.append(row)
season.sort(key=lambda x: x["d"])
_calf = TOURNAMENTS / f"calendar_2027{SUF}.json"
CAL = json.loads(_calf.read_text()) if _calf.exists() else {"events": [], "source": None}
# point 30 : Challengers 2027, publiés par l'ATP en plusieurs fois (tools/import_challengers.py)
# 26/12 : côté WTA, même liste pour les WTA 125 (calendrier officiel WTA, tournaments/wta125_2027.json)
_chf = TOURNAMENTS / ("challenger_2027.json" if TOUR == "atp" else "wta125_2027.json")
_ch = json.loads(_chf.read_text()) if _chf.exists() else {"events": [], "asof": None}
CAL["ch"], CAL["ch_asof"] = _ch["events"], _ch.get("asof")
for e in CAL["ch"]:
    e["iso"] = flags.IOC.get(e.get("ctry"))          # point 1 : drapeau du pays du Challenger
    e["cat"] = "C"
# point 10 bis : lien de chaque tournoi du calendrier vers son historique (gardé seulement si on a des finales passées)
# 8/12 (signalé par Cyrus : pas de 2026 pour Monte-Carlo) : la source change parfois le NOM d'un tournoi d'une année à l'autre
# (« Monte Carlo Masters » → « Monte Carlo », « Shanghai Masters » → « Shanghai » ; WTA : Montréal / Toronto en alternance).
# On complète l'historique avec les finales qui ont le MÊME identifiant de tournoi (fin du tourney_id, ex. 410 = Monte-Carlo)
# que ses éditions récentes, seulement pour des années pas déjà présentes et postérieures à sa 1re édition connue (une licence
# reprise par une autre ville avant cette date n'est donc jamais mélangée).
_ev_by_suf = {}
for _k, _lst in evh.items():
    for _x in _lst:
        _ev_by_suf.setdefault((_k.startswith("C|"), str(_x[11]).split("-")[-1]), []).append(_x)
def _merge_hist(k):
    lst = evh.get(k, [])
    if not lst:
        return lst
    ys = {x[0] for x in lst}
    sufs = {str(x[11]).split("-")[-1] for x in lst if x[0] >= max(ys) - 5}
    extra = [x for sf in sufs for x in _ev_by_suf.get((k.startswith("C|"), sf), []) if x[0] not in ys and x[0] >= min(ys)]
    if not extra:
        return lst
    seen, out = set(), []
    for x in sorted(lst + extra, key=lambda x: -x[0]):
        if x[0] not in seen:
            seen.add(x[0]); out.append(x)
    return out
EVH = {}
_no26 = []
for e in CAL["events"] + CAL["ch"]:
    k = ("C|" if e.get("cat") == "C" else "") + (("wta finals" if TOUR == "wta" else "atp finals") if e.get("cat") == "F" else EV_ALIAS.get(evkey(e["name"]), evkey(e["name"])))
    if k in evh:
        e["hk"] = k
        EVH[k] = _merge_hist(k)
        if not any(x[0] == date.today().year for x in EVH[k]) and e.get("cat") != "T":
            _no26.append(e["name"])
    elif e.get("cat") != "T":
        _no26.append(e["name"] + " (aucun historique)")
print(f"historiques du calendrier : {len(EVH)} tournois ; sans édition {date.today().year} dans nos données : " + (", ".join(_no26) or "aucun"))
# ---- point 9 : tableau complet de chaque tournoi passé (finales du palmarès des 300 + historique des tournois du calendrier)
# Fichiers à part (outputs/pd[_wta]/<id>.json), chargés à la demande par la page #draw/<id>.
PD_R = ["R128", "R64", "R32", "R16", "QF", "SF", "F"]
_fin_info = {str(r.tourney_id): r for r in _fin.itertuples(index=False)}
_pd_need = _PD_OK
_pd_m = allm_all[allm_all.tourney_id.astype(str).isin(_pd_need)]
PD_DIR = OUT / f"pd{SUF}"
PD_DIR.mkdir(exist_ok=True)
for f in PD_DIR.glob("*.json"):
    f.unlink()
def _seed(v):
    try:
        return str(int(float(v)))
    except (TypeError, ValueError):
        return None
_pd_n, _pd_bytes = 0, 0
for tid, g in _pd_m.groupby(_pd_m.tourney_id.astype(str)):
    g = g.drop_duplicates(["round", "winner_id", "loser_id"])
    main = g[g["round"].isin(PD_R)]
    if main.empty or "F" not in set(main["round"]):
        continue
    present = [x for x in PD_R if x in set(main["round"])]
    by_p = {rd: {} for rd in present}                 # même logique que seeded_model.build_bracket, avec des dictionnaires (rapide)
    for rd, w, l in zip(main["round"], main.winner_id, main.loser_id):
        by_p[rd].setdefault(w, (w, l)); by_p[rd].setdefault(l, (w, l))
    def _exp(pl, k):
        if k < 0:
            return [pl]
        mm = by_p[present[k]].get(pl)
        if mm is None:
            return [pl] + [None] * (2 ** (k + 1) - 1)
        return _exp(pl, k - 1) + _exp(mm[1] if mm[0] == pl else mm[0], k - 1)
    fw, fl = next(iter(by_p["F"].values()))
    order = _exp(fw, len(present) - 2) + _exp(fl, len(present) - 2)
    # ordre officiel : notre source ne donne pas la place de chaque joueur dans le tableau. On la retrouve avec les têtes
    # de série, comme au tirage : n°1 tout en haut, n°2 tout en bas ; dans la moitié haute, chaque partie a sa meilleure
    # tête de série en haut, dans la moitié basse en bas. Sans tête de série dans une partie : ordre laissé tel quel.
    _sd = {}
    for side in ("winner", "loser"):
        for pid_, s_ in zip(main[f"{side}_id"], main.get(f"{side}_seed", [None] * len(main))):
            v_ = _seed(s_)
            if v_:
                _sd[pid_] = int(v_)
    _byes = [order[i] if order[i + 1] is None else order[i + 1] for i in range(0, len(order) - 1, 2)
             if (order[i] is None) != (order[i + 1] is None)]
    for pid_ in _byes:                                # exempté du 1er tour = forcément une des meilleures têtes de série,
        _sd.setdefault(pid_, len(_byes) + 0.5)        # même si notre source a oublié de l'indiquer
    def _best(seg):
        return min((_sd.get(x, 999) for x in seg if x is not None), default=999)
    def _place(seg, end, half):
        # règle des tirages : dans une partie, sa meilleure tête de série est au bout « end » (haut ou bas) ; la 2e
        # meilleure est au bout opposé (n°1 ligne 1 et n°5-8 en bas du 1er quart…), sauf au niveau des moitiés où la n°3/4
        # est en haut du 2e quart (moitié haute) ou en bas du 3e quart (moitié basse).
        if len(seg) < 2:
            return seg
        h = len(seg) // 2
        a_, b_ = seg[:h], seg[h:]
        ba, bb = _best(a_), _best(b_)
        if ba == bb:                                  # aucune tête de série de part et d'autre : ordre inconnu, on laisse
            return seg
        x_, y_ = (a_, b_) if ba < bb else (b_, a_)
        y_end = end if half else ("bas" if end == "haut" else "haut")
        if end == "haut":
            return _place(x_, "haut", False) + _place(y_, y_end, False)
        return _place(y_, y_end, False) + _place(x_, "bas", False)
    if _sd:
        h0 = len(order) // 2
        a0, b0 = order[:h0], order[h0:]
        if _best(b0) < _best(a0):
            a0, b0 = b0, a0
        order = _place(a0, "haut", True) + _place(b0, "bas", True)
    P, PI, INFO = [], {}, {}
    for src_ in (g, main):                            # nom, tête de série, statut (Q, WC…) : le tableau principal a le dernier mot
        for side in ("loser", "winner"):              # (un repêché garde sinon sa tête de série des qualifications)
            for pid, nm, sd, ent in zip(src_[f"{side}_id"], src_[f"{side}_name"], src_.get(f"{side}_seed", [None] * len(src_)), src_.get(f"{side}_entry", [None] * len(src_))):
                INFO[pid] = (nm, sd, ent)
    def pidx(pid):
        if pid is None:
            return -1
        if pid not in PI:
            nm, sd, ent = INFO.get(pid, ("?", None, None))
            PI[pid] = len(P)
            P.append([("?" if pd.isna(nm) else str(nm)), PISO.get(pid), idx.get(pid), _seed(sd),
                      None if ent is None or pd.isna(ent) or not str(ent).strip() else str(ent).strip().upper()])
        return PI[pid]
    by = {}
    for r in main.itertuples(index=False):
        by[(r.round, frozenset((r.winner_id, r.loser_id)))] = r
    rounds, field = [], list(order)
    for rd in present:
        ms, nxt = [], []
        for i in range(0, len(field), 2):
            a, b = field[i], field[i + 1] if i + 1 < len(field) else None
            if a is None or b is None:
                nxt.append(a if b is None else b)
                if a is not None or b is not None:
                    ms.append([pidx(a), pidx(b), 0 if b is None else 1, ""])
                continue
            r = by.get((rd, frozenset((a, b))))
            if r is None:
                nxt.append(a); ms.append([pidx(a), pidx(b), 0, ""]); continue
            w = r.winner_id
            nxt.append(w)
            ms.append([pidx(a), pidx(b), 0 if w == a else 1, "" if pd.isna(r.score) else str(r.score)])
        rounds.append([rd, ms])
        field = nxt
    rr = [[pidx(r.winner_id), pidx(r.loser_id), 0, "" if pd.isna(r.score) else str(r.score)]
          for r in g[g["round"] == "RR"].itertuples(index=False)]
    fi = _fin_info.get(tid)
    # 27/12 : la source donne maintenant la date de chaque match (avant : celle du tournoi) → début du tournoi = 1er match du
    # tableau principal (poules comprises), pas la 1re ligne lue (décalait ~400 tournois de 1 à 4 jours dans « Tournois passés »)
    d0 = str(min(int(x) for x in pd.to_numeric(g[g["round"].isin(set(PD_R) | {"RR"})].tourney_date, errors="coerce").dropna()))
    tn_, lv_, iso_ = _pd_meta.get(tid, (str(g.tourney_name.iloc[0]), "", None))
    out = {"id": tid, "n": tn_, "lv": lv_, "iso": iso_, "d": f"{d0[:4]}-{d0[4:6]}-{d0[6:8]}", "s": str(g.surface.iloc[0]) if pd.notna(g.surface.iloc[0]) else "",
           "p": P, "r": rounds, "rr": rr}
    s = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    (PD_DIR / f"{tid}.json").write_text(s)
    _pd_n += 1; _pd_bytes += len(s)
print(f"tableaux passés : {_pd_n} tournois ({_pd_bytes / 1e6:.1f} Mo) sur {len(_pd_need)} demandés")
print("historique des tournois :", len(EVH), "tournois du calendrier sur", len(CAL["events"]) + len(CAL["ch"]), "|", sum(len(v) for v in EVH.values()), "finales")

for c in ("ATP", "C"):
    ss = [x for x in season if (x["cat"] == "C") == (c == "C") and "win" in x]
    print(f"saison {c} :", len(ss), "terminés ; favori vainqueur :", sum(x.get("win_rk") == 1 for x in ss), "; top 3 :", sum((x.get("win_rk") or 99) <= 3 for x in ss))

# ---- cotes du marché (point 21c) : affichées À CÔTÉ de nos probas, jamais utilisées par le modèle
import unicodedata
from seeded_model import expected, bo3_to_bo5, pwin
def _nrm(x):
    return "".join(c for c in unicodedata.normalize("NFKD", str(x)).lower() if c.isalnum())
by_norm = {}
for pid, nm in names.items():
    by_norm.setdefault(_nrm(nm), pid)
for pid in names:                                    # en cas d'homonymes, le joueur le plus actif récemment gagne
    if sr.n_recent(pid, today) >= 5:
        by_norm[_nrm(names[pid])] = pid
_BO = 3 if TOUR == "wta" else 5
SLAMS = {"australianopen": ("Hard", _BO), "frenchopen": ("Clay", _BO), "rolandgarros": ("Clay", _BO), "wimbledon": ("Grass", _BO), "usopen": ("Hard", _BO)}
SURF_OF = {"H": "Hard", "IH": "Indoor", "CL": "Clay", "G": "Grass"}
def odds_context(title):
    tn = _nrm(title)
    for k, v in SLAMS.items():
        if k in tn:
            return v
    for e in CAL["events"]:
        key = _nrm(e["name"].replace(" Masters", ""))
        if key and key in tn:
            return SURF_OF[e["surf"]], 3
    return "Hard", 3
_oc = STATE / f"odds_current{SUF}.json"
odds_raw = json.loads(_oc.read_text()) if _oc.exists() else {"events": []}
if any("pin" in e for e in odds_raw.get("events", [])):              # point 13 : jamais de Pinnacle dans state/ (public)
    for e in odds_raw["events"]:
        e.pop("pin", None)
    _oc.write_text(json.dumps(odds_raw, ensure_ascii=False, indent=0))
odds_ev = []
for e in odds_raw.get("events", []):
    surf, bo = odds_context(e["t"])
    ia, ib = by_norm.get(_nrm(e["a"])), by_norm.get(_nrm(e["b"]))
    ps = None
    if ia and ib:
        d = max(today, date.fromisoformat(e["time"][:10]).toordinal())
        ps = float(pwin(sr.level_match(ia, d, surf), sr.level_match(ib, d, surf), sr.unc(ia, d), sr.unc(ib, d)))   # point 8b
        if bo == 5:
            ps = float(bo3_to_bo5(np.array([ps]))[0])
    odds_ev.append({"t": e["t"], "time": e["time"], "a": e["a"], "b": e["b"], "ai": idx.get(ia), "bi": idx.get(ib),
                    "ps": None if ps is None else round(ps, 4), "pm": e["pa"], "n": e["n"], "surf": surf.lower(), "bo": bo})
odds_out = {"updated": odds_raw.get("updated"), "demo": bool(odds_raw.get("demo")), "events": odds_ev}

# ---- bilan maison Seeded contre les bookmakers (point 21b)
# Notre proba est enregistrée au même moment que celle du marché, AVANT le match ; le résultat est retrouvé ensuite
# dans les données. Matchs abandonnés / forfaits exclus (ils ne sont pas dans nos matchs terminés).
from datetime import datetime, timezone
now_utc = datetime.now(timezone.utc).isoformat()[:19]
arch_path = STATE / f"odds_archive{SUF}.json"
arch = json.loads(arch_path.read_text()) if arch_path.exists() else {}
# point 13 : Pinnacle seul vit dans le coffre privé du robot (data/odds_pin*.json), jamais dans state/ (public)
_pin_path = DATA / f"odds_pin{SUF}.json"
PINS = json.loads(_pin_path.read_text()) if _pin_path.exists() else {}
for _k, _a in arch.items():
    if "pin" in _a:
        _v = _a.pop("pin")
        if _v is not None:
            PINS.setdefault(_k, _v)
if PINS:
    _pin_path.write_text(json.dumps(PINS, ensure_ascii=False))
if not odds_out["demo"]:
    for raw_e, e in zip(odds_raw.get("events", []), odds_ev):
        k = raw_e.get("id")
        if k in arch and e["ps"] is not None and raw_e["time"][:19] > now_utc:
            arch[k]["ps"], arch[k]["ps_at"] = e["ps"], odds_raw.get("updated")
pairs = {}
for r in m[(m.day >= today - 60) & ~m.ret].itertuples(index=False):      # point 14e : un abandon reste exclu du bilan
    pairs.setdefault(frozenset((_nrm(r.winner_name), _nrm(r.loser_name))), []).append((int(r.day), _nrm(r.winner_name)))
for k, a in arch.items():
    if "w" in a or a.get("void") or a["time"][:19] > now_utc:
        continue
    d0 = date.fromisoformat(a["time"][:10]).toordinal()
    hit = [w for d, w in pairs.get(frozenset((_nrm(a["a"]), _nrm(a["b"]))), []) if -14 <= d - d0 <= 3]
    if hit:
        a["w"] = "a" if hit[-1] == _nrm(a["a"]) else "b"
    elif date.fromordinal(today) > date.fromisoformat(a["time"][:10]) and today - d0 > 10:
        a["void"] = True                                   # abandon, forfait ou match introuvable : exclu du bilan
if not odds_out["demo"] and arch:
    arch_path.write_text(json.dumps(arch, ensure_ascii=False, indent=0))
done = sorted([a for a in arch.values() if "w" in a and a.get("ps") is not None], key=lambda a: a["time"])
def _ll(ps):
    return float(-np.mean(np.log(np.clip(ps, 1e-6, 1)))) if len(ps) else None
y = np.array([a["w"] == "a" for a in done], dtype=float)
P_s = np.array([a["ps"] for a in done]); P_m = np.array([a["pa"] for a in done])
ps_w = np.where(y == 1, P_s, 1 - P_s); pm_w = np.where(y == 1, P_m, 1 - P_m)
dis = [(a, yy) for a, yy in zip(done, y) if (a["ps"] > .5) != (a["pa"] > .5)]
odds_record = {
    "since": min((a.get("seen", a["time"]) for a in arch.values()), default=None),
    "n": len(done), "pending": sum(1 for a in arch.values() if "w" not in a and not a.get("void") and a.get("ps") is not None),
    "acc_s": float(np.mean(ps_w > .5)) if len(done) else None, "acc_m": float(np.mean(pm_w > .5)) if len(done) else None,
    "ll_s": _ll(ps_w), "ll_m": _ll(pm_w),
    "n_dis": len(dis), "dis_s": sum(1 for a, yy in dis if (a["ps"] > .5) == (yy == 1)),
    "recent": [{"time": a["time"], "t": a["t"], "a": a["a"], "b": a["b"], "ps": a["ps"], "pm": a["pa"], "w": a["w"],
                "ai": idx.get(by_norm.get(_nrm(a["a"]))), "bi": idx.get(by_norm.get(_nrm(a["b"])))} for a in done[::-1][:25]],
}
_aid = {id(a): k for k, a in arch.items()}
pin = [dict(a, pin=PINS[_aid[id(a)]]) for a in done if PINS.get(_aid.get(id(a))) is not None]   # Pinnacle seul : interne, jamais affiché
print(f"bilan maison : {odds_record['n']} matchs terminés, {odds_record['pending']} en attente"
      + (f" | Seeded {100*odds_record['acc_s']:.1f} % / ll {odds_record['ll_s']:.4f} · marché {100*odds_record['acc_m']:.1f} % / ll {odds_record['ll_m']:.4f}" if done else "")
      + (f" | Pinnacle (interne) ll {_ll(np.array([a['pin'] if a['w']=='a' else 1-a['pin'] for a in pin])):.4f} sur {len(pin)}" if pin else ""))
print("cotes du marché :", len(odds_ev), "matchs" + (" (EXEMPLE)" if odds_out["demo"] else ""),
      "| sans proba Seeded :", sum(x["ps"] is None for x in odds_ev))

live = []
f_on = ONGOING[0]
if f_on.exists():
    _on = pd.read_csv(f_on, dtype={"tourney_level": str})
    # la source garde un tournoi fini dans « en cours » : on l'écarte si la finale est jouée
    # ou si la dernière date date de plus de 16 jours (un Grand Chelem dure 15 jours)
    for nm, g in _on.dropna(subset=["tourney_name"]).groupby("tourney_name"):
        _last = pd.to_datetime(g.tourney_date.astype(str), format="%Y%m%d", errors="coerce").max()
        if (g["round"] == "F").any() or (pd.notna(_last) and (date.today() - _last.date()).days > 16):
            continue
        # 8/12 : les rencontres par équipes (Coupe Davis…) n'ont pas de « finale » par rencontre : elles restaient « En cours »
        # 16 jours après la fin (bandeau du haut + avertissement jaune « source en retard » à tort) → jamais dans « En cours »
        if re.search(r"davis cup|billie jean|bjk cup|fed cup|united cup|atp cup|laver cup|hopman", str(nm), re.I):
            continue
        live.append(nm)
    live.sort()
nxt = next((t for t in CONFIG if t.get("next")), None)

# ---- point 36b : favori du Calendrier, annoncé quelques jours avant le tournoi puis FIGÉ jusqu'à la fin
# (il ne change jamais en cours de route ; les chances qui évoluent pendant le tournoi sont sur la page Tableaux).
# Fichier public state/cal_favs*.json, jamais réécrit : sert de preuve, comme les Archives.
# SEEDED_TODAY=AAAA-MM-JJ : date simulée pour un aperçu (rien n'est alors enregistré).
import os
from datetime import datetime, timezone
# 3/12 (décision de Cyrus) : le favori est annoncé DÈS LA SORTIE DU TABLEAU (relevé automatique, point 15) = le joueur du tableau
# qui a la meilleure note Seeded sur la surface au début du tournoi ; seulement si aucun match du tableau n'est encore joué ;
# Challengers compris. Avant : n°1 Seeded sur la surface 7 jours avant → le même joueur annoncé partout la même semaine.
_sim_day = os.environ.get("SEEDED_TODAY")
_real_today = date.fromisoformat(_sim_day) if _sim_day else date.today()
_ff = STATE / f"cal_favs{SUF}.json"
CF = json.loads(_ff.read_text()) if _ff.exists() else {}
_SK = {"H": "hard", "IH": "indoor", "CL": "clay", "G": "grass"}
_new = 0
_DI = json.loads((OUT / "draws_index.json").read_text()) if (OUT / "draws_index.json").exists() else []
def _draw_for(e):
    b = _nrm(e["name"])
    for x in _DI:
        if x.get("circ") != TOUR or abs((date.fromisoformat(x["start"]) - date.fromisoformat(e["d"])).days) > 3:
            continue
        a = _nrm(re.sub(r"\b(challenger|\d{4})\b", " ", x["name"], flags=re.I))
        if a and b and (a == b or a in b or b in a):
            return x
# 8/12 (règle de Cyrus) : UN SEUL favori par tournoi sur tout le site = « Notre favori » de la page Tableaux (draws.py) : désigné dès
# que le tableau est complet (au plus tard au début du tournoi), remplacé (sans mention) s'il déclare forfait avant le début du tournoi (9/12).
for e in CAL["events"] + CAL["ch"]:
    k = f"{e['d'][:4]}-{_nrm(e['name'])}"
    x = _draw_for(e)
    pk = (x or {}).get("pick")
    if not pk:
        continue
    if k not in CF:
        CF[k] = {"name": e["name"], "d": e["d"], "cat": e["cat"], "surf": x["surface"].lower(), "fav": pk[0], "draw": x["slug"],
                 "at": pk[2] if not _sim_day else _real_today.isoformat() + "T08:00+00:00"}
        if len(pk) > 5:
            CF[k]["repl_of"] = pk[5]
        _new += 1
    elif len(pk) > 5 and CF[k]["fav"] != pk[0]:
        CF[k].update(fav=pk[0], repl_of=pk[5], at=pk[2])           # le favori annoncé a déclaré forfait avant de jouer
        _new += 1
if _new and not _sim_day:
    _ff.write_text(json.dumps(CF, ensure_ascii=False, indent=0))
_seas = {(x["d"][:4], _nrm(x["name"])): x for x in season if "win" in x}
cal_favs = []
for e in CAL["events"] + CAL["ch"]:
    k = f"{e['d'][:4]}-{_nrm(e['name'])}"
    if k not in CF:
        continue
    f_ = CF[k]
    w_ = next((x for (y, n), x in _seas.items() if y == e["d"][:4] and (n in _nrm(e["name"]) or _nrm(e["name"]) in n)), None)
    # 5/12 (Cyrus) : favori sorti sur forfait ou abandon (pas battu dans le jeu) → « non compté », ni ✓ ni ✗
    fo_ = None
    _fd = OUT / "draws" / f"{f_.get('draw', '')}_data.json"
    if f_.get("draw") and _fd.exists():
        _dd = json.loads(_fd.read_text())
        for r_ in _dd["played"]:
            if _dd["players"][r_[1]]["name"] == f_["fav"]:
                s_ = str(r_[2] if len(r_) > 2 else "").upper()
                fo_ = "wo" if any(k in s_ for k in ("W/O", "WO", "DEF", "ABN")) else "ret" if any(k in s_ for k in ("RET", "ABD")) else None
        if fo_ is None and f_["fav"] not in {p_["name"] for p_ in _dd["players"]}:
            fo_ = "wo"          # 8/12 : favori retiré du tableau avant son 1er match (remplacé) = forfait, non compté
    _x = next((x for x in _DI if x.get("slug") == f_.get("draw")), None)
    if _x and _x.get("pick") and _x["pick"][0] == f_["fav"]:
        fo_ = _x["pick"][4]                      # même règle que la page Tableaux (forfait / abandon non comptés)
    fko_ = 1 if _x and _x.get("pick") and _x["pick"][0] == f_["fav"] and _x.get("pick_ko") else 0   # 9/12 : ✗ dès qu'il est battu
    e.update({"fav": f_["fav"], "fav_i": idx.get(by_norm.get(_nrm(f_["fav"]))), "fav_at": f_["at"], "repl_of": f_.get("repl_of"),
              "win": w_["win"] if w_ else None, "win_i": w_.get("win_i") if w_ else None, "fav_out": fo_, "fav_ko": fko_})
    cal_favs.append({k2: e[k2] for k2 in ("d", "name", "cat", "surf", "fav", "fav_i", "fav_at", "win", "win_i", "fav_out", "fav_ko", "repl_of")})
# 21/12 (Cyrus : « dans les tournois passés je retrouve pas notre favori ») : les Challengers de fin de saison ne sont pas dans
# le calendrier (CAL) → leur « Notre favori » (figé dans state/draw_picks.json) n'arrivait ni dans les Archives ni dans
# « Tournois passés ». On les ajoute ici, résultat tiré du journal public des matchs (state/match_log*.json) :
# ✓ titre, ✗ battu sur le court, « non compté » si forfait / abandon (règle B), rien tant qu'il est encore en lice.
try:
    _dp = json.loads((STATE / "draw_picks.json").read_text()) if (STATE / "draw_picks.json").exists() else {}
    _ml = json.loads((STATE / f"match_log{SUF}.json").read_text()).get("m", {}) if (STATE / f"match_log{SUF}.json").exists() else {}
    _ml = list(_ml.values()) if isinstance(_ml, dict) else _ml
    _have = {(f["d"], _nrm(f["name"])) for f in cal_favs}
    for _slug, _p in _dp.items():
        _rows = [v for v in _ml if (v.get("x") or {}).get("slug") == _slug]
        if not _rows:
            continue
        _x0 = _rows[0]["x"]
        _nm = re.sub(r"\s*Challenger\s*\d{4}$", "", _x0.get("name") or _x0.get("city") or "").strip()
        if any(d_ == _x0["start"] and (n_ in _nrm(_nm) or _nrm(_nm) in n_) for d_, n_ in _have):
            continue
        _act = _p.get("repl") or _p
        _fav = _act["fav"]
        _who = lambda v: (v["a"][0] if v["w"] == "a" else v["b"][0], v["b"][0] if v["w"] == "a" else v["a"][0])
        _done = [v for v in _rows if v.get("w") in ("a", "b")]
        _fin = next((v for v in _done if v.get("rd") == "F"), None)
        _win = _who(_fin)[0] if _fin else None
        _lost = [v for v in _done if _who(v)[1] == _fav]
        _fo = ("ret" if _lost[0].get("ret") else None) if _lost else None
        _ko = 1 if _lost and not _fo else 0
        _xd = next((x for x in _DI if x.get("slug") == _slug), None)
        if _xd and _xd.get("pick") and _xd["pick"][0] == _fav and _xd["pick"][4]:
            _fo, _ko = _xd["pick"][4], 0                                   # même règle que la page Tableaux
        if _fin and not _lost and _win != _fav and not any(_fav in (v["a"][0], v["b"][0]) for v in _done):
            _fo = "wo"                                                     # jamais entré sur le court (cas Cazaux à Guanzate)
        cal_favs.append({"d": _x0["start"], "name": _nm, "cat": _x0.get("cat", "C"), "surf": str(_x0.get("surface", "")).lower(),
                         "fav": _fav, "fav_i": idx.get(by_norm.get(_nrm(_fav))), "fav_at": _act.get("at"),
                         "win": _win, "win_i": idx.get(by_norm.get(_nrm(_win))) if _win else None,
                         "fav_out": _fo, "fav_ko": _ko, "repl_of": _p["fav"] if "repl" in _p else None})
    cal_favs.sort(key=lambda f: f["d"])
except Exception as e:                                                     # jamais bloquant
    print("  favoris des Challengers (draw_picks) ignorés :", type(e).__name__, e)
print("favoris du calendrier :", len(cal_favs), "(dont", _new, "nouveau(x))", "— date simulée " + _sim_day if _sim_day else "")

# ---- point 18 : Coupe Davis / Billie Jean King Cup
# (1) les 3 étapes 2027 dans le calendrier (dates officielles pas encore publiées : « à confirmer », sur le modèle de 2026)
TEAM_EV = ([("2027-02-05", "Davis Cup — Qualifiers, 1st round", "Coupe Davis — qualifications, 1er tour", ["5–7 Feb", "5-7 févr."],
             ["13 ties already drawn: see the Davis Cup page", "13 rencontres déjà tirées : voir la page Coupe Davis"]),
            ("2027-09-17", "Davis Cup — Qualifiers, 2nd round", "Coupe Davis — qualifications, 2e tour", ["17–19 Sep", "17-19 sept."],
             ["Spain (2026 finalist) starts here, against Japan or Hungary", "L'Espagne (finaliste 2026) entre ici, contre le Japon ou la Hongrie"]),
            ("2027-11-22", "Davis Cup — Final 8 (Bologna)", "Coupe Davis — Final 8 (Bologne)", None,
             ["Italy already qualified as host", "L'Italie est déjà qualifiée, en tant que pays hôte"])] if TOUR != "wta" else
           [("2027-04-09", "Billie Jean King Cup — Qualifiers", "Billie Jean King Cup — qualifications", ["9–10 Apr", "9-10 avr."],
             ["7 ties drawn on 21 Dec: see the Billie Jean King Cup page", "7 rencontres tirées le 21 déc. : voir la page Billie Jean King Cup"]),
            # 21/12 : les Finales 2027 passent aux États-Unis (ville et dates à annoncer) ; la date reste une estimation
            ("2027-09-20", "Billie Jean King Cup — Finals (USA)", "Billie Jean King Cup — Finals (États-Unis)", None,
             ["USA already qualified as host · city and dates to be announced", "Les États-Unis sont déjà qualifiés, en tant que pays hôte · ville et dates à annoncer"]),
            ("2027-11-15", "Billie Jean King Cup — Play-offs", "Billie Jean King Cup — play-offs", None, None)])
for d_, n_, f_, dl_, sub_ in TEAM_EV:
    CAL["events"].append({"d": d_, "name": n_, "fr": f_, "cat": "T", "surf": "", "sure": False, "team": 1, "dl": dl_, "sub": sub_})
# point 16 : Coupe Davis 2027, 1er tour des qualifications (tirage officiel daviscup.com, pays qui reçoit en premier).
# Fenêtre 5-7 févr. ; chaque pays hôte choisit 2 jours (5-6 ou 6-7) et la surface : à confirmer. Pas d'équivalent BJK publié.
TNEXT = ({"d1": "2027-02-05", "d2": "2027-02-07",
          "ties": [["jp", "hu"], ["hr", "de"], ["dk", "kr"], ["cz", "no"], ["br", "nl"], ["mc", "be"], ["ar", "sk"],
                   ["gb", "pe"], ["fr", "cl"], ["rs", "at"], ["au", "ec"], ["us", "tw"], ["in", "ca"]],
          "bye": "es", "wc": "it",
          # 2e tour (17-19 sept.) fixé par le tableau du tirage : un pays (exempté) ou l'indice d'une rencontre du 1er tour
          "r2d": ["17–19 Sep 2027", "17-19 sept. 2027"],
          "r2": [["es", 0], [1, 2], [3, 4], [5, 6], [7, 8], [9, 10], [11, 12]],
          # 23/12 : lieux connus (annonces officielles des fédérations) — indice de la rencontre → [EN, FR]
          "v": {"0": ["Tokyo, Ariake Coliseum · indoor hard · 5–6 Feb", "Tokyo, Ariake Coliseum · dur en salle · 5-6 févr."],
                # 1/1 : 3 lieux de plus (fédérations croate et danoise, presse belge pour Monaco) ; manque USA–Taipei
                "1": ["Varaždin, Arena Varaždin · 5–6 or 6–7 Feb", "Varaždin, Arena Varaždin · 5-6 ou 6-7 févr."],
                "2": ["Hillerød, Royal Stage · 5–6 Feb", "Hillerød, Royal Stage · 5-6 févr."],
                "5": ["Roquebrune-Cap-Martin (France), Monte-Carlo Country Club · outdoor clay · 5–6 Feb", "Roquebrune-Cap-Martin (France), Monte-Carlo Country Club · terre battue en extérieur · 5-6 févr."],
                "3": ["Jihlava, Horácká aréna · indoor hard · 6–7 Feb", "Jihlava, Horácká aréna · dur en salle · 6-7 févr."],
                "4": ["Florianópolis, Costão do Santinho · outdoor clay · 5–6 Feb", "Florianópolis, Costão do Santinho · terre battue en extérieur · 5-6 févr."],
                "6": ["Neuquén, Ruca Che · indoor clay · 5–6 Feb", "Neuquén, Ruca Che · terre battue en salle · 5-6 févr."],
                "7": ["London, Copper Box Arena · 5–6 Feb", "Londres, Copper Box Arena · 5-6 févr."],
                "8": ["Caen, Palais des Sports · indoor hard · 6–7 Feb", "Caen, Palais des Sports · dur en salle · 6-7 févr."],
                "9": ["Vršac, Milenijum hall · 5–6 Feb", "Vršac, salle Milenijum · 5-6 févr."],
                "10": ["Adelaide, Memorial Drive · 5–6 Feb", "Adélaïde, Memorial Drive · 5-6 févr."],
                "12": ["Bengaluru, SM Krishna Stadium · hard · 6–7 Feb", "Bangalore, SM Krishna Stadium · dur · 6-7 févr."]},
          # 27/12 : surface annoncée → utilisée pour les chances (sinon : dur)
          "s": {"0": "indoor", "3": "indoor", "4": "clay", "5": "clay", "6": "clay", "8": "indoor", "12": "hard"}} if TOUR != "wta" else
         # 23/12 : Billie Jean King Cup 2027, qualifications (tirage du 21/12, World Tennis) ; vainqueurs → Final 8 aux États-Unis
         {"d1": "2027-04-09", "d2": "2027-04-10",
          "ties": [["be", "it"], ["cz", "th"], ["ua", "cn"], ["gb", "br"], ["es", "si"], ["kz", "au"], ["jp", "pl"]],
          "wc": "us",
          "t": ["Billie Jean King Cup 2027 — Qualifiers", "Billie Jean King Cup 2027 — qualifications"],
          "m": ["9–10 April 2027 · the 7 winners join the USA (hosts) in the Final 8 · venues and surfaces to be announced · home nation first (Ukraine–China: host drawn by lot)",
                "9-10 avril 2027 · les 7 vainqueurs rejoignent les États-Unis (pays hôte) au Final 8 · lieux et surfaces à annoncer · le pays qui reçoit est cité en premier (Ukraine–Chine : pays hôte tiré au sort)"]})
CAL["events"].sort(key=lambda e: e["d"])
# (2) rencontres des 12 derniers mois (simples seulement : la source n'a pas les doubles), pays déduits des joueurs
_tm = allm_all[(allm_all.tourney_level.astype(str) == "D")].copy()
_tm["day"] = pd.to_datetime(_tm.tourney_date.astype(str), format="%Y%m%d", errors="coerce")
_tm = _tm[_tm.day >= pd.Timestamp(date.fromordinal(today)) - pd.Timedelta(days=380)].sort_values("tourney_date")
ties, _tg = [], {}
for r in _tm.itertuples(index=False):                      # une rencontre = un tournoi « D » + une paire de pays
    wi, li = PISO.get(r.winner_id), PISO.get(r.loser_id)
    if "W/O" in str(r.score) or not wi or not li or wi == li:
        continue
    t_ = _tg.setdefault((r.tourney_name, tuple(sorted((wi, li)))), {"n": str(r.tourney_name), "d": str(r.tourney_date), "s": "" if pd.isna(r.surface) else str(r.surface), "cw": {}, "r": []})
    t_["d"] = min(t_["d"], str(r.tourney_date))
    t_["cw"][wi] = t_["cw"].get(wi, 0) + 1; t_["cw"].setdefault(li, 0)
    t_["r"].append([str(r.winner_name), idx.get(r.winner_id), wi, str(r.loser_name), idx.get(r.loser_id), li, str(r.score)])
for (tn, pair), t_ in _tg.items():
    if not any(x[1] is not None or x[4] is not None for x in t_["r"]):       # au moins un joueur du classement Seeded
        continue
    c = sorted(pair, key=lambda k: -t_["cw"][k])
    ties.append({"n": t_["n"], "d": f"{t_['d'][:4]}-{t_['d'][4:6]}-{t_['d'][6:8]}", "c": c, "w": [t_["cw"][k] for k in c], "s": t_["s"], "r": t_["r"]})
ties.sort(key=lambda t: t["d"], reverse=True)
print("Coupe Davis / BJK Cup :", len(ties), "rencontres sur 12 mois,", sum(len(t["r"]) for t in ties), "simples")

# ---- point 16 : archives publiques des prédictions
# Vraies archives (state/archive*.json, écrites par tournoi.py avant chaque match / tour) + matchs du bilan contre
# le marché (notre proba enregistrée avant le match ; la proba du marché n'est pas reprise ici).
# Tant qu'aucun tournoi n'est archivé, on montre en plus un EXEMPLE : l'Open d'Australie 2026 rejoué (tools/demo_archive.py).
def _pi(name):
    return idx.get(by_norm.get(_nrm(name)))
def _arch_block(A, demo):
    ts, ms = [], []
    for k, t in A.get("tournaments", {}).items():
        snaps = t.get("snaps", [])
        w = t.get("winner")
        before = next((s for s in snaps if s["stage"] == "before"), snaps[0] if snaps else None)
        wr = next((i + 1 for i, (n, _) in enumerate(before["top"]) if n == w), None) if (before and w) else None
        ts.append({"k": k, "name": t["name"], "name_fr": t.get("name_fr", t["name"]), "surf": t["surface"].lower(), "year": t.get("year"),
                   "winner": w, "wi": _pi(w) if w else None, "w_rank": wr, "demo": demo,
                   "snaps": [{"stage": s["stage"], "at": s.get("at"), "fav": s["top"][0], "fi": _pi(s["top"][0][0]),
                              "wp": next((p for n, p in s["top"] if n == w), None) if w else None} for s in snaps]})
    for k, m in A.get("matches", {}).items():
        if m.get("void"):
            continue
        ms.append({"t": m["t"], "tk": m["tk"], "rd": m["rd"], "a": m["a"], "b": m["b"], "ai": _pi(m["a"]), "bi": _pi(m["b"]),
                   "pa": m["pa"], "at": m.get("at"), "w": m.get("w"), "demo": demo})
    return ts, ms
_real = json.loads((STATE / f"archive{SUF}.json").read_text()) if (STATE / f"archive{SUF}.json").exists() else {}
a_tours, a_matches = _arch_block(_real, False)
for k, a in arch.items():                                  # matchs du bilan 20b (proba Seeded figée avant le match)
    if a.get("ps") is None or a.get("void"):
        continue
    a_matches.append({"t": a["t"], "tk": None, "rd": None, "a": a["a"], "b": a["b"], "ai": _pi(a["a"]), "bi": _pi(a["b"]),
                      "pa": a["ps"], "at": a.get("ps_at") or a.get("seen"), "time": a["time"], "w": a.get("w"), "demo": False})
_demo_f = TOURNAMENTS / f"archive_demo{SUF}.json"
use_demo = not a_tours and _demo_f.exists()
if use_demo:
    d_t, d_m = _arch_block(json.loads(_demo_f.read_text()), True)
    a_tours += d_t; a_matches += d_m
def _rec(ms):
    done = [m for m in ms if m["w"]]
    y = np.array([m["w"] == "a" for m in done], dtype=float); P = np.array([m["pa"] for m in done])
    pw = np.where(y == 1, P, 1 - P)
    return {"n": len(done), "pending": sum(1 for m in ms if not m["w"]), "acc": float(np.mean(pw > .5)) if len(done) else None,
            "ll": _ll(pw), "since": min((m["at"] for m in ms if m["at"]), default=None)}
_rk = {r: i for i, r in enumerate(["R128", "R64", "R32", "R16", "QF", "SF", "F"])}
a_matches = (sorted([m for m in a_matches if not m["demo"]], key=lambda m: m.get("time") or m["at"] or "", reverse=True)
             + sorted([m for m in a_matches if m["demo"]], key=lambda m: _rk.get(m["rd"], 9), reverse=True))
archive_out = {"tours": a_tours, "matches": a_matches, "demo": use_demo, "cal_favs": cal_favs,
               "rec": _rec([m for m in a_matches if not m["demo"]]), "rec_demo": _rec([m for m in a_matches if m["demo"]]) if use_demo else None}
print("archives :", len(a_tours), "tournoi(s),", len(a_matches), "matchs", "(dont EXEMPLE AO 2026)" if use_demo else "")

# point 12 : heure du dernier nouveau résultat reçu de la source (fichiers « en cours » du circuit), cf. fetch_live.py
try:
    _fr = json.loads((STATE / "freshness.json").read_text())
    fresh = _fr.get(ONGOING[0].name)          # même fichier que le bandeau « En cours » (circuit principal)
except Exception:
    fresh = None
# point 13 : données des joueurs sortis du top 300 (seulement pour leurs pages Google, pas dans la page du site)
from types import SimpleNamespace as _NS
former_out = []
for _pid in FORMER:
    try:
        _nm, _nt = sr.names[_pid], round(sr.note(_pid, today), 1)
        _ioc = flags.fix_ioc(_nm, str(last.at[_pid, "ioc"]) if _pid in last.index else "")
        _row = {"id": _pid, "name": _nm, "ioc": _ioc, "iso": flags.iso_player(_ioc), "note": _nt, "rank": None,
                **{s_: round(sr.note(_pid, today, S_), 1) for s_, S_ in (("hard", "Hard"), ("clay", "Clay"), ("grass", "Grass"), ("indoor", "Indoor"))},
                "atp": int(last_rk.at[_pid, "rank"]) if _pid in last_rk.index else None,
                "atp_d": date.fromordinal(int(last_rk.at[_pid, "day"])).isoformat() if _pid in last_rk.index else None,
                "atp_old": bool(_pid in last_rk.index and DATA_DAY - int(last_rk.at[_pid, "day"]) > RANK_STALE),
                "inactive": bool(today - sr.last_day(_pid) > 90), "n14": sr.n_rhythm(_pid, today), **avg_min(pmatches.get(_pid, []))}
        former_out.append({"r": _row, "p": _pentry(_NS(id=_pid, name=_nm, note=_nt)), "out": KEEP[_pid]["out"],
                           "few": sr.n_recent(_pid, today) < RELIABLE_MIN})
    except Exception as e:                                 # jamais bloquant
        print("  fiche hors top 300 ignorée :", _pid, type(e).__name__)
out = {"date": date.fromordinal(today).strftime("%d %b %Y"), "live": live, "fresh": fresh, "rank_off": RANK_OFF,
       "built": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(timespec="minutes"),
       "next": {"en": nxt["next"]["en"], "fr": nxt["next"]["fr"]} if nxt else None,
       "ranking": [{**r_, "ioc": flags.fix_ioc(r_["name"], r_.get("ioc")), "sk": _skrow(r_["id"]), "iso": flags.iso_player(flags.fix_ioc(r_["name"], r_.get("ioc")))} for r_ in json.loads(top.to_json(orient="records"))],
       "tflags": flags.TOURNEYS, "wx": int(TOUR == "wta" and sm.WTA_EXTRA > 0), "pal_isos": sorted(i for i in pal_isos | {i for v in EVH.values() for x in v for i in (x[3], x[6], x[10])} if i),
       "evh": EVH, "evk": {k: 1 for k in EVH}, "pslope": __import__("seeded_model").PROB_SLOPE.get(TOUR, 1.0), "ueff": round(float(1 / np.sqrt(1 + 2 * df["u"].head(100).median())), 4), "retback": __import__("seeded_model").RET_BACK.get(TOUR, 0.0), "ties": ties, "tnext": TNEXT,   # point 10 : drapeaux des tournois du palmarès              # point 1 : nom de tournoi → pays (drapeaux)
       "circuit": TOUR, "players": players, "former": former_out, "season": season, "season_year": YEAR, "cal": CAL, "odds": odds_out, "odds_record": odds_record, "archive": archive_out,
       "ao": json.loads(ao.to_json(orient="records")),
       "bilan": json.loads(bilan.to_json(orient="records")),
       "calib": json.loads(calib.to_json(orient="records")),
       "h2h": h2h, "form": form}
(OUT / f"site_data{SUF}.json").write_text(json.dumps(out))
print("ok", len(top), "joueurs")
print(top.sort_values("d30", ascending=False).head(5)[["name", "note", "d30"]].to_string(index=False))
