"""Aperçu v0.59 (point 8b) : captures d'écran du site construit côté robot + exemples de pourcentages avant / après.
N'enregistre QUE des images dans shots/ ; n'affiche que des noms de joueuses et des pourcentages du modèle."""
import asyncio, json, math, os
from playwright.async_api import async_playwright
BASE = "http://localhost:8765/fr/wta.html"
os.makedirs("shots", exist_ok=True)
d = json.load(open("outputs/site_data_wta.json"))
R = d["ranking"]
us = sorted(r.get("u", 0) for r in R)
print(f"pente {d.get('pslope')} · facteur typique {d.get('ueff')} · incertitude médiane {us[len(us) // 2]:.3f} · "
      f"joueuses avec une note peu sûre (u > 0,3) : {sum(u > 0.3 for u in us)} sur {len(us)}")


def pct(a, b, new, sf="hard"):
    g = (a[sf] - b[sf]) * 15 + (a.get("yb", 0) - b.get("yb", 0))
    k = d["pslope"] / math.sqrt(1 + a.get("u", 0) + b.get("u", 0)) if new else 0.81
    return 100 / (1 + 10 ** (-g * k / 400))


top = list(range(10))
unsure = sorted(range(len(R)), key=lambda i: -R[i].get("u", 0))[:40]
unsure = [i for i in unsure if i < 120][:5]
print("Exemples (dur) — avant v0.59 → avec v0.59 :")
for a, b in ((0, 1), (0, 4), (2, 7)) + tuple((top[k], unsure[k]) for k in range(min(4, len(unsure)))):
    A, B = R[a], R[b]
    print(f"  {A['name']} (n°{a + 1}, u {A.get('u', 0):.2f}) contre {B['name']} (n°{b + 1}, u {B.get('u', 0):.2f}) : "
          f"{pct(A, B, 0):.0f} % → {pct(A, B, 1):.0f} %")
pa, pb = (top[0], unsure[0]) if unsure else (0, 1)


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()

        async def shot(name, hash_, w, h=900, js=None, sel=None, view=False):
            pg = await b.new_page(viewport={"width": w, "height": h})
            pg.on("pageerror", lambda e: print("ERREUR JS", name, str(e)[:200]))
            await pg.goto(BASE + hash_); await pg.wait_for_timeout(2500)
            if js:
                await pg.evaluate(js); await pg.wait_for_timeout(800)
            if sel and view:                     # mobile : l'écran entier, ligne remontée en haut
                await pg.locator(sel).first.evaluate("e => e.scrollIntoView({block: 'start'})"); await pg.wait_for_timeout(300)
                await pg.screenshot(path=f"shots/{name}.png")
            elif sel:
                el = pg.locator(sel).first
                await el.scroll_into_view_if_needed(); await el.screenshot(path=f"shots/{name}.png")
            else:
                await pg.screenshot(path=f"shots/{name}.png")
            await pg.close()
        js = f"$('#pa').value='{pa}';$('#pb').value='{pb}';$('#ps').value='hard';renderPredictor()"
        box = "#pexp >> xpath=ancestor::div[contains(@class,'box')][1]"
        await shot("1_comparateur_ordi", "#predictor", 1280, 900, js=js, sel=box)
        await shot("2_comparateur_mobile", "#predictor", 390, 900, js=js, sel="#pa", view=True)
        await shot("3_methodo_ordi", "#method", 1280, 900, sel="tr:has-text('✅ Fiabilité de chaque note')")
        await shot("4_methodo_mobile", "#method", 390, 900, sel="tr:has-text('✅ Fiabilité de chaque note')", view=True)
        await shot("5_methodo_service_retour_ordi", "#method", 1280, 900, sel="tr:has-text('Modèle service / retour')")
        await b.close()
    print("captures :", sorted(os.listdir("shots")))
asyncio.run(main())
