"""Chiffres dérivés par joueur pour les maquettes réseaux (moyennes et bilans, 12 derniers mois). Aucune ligne brute."""
import json, re, sys, pathlib, datetime as dt
import pandas as pd, numpy as np
sys.path.insert(0, "src")
from paths import DATA
T = dt.date.today(); lim = int((T - dt.timedelta(days=365)).strftime("%Y%m%d"))
S = ["ace", "df", "svpt", "1stIn", "1stWon", "2ndWon", "bpSaved", "bpFaced"]
def sets(s): return [(int(a), int(b)) for a, b in re.findall(r"(\d+)-(\d+)", re.sub(r"\(\d+\)", "", str(s)))]
out = {}
for tour, pat in (("atp", [f"{y}{x}.csv" for y in (T.year - 1, T.year) for x in ("", "_challenger")] + ["ongoing_tourneys.csv", "challenger_ongoing_tourneys.csv"]),
                  ("wta", [f"{y}_wta.csv" for y in (T.year - 1, T.year)] + [f"wta_{y}.csv" for y in (T.year - 1, T.year)] + ["wta_ongoing_tourneys.csv"])):
    fs = [DATA / p for p in pat if (DATA / p).exists()]
    print(tour, [f.name for f in fs])
    if not fs: continue
    d = pd.concat([pd.read_csv(f, low_memory=False, dtype={"winner_id": str, "loser_id": str}) for f in fs], ignore_index=True)
    d = d[pd.to_numeric(d.tourney_date, errors="coerce") >= lim].drop_duplicates(["tourney_date", "tourney_name", "round", "winner_id", "loser_id"])
    for c in S:
        for k in "wl": d[f"{k}_{c}"] = pd.to_numeric(d[f"{k}_{c}"], errors="coerce")
    rows = {}
    for r in d.to_dict("records"):
        st = sets(r["score"]); sc = str(r["score"]).upper()
        if "W/O" in sc or "WO" in sc or not st: continue
        ok = all(r[f"{k}_{c}"] == r[f"{k}_{c}"] for k in "wl" for c in S) and r["w_svpt"] > 10 and r["l_svpt"] > 10
        full = "RET" not in sc and "DEF" not in sc
        for k, o, win in (("w", "l", 1), ("l", "w", 0)):
            nm = r["winner_name" if win else "loser_name"]; my = st if win else [(b, a) for a, b in st]
            rk = pd.to_numeric(r.get("loser_rank" if win else "winner_rank"), errors="coerce")
            rows.setdefault(nm, []).append(dict(date=int(r["tourney_date"]), win=win, full=full, ok=ok, sets=my, surf=str(r["surface"]), rk=None if rk != rk else int(rk),
                **({f"m{c}": r[f"{k}_{c}"] for c in S} | {f"o{c}": r[f"{o}_{c}"] for c in S} if ok else {})))
    res = {}
    for nm, M in rows.items():
        M.sort(key=lambda m: m["date"]); F = [m for m in M if m["full"]]; K = [m for m in M if m["ok"]]
        if len(F) < 15 or len(K) < 12: continue
        s = lambda c, L=K: float(sum(m[c] for m in L))
        q = lambda a, b: round(100 * a / b, 1) if b else None
        dec = [m for m in F if len(m["sets"]) in (3, 5) and sum(a > b for a, b in m["sets"][:-1]) * 2 == len(m["sets"]) - 1]
        tb = [(a > b) for m in F for a, b in m["sets"] if (a, b) in ((7, 6), (6, 7))]
        f1 = [m for m in F if m["sets"][0][0] > m["sets"][0][1]]; l1 = [m for m in F if m["sets"][0][0] < m["sets"][0][1]]
        y = [m for m in F if m["date"] >= 20260101]; yk = [m for m in y if m["ok"]]
        cnt = lambda L, f: [sum(1 for m in L if f(m)), len(L)]
        res[nm] = dict(n=len(F), w=sum(m["win"] for m in F), nk=len(K), ace=round(s("mace") / len(K), 1), ace_r=q(s("mace"), s("msvpt")), df_r=q(s("mdf"), s("msvpt")), in1=q(s("m1stIn"), s("msvpt")),
            w1=q(s("m1stWon"), s("m1stIn")), w2=q(s("m2ndWon"), s("msvpt") - s("m1stIn")), r1=q(s("o1stIn") - s("o1stWon"), s("o1stIn")),
            r2=q(s("osvpt") - s("o1stIn") - s("o2ndWon"), s("osvpt") - s("o1stIn")), bps=q(s("mbpSaved"), s("mbpFaced")), bpc=q(s("obpFaced") - s("obpSaved"), s("obpFaced")),
            dec=[sum(m["win"] for m in dec), len(dec)], tb=[sum(tb), len(tb)], f1=cnt(f1, lambda m: m["win"]), l1=cnt(l1, lambda m: m["win"]),
            Y=dict(set1=cnt(y, lambda m: any(a > b for a, b in m["sets"])), first=cnt([m for m in y if m["sets"][0][0] > m["sets"][0][1]], lambda m: m["win"]),
                   brk=cnt(yk, lambda m: m["obpFaced"] - m["obpSaved"] >= 1), brk2=cnt(yk, lambda m: m["obpFaced"] - m["obpSaved"] >= 2), out100=cnt([m for m in y if m["rk"] and m["rk"] > 100], lambda m: m["win"]),
                   out50=cnt([m for m in y if m["rk"] and m["rk"] > 50], lambda m: m["win"]), out20=cnt([m for m in y if m["rk"] and m["rk"] > 20], lambda m: m["win"]), ace1=cnt(yk, lambda m: m["mace"] >= 1), ace3=cnt(yk, lambda m: m["mace"] >= 3), ace5=cnt(yk, lambda m: m["mace"] >= 5),
                   g8=cnt(y, lambda m: sum(a for a, b in m["sets"]) >= 8), W=cnt(y, lambda m: m["win"])))
    out[tour] = res; print(tour, len(res), "joueurs")
pathlib.Path("social.json").write_text(json.dumps(out, ensure_ascii=False))
