"""Point 9 : répétition générale du passage à 2027, côté robot (jamais sur le site en ligne, rien n'est commité).

Usage (dans le workflow repetition.yml, après un passage complet sous faketime) :
  python tools/rehearsal_2027.py fake YYYY-MM-DD   → crée data/2027.csv et data/2027_wta.csv FACTICES (premiers tournois
                                                     de 2026 recopiés un an plus tard, jusqu'à la date simulée) ; rien si
                                                     la date est avant le 4/1 (la source n'a pas encore de fichier 2027)
  python tools/rehearsal_2027.py check YYYY-MM-DD  → ouvre les pages du site construit (horloge du navigateur à la date
                                                     simulée), relève erreurs JS, textes suspects, pages vides ; captures
                                                     dans shots/ ; rapport dans shots/rapport.txt (totaux seulement)
"""
import asyncio, datetime as dt, re, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA, SHOTS = ROOT / "data", ROOT / "shots"
SHIFT = 364                                     # un an plus tard, même jour de la semaine


def _cf_noise(m):
    """20/12 : le compteur Cloudflare (v0.67) refuse les pages servies depuis localhost (CORS) et
    son envoi échoue alors : c'est normal en répétition, pas une erreur du site → ignoré."""
    t = m.text or ""
    loc = (m.location or {}).get("url", "") if hasattr(m, "location") else ""
    return "cloudflareinsights" in t or "cloudflareinsights" in loc or (t.startswith("Failed to load resource: net::ERR_FAILED") and not loc.startswith("http://localhost"))


def fake(day):
    d = dt.date.fromisoformat(day)
    if d < dt.date(2027, 1, 4):
        print(f"{day} : pas de fichier 2027 (normal, la source ne le crée qu'avec les premiers résultats)")
        return
    for src, dst in (("2026.csv", "2027.csv"), ("2026_wta.csv", "2027_wta.csv")):
        f = DATA / src
        if not f.exists():
            continue
        x = pd.read_csv(f, dtype=str, keep_default_na=False)
        td = pd.to_datetime(x["tourney_date"].str[:8], format="%Y%m%d", errors="coerce")
        new = td + pd.Timedelta(days=SHIFT)
        keep = (td < pd.Timestamp("2026-01-20")) & (new <= pd.Timestamp(d) - pd.Timedelta(days=1))
        y = x[keep].copy()
        y["tourney_date"] = new[keep].dt.strftime("%Y%m%d")
        y["tourney_id"] = y["tourney_id"].str.replace(r"^2026", "2027", regex=True)
        y.to_csv(DATA / dst, index=False)
        print(f"{day} : {dst} factice = {len(y)} matchs ({y['tourney_name'].nunique()} tournois de janvier 2026 recopiés)")


PAGES = [("accueil", "/fr/", ""), ("calendrier", "/fr/", "#calendar"), ("classement", "/fr/", "#rating"),
         ("matchs", "/fr/", "#matches"), ("tableaux", "/fr/", "#tournament"), ("dur", "/fr/", "#surface/hard"),
         ("bilan", "/fr/", "#record"), ("archives", "/fr/", "#archives"), ("concours", "/fr/", "#contest"),
         ("coupe-davis", "/fr/", "#nations"), ("methodologie", "/fr/", "#method"), ("joueur", "/fr/", "#player/carlos-alcaraz"),
         ("comparateur", "/fr/", "#predictor"),
         ("accueil-en", "/", ""), ("calendar-en", "/", "#calendar"),
         ("wta-accueil", "/fr/wta.html", ""), ("wta-calendrier", "/fr/wta.html", "#calendar"), ("wta-classement", "/fr/wta.html", "#rating"),
         ("wta-matchs", "/fr/wta.html", "#matches"), ("wta-tableaux", "/fr/wta.html", "#tournament"), ("wta-bilan", "/fr/wta.html", "#record")]
SHOT = {"accueil", "calendrier", "matchs", "tableaux", "dur", "bilan", "wta-accueil", "wta-calendrier"}
BAD = re.compile(r"\b(undefined|NaN|Invalid Date|null)\b")


async def check(day):
    from playwright.async_api import async_playwright
    SHOTS.mkdir(exist_ok=True)
    when = dt.datetime.fromisoformat(day + "T09:00:00+01:00")
    rep, bad_pages = [], 0
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for name, path, hash_ in PAGES:
            for w in ((1280, 390) if name in ("accueil", "calendrier", "matchs") else (1280,)):
                pg = await b.new_page(viewport={"width": w, "height": 1000})
                await pg.clock.install(time=when)
                errs = []
                pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)[:160]))
                pg.on("console", lambda m, errs=errs: errs.append("console: " + m.text[:160]) if m.type == "error" and not _cf_noise(m) else None)
                try:
                    await pg.goto(f"http://localhost:8765{path}{hash_}", wait_until="load", timeout=60000)
                    await pg.clock.run_for(4000)
                    await pg.wait_for_timeout(1500)
                    txt = await pg.evaluate("() => { const v=[...document.querySelectorAll('section,div.page,main')].find(e=>e.offsetParent!==null && e.innerText.length>50); return (v||document.body).innerText }")
                except Exception as e:
                    errs.append("chargement : " + str(e)[:160]); txt = ""
                sus = sorted(set(BAD.findall(txt)))
                short = len(txt.strip()) < 200
                ok = not errs and not sus and not short
                bad_pages += not ok
                rep.append(f"{'OK ' if ok else '!! '} {name:<15} {w:>4}px  texte {len(txt):>6} car."
                           + (f"  ERREURS {errs[:3]}" if errs else "") + (f"  SUSPECT {sus}" if sus else "") + ("  PAGE PRESQUE VIDE" if short else ""))
                if name in SHOT or not ok:
                    await pg.screenshot(path=str(SHOTS / f"{day}_{name}_{w}.png"))
                await pg.close()
        await b.close()
    head = f"=== {day} : {len(rep) - bad_pages} pages OK sur {len(rep)}"
    print(head); print("\n".join(rep))
    with open(SHOTS / "rapport.txt", "a") as f:
        f.write(head + "\n" + "\n".join(rep) + "\n\n")


if __name__ == "__main__":
    if sys.argv[1] == "fake":
        fake(sys.argv[2])
    else:
        asyncio.run(check(sys.argv[2]))
