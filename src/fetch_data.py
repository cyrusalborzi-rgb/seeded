"""Télécharge la base TennisMyLife ("Download All") dans data/ (jamais publiée)."""
import io, shutil, sys, urllib.request, zipfile
from paths import DATA

URL = "https://stats.tennismylife.org/api/download-all"

def main():
    print("Téléchargement de", URL)
    req = urllib.request.Request(URL, headers={"User-Agent": "Seeded nightly update (licensed, seeded-tennis.com)"})
    with urllib.request.urlopen(req, timeout=300) as r:
        blob = r.read()
    print(f"  {len(blob) / 1e6:.1f} Mo reçus")
    # fichiers Matchstat (classement, dates des matchs, quota) : gardés d'un passage à l'autre (sinon tout serait relevé à nouveau)
    keep = {p.name: p.read_bytes() for pat in ("rankings_*.json", "match_dates_*.json", "ms_profiles_*.json", "draws_*.json", "ms_wta_extra.json", "odds_pin*.json", "matchstat_quota.json")
            for p in (DATA.glob(pat) if DATA.exists() else [])}
    if DATA.exists():
        shutil.rmtree(DATA)
    DATA.mkdir()
    for name, b in keep.items():
        (DATA / name).write_bytes(b)
    zipfile.ZipFile(io.BytesIO(blob)).extractall(DATA)
    # si l'archive contient un seul dossier racine (ex. tml-data/), on le remonte d'un niveau
    entries = [p for p in DATA.iterdir() if not p.name.startswith(".")]
    if len(entries) == 1 and entries[0].is_dir():
        inner = entries[0]
        for p in inner.iterdir():
            shutil.move(str(p), DATA / p.name)
        inner.rmdir()
    n = len(list(DATA.rglob("*.csv")))
    print(f"  {n} fichiers CSV prêts dans data/")
    if n < 50:
        sys.exit("Archive incomplète : arrêt (le site en ligne reste inchangé).")
    try:                                    # joueurs en double dans la source (nouvel identifiant pour un joueur connu)
        import id_alias
        id_alias.main(DATA)
    except Exception as e:
        print("⚠ joueurs en double : vérification impossible (", e, ")")

if __name__ == "__main__":
    main()
