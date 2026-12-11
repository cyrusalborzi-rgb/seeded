"""Joueurs en double dans TennisMyLife : la source donne parfois un NOUVEL identifiant à un joueur déjà connu
(ex. Kaitlin Quevedo : 259733 jusqu'en septembre 2026, 269267 depuis octobre) → deux lignes au classement.

detect() : même nom, même circuit, même date de naissance (déduite de la date du tournoi et de l'âge, à 45 jours près)
→ le plus récent est rattaché au plus ancien. Deux joueurs différents qui portent le même nom ont des dates de
naissance différentes : jamais fusionnés. Sans âge connu (≥ 3 matchs avec âge pour chaque identifiant) : rien.
apply() : réécrit winner_id / loser_id dans les CSV de data/ (dossier privé, jamais publié).
Carte gardée dans data/id_alias.json (privé) pour le robot live, qui ne télécharge que les fichiers « en cours »."""
import json, sys
from pathlib import Path
import pandas as pd

COLS = ["tourney_date", "winner_id", "winner_name", "winner_age", "loser_id", "loser_name", "loser_age"]
TOL_DAYS = 45


def _group(name):
    return "wta" if "wta" in name else "atp"          # ATP + Challengers partagent les mêmes identifiants


def _files(data):
    return sorted(p for p in Path(data).glob("*.csv") if p.stem[:4].isdigit() or "ongoing" in p.stem)


def detect(data):
    seen = {}                                           # (groupe, nom) -> {id: [naissances estimées], first}
    for f in _files(data):
        try:
            d = pd.read_csv(f, usecols=lambda c: c in COLS, dtype={"winner_id": str, "loser_id": str, "tourney_date": str})
        except Exception:
            continue
        if "winner_id" not in d:
            continue
        g = _group(f.name)
        day = pd.to_datetime(d["tourney_date"].str[:8], format="%Y%m%d", errors="coerce")
        for side in ("winner", "loser"):
            if f"{side}_age" not in d:
                continue
            birth = day - pd.to_timedelta(pd.to_numeric(d[f"{side}_age"], errors="coerce") * 365.25, unit="D")
            for pid, nm, b, t in zip(d[f"{side}_id"], d[f"{side}_name"], birth, day):
                if not isinstance(nm, str) or not isinstance(pid, str):
                    continue
                e = seen.setdefault((g, nm), {}).setdefault(pid, {"b": [], "first": t})
                if pd.notna(t) and (pd.isna(e["first"]) or t < e["first"]):
                    e["first"] = t
                if pd.notna(b):
                    e["b"].append(b.value // 86_400_000_000_000)
    alias, pairs = {"atp": {}, "wta": {}}, []
    for (g, nm), ids in seen.items():
        if len(ids) < 2:
            continue
        ok = {i: sorted(v["b"])[len(v["b"]) // 2] for i, v in ids.items() if len(v["b"]) >= 3}
        if len(ok) < 2:
            continue
        keep = min(ok, key=lambda i: ids[i]["first"])
        for i, b in ok.items():
            if i != keep and abs(b - ok[keep]) <= TOL_DAYS:
                alias[g][i] = keep
                pairs.append(f"{nm} ({g.upper()}) {i} → {keep}")
    return alias, pairs


def apply(data, alias=None, names=None):
    data = Path(data)
    if alias is None:
        p = data / "id_alias.json"
        alias = json.loads(p.read_text()) if p.exists() else {}
    n = 0
    for f in _files(data):
        if names is not None and f.name not in names:
            continue
        a = alias.get(_group(f.name)) or {}
        if not a:
            continue
        d = pd.read_csv(f, dtype=str, keep_default_na=False)
        if "winner_id" not in d:
            continue
        hit = d["winner_id"].isin(a.keys()) | d["loser_id"].isin(a.keys())
        if hit.any():
            d["winner_id"] = d["winner_id"].replace(a)
            d["loser_id"] = d["loser_id"].replace(a)
            d.to_csv(f, index=False)
            n += int(hit.sum())
    return n


def main(data="data"):
    alias, pairs = detect(data)
    (Path(data) / "id_alias.json").write_text(json.dumps(alias))
    n = apply(data, alias)
    print(f"joueurs en double dans la source : {len(pairs)} rattaché(s) ({n} lignes corrigées)" + (" · " + " ; ".join(pairs[:12]) if pairs else ""))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data")
