"""Aperçu (point 6 / v0.58) : captures d'écran du site construit côté robot. N'enregistre QUE des images dans shots/."""
import asyncio, json, os, sys
from playwright.async_api import async_playwright
BASE = "http://localhost:8765/fr/wta.html"
os.makedirs("shots", exist_ok=True)
d = json.load(open("outputs/site_data_wta.json"))
R = d["ranking"]
print("classement WTA :", len(R), "joueuses · top 10 :", ", ".join(r["name"] for r in R[:10]))
new = [i for i, r in enumerate(R) if str(r.get("id", "")).startswith("MS")]
pick = new[0] if new else min(250, len(R) - 1)
print("joueuses venues seulement des WTA 125/ITF dans le top 300 :", len(new), "· page montrée : rang", pick + 1)
young = max(range(min(80, len(R))), key=lambda i: R[i].get("yb", 0))
older = next(i for i in range(len(R)) if i != young and abs(R[i]["hard"] - R[young]["hard"]) < 1.5 and R[i].get("yb", 0) < 5)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        async def shot(name, hash_, w, h=900, full=False, js=None, sel=None):
            pg = await b.new_page(viewport={"width": w, "height": h})
            pg.on("pageerror", lambda e: print("ERREUR JS", name, str(e)[:200]))
            await pg.goto(BASE + hash_); await pg.wait_for_timeout(2500)
            if js:
                await pg.evaluate(js); await pg.wait_for_timeout(800)
            if sel:
                el = pg.locator(sel).first
                await el.scroll_into_view_if_needed(); await el.screenshot(path=f"shots/{name}.png")
            else:
                await pg.screenshot(path=f"shots/{name}.png", full_page=full)
            await pg.close()
        await shot("1_accueil_ordi", "", 1280, 1400)
        await shot("2_classement_haut_ordi", "#rating", 1280, 1100)
        await shot("3_classement_bas_ordi", "#rating", 1280, 1000, js="window.scrollTo(0, document.body.scrollHeight - 1600)")
        await shot("4_classement_mobile", "#rating", 390, 1500)
        go = f"location.hash = '#player/' + R[{pick}].slug"
        await shot("5_joueuse_nouvelle_ordi", "#rating", 1280, 1700, js=go)
        await shot("6_joueuse_nouvelle_mobile", "#rating", 390, 2200, js=go)
        await shot("7_comparateur_ordi", "#predictor", 1280, 900,
                   js=f"$('#pa').value='{young}';$('#pb').value='{older}';$('#ps').value='hard';renderPredictor()",
                   sel="#pexp >> xpath=ancestor::div[contains(@class,'box')][1]")
        await shot("8_methodo_wta_ordi", "#method", 1280, 900, sel="tr:has-text('Résultats WTA 125')")
        await b.close()
    print("captures :", sorted(os.listdir("shots")))
asyncio.run(main())
