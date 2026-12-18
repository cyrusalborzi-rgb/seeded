"""Point 10 : une vraie page par joueur / joueuse pour Google (pages statiques, lisibles sans JavaScript).

Aujourd'hui les fiches vivent derrière une ancre (#player/…) que Google ignore : il ne connaît que 4 adresses.
Ici, pour chaque joueur du classement, une page à sa propre adresse, en anglais et en français :
  ATP : /players/<slug>/          /fr/joueurs/<slug>/
  WTA : /wta/players/<slug>/      /fr/wta/joueuses/<slug>/
+ une page index par circuit et par langue (liste A-Z, liens que Google suit), titre, description, canonical,
hreflang, Open Graph et données structurées (Person). Le contenu essentiel est écrit dans la page (note, rangs,
surfaces, bilan 12 mois, derniers matchs, titres) avec un bouton vers la fiche complète habituelle.
Aucune donnée brute en plus de ce que le site affiche déjà ; crédits TennisMyLife (« Tennis data provided by TennisMyLife » + lien, licence du 15/12/2026) et Matchstat en bas de chaque page.
"""
import html, json, unicodedata, re
from pathlib import Path
from datetime import datetime, timezone

E = html.escape
SURF = ("hard", "clay", "grass", "indoor")
TX = {
    "en": {"surf": {"hard": "Hard", "clay": "Clay", "grass": "Grass", "indoor": "Indoor"},
           "rank": "Seeded rank", "off": {"atp": "ATP ranking", "wta": "WTA ranking"}, "note": "Seeded Rating",
           "d30": "30-day change", "age": "Age", "hand": "Plays", "R": "right-handed", "L": "left-handed", "ht": "Height",
           "best": "Best ranking", "titles": "Titles", "rec12": "Last 12 months", "wl": "W-L",
           "recent": "Latest matches", "date": "Date", "event": "Tournament", "rd": "Round", "opp": "Opponent", "score": "Score",
           "W": "W", "L": "L", "bysurf": "Rating by surface", "outof": "out of 100",
           "full": "Full profile, rating curve and head-to-head →", "pred": "Compare with another player →",
           "all": {"atp": "All players", "wta": "All players"}, "home": "Home",
           "idx_t": {"atp": "ATP players — Seeded ratings", "wta": "WTA players — Seeded ratings"},
           "idx_d": {"atp": "The {n} players of the Seeded ATP ranking, from A to Z: rating out of 100, rank and profile.",
                     "wta": "The {n} players of the Seeded WTA ranking, from A to Z: rating out of 100, rank and profile."},
           "title": "{name} — Seeded rating {note}/100, ranking and stats | Seeded",
           "desc": "{name} ({ioc}): no. {rank} in the Seeded {circ} ranking (rating {note}/100){off}. Ratings on hard, clay, grass and indoor, latest matches, titles and 12-month record.",
           "desc_f": "{name} ({ioc}): Seeded rating {note}/100{off}, outside the Seeded {circ} top 300. Ratings on hard, clay, grass and indoor, latest matches, titles and 12-month record.",
           "offd": ", {circ} no. {n}", "inactive": "inactive (no match for over 90 days)",
           "what": "The Seeded Rating is our estimate of a player's real level, out of 100: about 10 points apart ≈ 70% chance to win. <a href=\"{m}\">How is it calculated?</a>",
           "credit": "<a href=\"https://tennismylife.org\" target=\"_blank\" rel=\"noopener\">Tennis data provided by TennisMyLife</a> · official rankings, player cards, draws: Matchstat. Seeded is an independent project, not affiliated with the ATP or WTA. Not betting advice."},
    "fr": {"surf": {"hard": "Dur", "clay": "Terre battue", "grass": "Gazon", "indoor": "Indoor"},
           "rank": "Rang Seeded", "off": {"atp": "Classement ATP", "wta": "Classement WTA"}, "note": "Note Seeded",
           "d30": "Évolution sur 30 jours", "age": "Âge", "hand": "Main", "R": "droitier", "L": "gaucher", "ht": "Taille",
           "best": "Meilleur classement", "titles": "Titres", "rec12": "12 derniers mois", "wl": "V-D",
           "recent": "Derniers matchs", "date": "Date", "event": "Tournoi", "rd": "Tour", "opp": "Adversaire", "score": "Score",
           "W": "V", "L": "D", "bysurf": "Note par surface", "outof": "sur 100",
           "full": "Fiche complète, courbe et face-à-face →", "pred": "Comparer avec un autre joueur →",
           "all": {"atp": "Tous les joueurs", "wta": "Toutes les joueuses"}, "home": "Accueil",
           "idx_t": {"atp": "Joueurs ATP — notes Seeded", "wta": "Joueuses WTA — notes Seeded"},
           "idx_d": {"atp": "Les {n} joueurs du classement Seeded ATP, de A à Z : note sur 100, rang et fiche.",
                     "wta": "Les {n} joueuses du classement Seeded WTA, de A à Z : note sur 100, rang et fiche."},
           "title": "{name} — note Seeded {note}/100, classement et stats | Seeded",
           "desc": "{name} ({ioc}) : n°{rank} du classement Seeded {circ} (note {note}/100){off}. Notes sur dur, terre battue, gazon et indoor, derniers matchs, titres et bilan sur 12 mois.",
           "desc_f": "{name} ({ioc}) : note Seeded {note}/100{off}, hors du top 300 Seeded {circ}. Notes sur dur, terre battue, gazon et indoor, derniers matchs, titres et bilan sur 12 mois.",
           "offd": ", n°{n} {circ}", "inactive": "inactif (aucun match depuis plus de 90 jours)",
           "what": "La note Seeded estime le vrai niveau sur 100 : environ 10 points d'écart ≈ 70 % de chances de gagner. <a href=\"{m}\">Comment est-elle calculée ?</a>",
           "credit": "<a href=\"https://tennismylife.org\" target=\"_blank\" rel=\"noopener\">Tennis data provided by TennisMyLife</a> · classements officiels, fiches, tableaux : Matchstat. Seeded est un projet indépendant, sans lien avec l'ATP ou la WTA. Pas un conseil de pari."},
}
FEM = {"droitier": "droitière", "gaucher": "gauchère", "inactif": "inactive", "Comparer avec un autre joueur": "Comparer avec une autre joueuse"}
NAV = {"en": (("rating", "Seeded Rating"), ("tournament", "Draws"), ("calendar", "Calendar"), ("predictor", "Predictor")),
       "fr": (("rating", "Seeded Rating"), ("tournament", "Tableaux"), ("calendar", "Calendrier"), ("predictor", "Comparateur"))}
MOIS = {"Jan": "janv.", "Feb": "févr.", "Mar": "mars", "Apr": "avr.", "May": "mai", "Jun": "juin", "Jul": "juil.", "Aug": "août",
        "Sep": "sept.", "Oct": "oct.", "Nov": "nov.", "Dec": "déc.", "Now": "Auj."}
try:
    import logo as _logo
    LOGO = _logo.icon(bg=None, size=22)
except Exception:
    LOGO = ""
RD = {"F": "F", "SF": "1/2", "QF": "1/4", "R16": "8es", "R32": "16es", "R64": "32es", "R128": "64es", "RR": "Poule", "Q1": "Q1", "Q2": "Q2", "Q3": "Q3"}


def slugify(x):
    x = unicodedata.normalize("NFD", x)
    x = "".join(c for c in x if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "-", x).strip("-")


def slugs(ranking):
    out, seen = [], set()
    for i, r in enumerate(ranking):          # même règle que la page (JS) : doublon → suffixe -<rang>
        s = slugify(r["name"])
        if s in seen:
            s += f"-{i + 1}"
        seen.add(s); out.append(s)
    return out


def paths(circ, lang):
    """(dossier des pages joueurs, page du site, préfixe) pour un circuit et une langue."""
    if circ == "atp":
        return ("players" if lang == "en" else "fr/joueurs"), ("/" if lang == "en" else "/fr/")
    return ("wta/players" if lang == "en" else "fr/wta/joueuses"), ("/wta.html" if lang == "en" else "/fr/wta.html")


LB = {
    "en": dict(draws="Draws", matches="Matches", cal="Calendar", rating="Seeded Rating", players="Players", pred="Predictor", contest="Contest", record="Track record",
               off="ranking", by_surf="By surface", sk_t="Serve & return (12 months)", m12="Last 12 months", chart_t="Seeded Rating — last 24 months",
               recent_t="Last matches (12 months)", fi_t="Player profile", rec_t="Record — last 12 months", best_t="Best win — last 12 months", pal_t="Career titles",
               h_date="Date", h_tourn="Tournament", h_rd="Rd", h_opp="Opponent", h_opprt="Opp. rating", h_score="Score", h_dur="Length", h_pts="Points won",
               h_wl="W–L", h_wpct="Win %", all="All matches", main="Tour level (no Challengers/qualifying)", top10="vs top 10 ({c} rank at the time)",
               win="W", loss="L", sv="Serve", rt="Return", sk_note="Against an average opponent · <a href=\"{m}#method/7\">how?</a>",
               sk_none="Not enough matches with stats in the last 12 months.", age="{a} years old", last="last match", rhythm="{n} match{s} in the last 14 days",
               rb="retired during last match played (small penalty next match)", d30="30 days: {d}", inactive="inactive",
               rk_off="official ranking of {d}", rk_old="rank at his last match, on {d} — it may have changed since",
               under="Underrated by {n} places", over="Overrated by {n} places", inline="In line with his level",
               titles1="{n} title", titlesN="{n} titles", vs10="{w}–{l} vs top 10",
               born="Born", ctry="Country", res="Lives in", body="Height / weight", plays="Plays", coach="Coach", pro="Turned pro", fbest="Career-high ranking",
               ftitles="Titles", car="Career record", best_v="#{r} <span class=\"meta\" style=\"margin:0\">(first reached in {d})</span>",
               car_v="{w}–{l} <span class=\"meta\" style=\"margin:0\">(main tour since 1990)</span>", R="Right-handed", L="Left-handed",
               src_ms="Ranking, titles and record: our match data (since 1990). Profile: Matchstat.", src="Ranking, titles and record: our match data (since 1990).",
               best_txt="{o} <span class=\"meta\">(rated {n})</span><br>{t} · {rd} · {d}", nobest="No win in the last 12 months.",
               dur="Average match length (completed matches, 12 months): ", dur3="<b>{a}</b> best of 3 ({n} matches)", dur5="<b>{a}</b> best of 5 ({n} matches)",
               recent_note="Points won = share of all points won in the match (the core of the Seeded Rating). ≈ = date estimated from the round.",
               pal_sum="<b>{n}</b> title{s} · {l} final{s2} lost", pal_none="No title on the main tour yet.", h_year="Year", h_cat="Category", h_fin="Final against", h_surf="Surface",
               full="Interactive profile: head-to-head, all titles →", cmp="Compare with another player →", az="All players from A to Z",
               upd="Profile updated {d}", ad_lb="ADVERTISEMENT · 728×90", ad_mr="ADVERTISEMENT · 300×250",
               hard="Hard", clay="Clay", grass="Grass", indoor="Indoor", gs="Grand Slam", oly="Olympics",
               fm_ban="<b>Outside the Seeded top 300</b> since {d}. This profile is still updated every night.", fm_rank="outside the top 300",
               fm_few="fewer than 15 matches in 12 months: provisional rating", fm_top="Seeded top 300 →", fm_h="Former top 300 players"),
    "fr": dict(draws="Tableaux", matches="Matchs", cal="Calendrier", rating="Seeded Rating", players="Joueurs", pred="Comparateur", contest="Concours", record="Bilan",
               off="Classement", by_surf="Par surface", sk_t="Service et retour (12 mois)", m12="12 derniers mois", chart_t="Seeded Rating — 24 derniers mois",
               recent_t="Derniers matchs (12 mois)", fi_t="Fiche du joueur", rec_t="Bilan — 12 derniers mois", best_t="Plus belle victoire — 12 derniers mois", pal_t="Palmarès",
               h_date="Date", h_tourn="Tournoi", h_rd="Tour", h_opp="Adversaire", h_opprt="Note adv.", h_score="Score", h_dur="Durée", h_pts="Points gagnés",
               h_wl="V-D", h_wpct="% vict.", all="Tous les matchs", main="Circuit principal (hors Challengers et qualifs)", top10="Contre le top 10 (classement {c} du moment)",
               win="V", loss="D", sv="Service", rt="Retour", sk_note="Face à un adversaire moyen · <a href=\"{m}#method/7\">comment&nbsp;?</a>",
               sk_none="Pas assez de matchs avec statistiques sur les 12 derniers mois.", age="{a} ans", last="dernier match le", rhythm="{n} match{s} sur les 14 derniers jours",
               rb="a abandonné lors de son dernier match (petit malus au prochain)", d30="30 jours : {d}", inactive="inactif",
               rk_off="classement officiel du {d}", rk_old="rang à son dernier match, le {d} — il a pu changer depuis",
               under="Sous-coté de {n} places", over="Surcoté de {n} places", inline="Conforme à son niveau",
               titles1="{n} titre", titlesN="{n} titres", vs10="{w}-{l} contre le top 10",
               born="Naissance", ctry="Pays", res="Résidence", body="Taille / poids", plays="Jeu", coach="Entraîneur", pro="Pro depuis", fbest="Meilleur classement",
               ftitles="Titres", car="Bilan en carrière", best_v="n°{r} <span class=\"meta\" style=\"margin:0\">(atteint pour la première fois en {d})</span>",
               car_v="{w}-{l} <span class=\"meta\" style=\"margin:0\">(circuit principal depuis 1990)</span>", R="Droitier", L="Gaucher",
               src_ms="Classement, titres et bilan : nos données de matchs (depuis 1990). Fiche : Matchstat.", src="Classement, titres et bilan : nos données de matchs (depuis 1990).",
               best_txt="{o} <span class=\"meta\">(noté {n})</span><br>{t} · {rd} · {d}", nobest="Aucune victoire sur les 12 derniers mois.",
               dur="Durée moyenne d'un match (matchs terminés, 12 mois) : ", dur3="<b>{a}</b> en 2 sets gagnants ({n} matchs)", dur5="<b>{a}</b> en 3 sets gagnants ({n} matchs)",
               recent_note="Points gagnés = part de tous les points du match remportés par le joueur (le cœur du Seeded Rating). ≈ = date estimée d'après le tour.",
               pal_sum="<b>{n}</b> titre{s} · {l} finale{s2} perdue{s2}", pal_none="Pas encore de titre sur le circuit principal.", h_year="Année", h_cat="Catégorie", h_fin="Finale contre", h_surf="Surface",
               full="Fiche interactive : face-à-face, tout le palmarès →", cmp="Comparer avec un autre joueur →", az="Tous les joueurs de A à Z",
               upd="Fiche mise à jour le {d}", ad_lb="PUBLICITÉ · 728×90", ad_mr="PUBLICITÉ · 300×250",
               hard="Dur", clay="Terre battue", grass="Gazon", indoor="Indoor", gs="Grand Chelem", oly="Jeux olympiques",
               fm_ban="<b>Hors du top 300 Seeded</b> depuis le {d}. Cette fiche reste mise à jour chaque nuit.", fm_rank="hors top 300",
               fm_few="moins de 15 matchs sur 12 mois : note provisoire", fm_top="Top 300 Seeded →", fm_h="Anciens du top 300"),
}
RD_FR = {"R128": "64es", "R64": "32es", "R32": "16es", "R16": "8es", "QF": "1/4", "SF": "1/2", "F": "F", "RR": "Poules", "BR": "3e place"}
MOIS_L = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
MONTH_L = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
PCLS = {"G": "G", "F": "F", "O": "O", "M": "M", "1000": "M", "PM": "M", "P5": "M", "T1": "M", "500": "c5", "P": "c5", "T2": "c5",
        "250": "c2", "I": "c2", "T3": "c2", "T4": "c2", "T5": "c2", "W": "c2"}
SFK = {"Hard": "hard", "Clay": "clay", "Grass": "grass", "Carpet": "hard", "Indoor": "indoor"}


def fem_fr(x):
    """Même logique que la page WTA en français : le joueur → la joueuse, etc."""
    for a, b in (("un autre joueur", "une autre joueuse"), ("du joueur", "de la joueuse"), ("par le joueur", "par la joueuse"),
                 ("Tous les joueurs", "Toutes les joueuses"), ("Droitier", "Droitière"), ("Gaucher", "Gauchère"), ("droitier", "droitière"),
                 ("gaucher", "gauchère"), ("Sous-coté", "Sous-cotée"), ("Surcoté", "Surcotée"), ("(noté ", "(notée "), ("inactif", "inactive"),
                 ("Masters 1000", "WTA 1000")):
        x = x.replace(a, b)
    x = re.sub(r"\bjoueurs\b", "joueuses", x); x = re.sub(r"\bJoueurs\b", "Joueuses", x)
    return re.sub(r"\bjoueur\b", "joueuse", x)


def fem_en(x):
    x = x.replace("Masters 1000", "WTA 1000")
    return re.sub(r"\bhis\b", "her", re.sub(r"\bhim\b", "her", x))


def num(v, lang, d=1):
    if v is None:
        return "–"
    s = f"{v:.{d}f}"
    return s.replace(".", ",") if lang == "fr" else s


def dt(s, lang):
    return " ".join(MOIS.get(w, w) for w in str(s).split()) if lang == "fr" else str(s)


def d_iso(iso, lang, short=True, day=True):
    try:
        y, m, d = (int(x) for x in iso[:10].split("-"))
    except Exception:
        return iso or ""
    if lang == "fr":
        mo = list(MOIS.values())[m - 1] if short else MOIS_L[m - 1]
        return (f"{d} " if day else "") + f"{mo} {y}"
    mo = MONTH_L[m - 1][:3] if short else MONTH_L[m - 1]
    return (f"{d} " if day else "") + f"{mo} {y}"


def _n(v):
    """Nombre à partir de 185, 185.0 ou « 185 cm » ; None sinon (les fiches Matchstat varient)."""
    if isinstance(v, (int, float)):
        return float(v) or None
    m = re.search(r"\d+(?:[.,]\d+)?", str(v or ""))
    return float(m.group(0).replace(",", ".")) if m else None


def hm(m):
    if not m:
        return ""
    m = int(round(m))
    return f"{m // 60}h{m % 60:02d}"


def pct(v, lang, d=1):
    return "" if v is None else num(v, lang, d) + (" %" if lang == "fr" else "%")


def chart(h, lang, navy, mob=False):
    """Courbe 24 mois en SVG, mêmes règles que la page (mois sans note laissés vides)."""
    W, H, Lm, B, Tm = (400, 210, 34, 25, 14) if mob else (820, 190, 34, 25, 14)
    vals = [x[1] for x in h if x[1] is not None]
    if len(vals) < 2:
        return ""
    lo, hi = int(min(vals) - 2) if min(vals) - 2 >= 0 else int(min(vals) - 2) - 1, min(100, -int(-(max(vals) + 2) // 1))
    lo = int((min(vals) - 2) // 1)
    x = lambda k: Lm + k * (W - Lm - 10) / (len(h) - 1)
    y = lambda v: Tm + (hi - v) * (H - Tm - B) / (hi - lo)
    s, step = "", max(1, round((hi - lo) / 4))
    g = lo
    while g <= hi:
        s += f'<line x1="{Lm}" x2="{W - 10}" y1="{y(g):.1f}" y2="{y(g):.1f}" stroke="#eee"/><text x="{Lm - 6}" y="{y(g) + 4:.1f}" font-size="11" text-anchor="end" fill="#888">{g}</text>'
        g += step
    for k, p in enumerate(h):
        if k % (6 if mob else 3) == 0 or k == len(h) - 1:
            s += f'<text x="{x(k):.1f}" y="{H - 6}" font-size="11" text-anchor="middle" fill="#888">{E(dt(p[0], lang))}</text>'
    seg = []
    def flush():
        nonlocal s, seg
        if len(seg) > 1:
            s += f'<polyline fill="none" stroke="{navy}" stroke-width="2" points="{" ".join(seg)}"/>'
        elif len(seg) == 1:
            cx, cy = seg[0].split(",")
            s += f'<circle cx="{cx}" cy="{cy}" r="2" fill="{navy}"/>'
        seg = []
    for k, p in enumerate(h):
        if p[1] is None:
            flush()
        else:
            seg.append(f"{x(k):.1f},{y(p[1]):.1f}")
    flush()
    lv = h[-1][1]
    if lv is not None:
        s += (f'<circle cx="{x(len(h) - 1):.1f}" cy="{y(lv):.1f}" r="4" fill="{navy}"/><text x="{x(len(h) - 1) - 6:.1f}" y="{y(lv) - 8:.1f}" '
              f'font-size="12" font-weight="bold" text-anchor="end">{num(lv, lang)}</text>')
    return f'<svg class="{"chm" if mob else "chd"}" width="100%" viewBox="0 0 {W} {H}" role="img">{s}</svg>'


# 18/12 (point 3b) : Cloudflare Web Analytics, sans cookie (jeton public, pas un secret)
CF_BEACON = '<!-- Cloudflare Web Analytics --><script type=\'module\' src=\'https://static.cloudflareinsights.com/beacon.min.js\' data-cf-beacon=\'{"token": "e45738d65f784f5c8637605c216a8dc2"}\'></script><!-- End Cloudflare Web Analytics -->'


def shell(lang, circ, title, desc, canon, alt, body, site_url, ctx, other_lang_url, jsonld=None):
    """Même habillage que le site : bandeau, menu, bandeau gris, styles du site (fichier /seo/site-<circ>.css)."""
    T = LB[lang]
    sfx = "-wta" if circ == "wta" else ""
    home = paths(circ, lang)[1]
    base = "/fr/" if lang == "fr" else "/"
    alts = "".join(f'<link rel="alternate" hreflang="{l}" href="{u}">' for l, u in alt) + f'<link rel="alternate" hreflang="x-default" href="{alt[0][1]}">'
    ld = f'<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>' if jsonld else ""
    nav = "".join(f'<a href="{home}#{h}"{" class=\"on\"" if h == "player" else ""}>{T[k]}</a>' for h, k in
                  (("tournament", "draws"), ("matches", "matches"), ("calendar", "cal"), ("rating", "rating"), ("player", "players"),
                   ("predictor", "pred"), ("contest", "contest"), ("record", "record")))
    en, fr = (canon, other_lang_url) if lang == "en" else (other_lang_url, canon)
    return f"""<!DOCTYPE html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}"><link rel="canonical" href="{canon}">{alts}
<meta property="og:type" content="profile"><meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{canon}"><meta property="og:image" content="https://{site_url}/apple-touch-icon{sfx}.png"><meta name="twitter:card" content="summary">
<link rel="icon" type="image/png" href="/favicon-32{sfx}.png"><link rel="apple-touch-icon" href="/apple-touch-icon{sfx}.png">
<link rel="stylesheet" href="/seo/site-{circ}.css"><link rel="stylesheet" href="/seo/flags-{circ}.css">{ld}</head><body>
<div class="top"><div class="topin">{ctx["logo"].replace('href="#home"', f'href="{home}"')}<span class="nav">{nav}</span><span class="sp"></span>
<span class="circ"><a href="{base}"{" class=\"on\"" if circ == "atp" else ""}>ATP</a><a href="{base}wta.html"{" class=\"on\"" if circ == "wta" else ""}>WTA</a></span>
<span class="lang"><a href="{en}"{" class=\"on\"" if lang == "en" else ""}>EN</a> | <a href="{fr}"{" class=\"on\"" if lang == "fr" else ""}>FR</a></span><span class="plus">Seeded+</span></div></div>
<div class="sub"><div class="subin">{T["upd"].format(d=d_iso(ctx["upd"], lang))}</div></div>
<div class="wrap"><div class="ad lb">{T["ad_lb"]}</div>
{body}
<div class="foot">{TX[lang]["credit"]}<br><a href="{home}">seeded-tennis.com</a> · <a href="{home}#method">{"Méthodologie" if lang == "fr" else "Methodology"}</a> · <a href="/{paths(circ, lang)[0]}/">{fem_fr(T["az"]) if circ == "wta" and lang == "fr" else T["az"]}</a></div>
</div>{CF_BEACON}</body></html>
"""


def player_page(r, p, i, ctx, circ, lang, site_url, fm=None):
    T, R, slg = LB[lang], ctx["R"], ctx["slg"]
    C = circ.upper()
    nr = "n°" if lang == "fr" else "#"
    name, ioc, iso = r["name"], r.get("ioc") or "", r.get("iso") or ""
    slug = fm["slug"] if fm else slg[i]                  # point 13 : fm = joueur sorti du top 300 (pas de rang, pas de voisins)
    folder, home = paths(circ, lang)
    off = r.get("atp")
    old_ = bool(r.get("atp_old"))
    offd = TX[lang]["offd"].format(n=off, circ=C) if off and not old_ else ""
    title = TX[lang]["title"].format(name=name, note=num(r["note"], lang))
    desc = TX[lang]["desc_f" if fm else "desc"].format(name=name, ioc=ioc, rank=r.get("rank"), circ=C, note=num(r["note"], lang), off=offd)
    canon = f"https://{site_url}/{folder}/{slug}/"
    alt = [(l, f"https://{site_url}/{paths(circ, l)[0]}/{slug}/") for l in ("en", "fr")]
    other = alt[1][1] if lang == "en" else alt[0][1]
    fl = lambda c: f'<span class="fl fl-{c}"></span>' if c else ""
    plink = lambda k, txt=None: f'<a class="pl" href="/{folder}/{slg[k]}/">{E(txt or R[k]["name"])}</a>'
    oppl = lambda k, nm, c: fl(c) + (plink(k, nm) if isinstance(k, int) and 0 <= k < len(R) and R[k]["name"] == nm else E(nm or ""))
    b, f, rc = p.get("bio") or {}, p.get("fiche") or {}, p.get("record") or {}
    sep = " · "
    # en-tête : joueur précédent / suivant, nom, ligne d'infos
    prev = f'◀ {nr}{i} {fl(R[i - 1].get("iso"))}{plink(i - 1)}' if not fm and i > 0 else ""
    nxt = f'{fl(R[i + 1].get("iso"))}{plink(i + 1)} {nr}{i + 2} ▶' if not fm and i < len(R) - 1 else ""
    if fm:
        nxt = f'<a href="{home}#rating">{T["fm_top"]}</a>'
    az = fem_fr(T["az"]) if circ == "wta" and lang == "fr" else T["az"]
    meta = [ioc, b.get("age") and T["age"].format(a=b["age"]), _n(b.get("ht")) and num(_n(b["ht"]) / 100, lang, 2) + " m",
            b.get("hand") in ("R", "L") and T[b["hand"]].lower(),
            p.get("last_day") and f'{T["last"]} {"≈ " if p.get("last_e") else ""}{dt(p["last_day"], lang)}',
            r.get("rb") and T["rb"], r.get("n14") and T["rhythm"].format(n=r["n14"], s="s" if r["n14"] > 1 and lang == "fr" else ("es" if r["n14"] > 1 else ""))]
    head = (f'<div class="plnav"><span>{prev}</span><span class="sp"></span><a href="/{folder}/">{az}</a><span class="sp"></span><span id="pl-next">{nxt}</span></div>'
            f'<div style="margin:6px 0 10px"><h1 style="margin:0">{fl(iso)}{E(name)}</h1><div class="meta" style="margin:2px 0 0">{sep.join(x for x in meta if x)}</div></div>')
    if fm:
        head += f'<div class="fmban">{T["fm_ban"].format(d=d_iso(fm["out"], lang, short=False))}</div>'
    # les 5 cartes
    mv = r.get("mv")
    mvh = "" if "mv" not in r else (f'<span class="mv nw">{"nouveau" if lang == "fr" else "new"}</span>' if mv is None else
                                    f'<span class="mv {"up" if mv > 0 else "down" if mv < 0 else "z"}">{"▲" + str(mv) if mv > 0 else "▼" + str(-mv) if mv < 0 else "="}</span>')
    d30 = r.get("d30")
    d30h = "" if d30 is None else f'<br><span class="meta">{T["d30"].format(d=f"<b class=\"{"up" if d30 > 0 else "down" if d30 < 0 else ""}\">{("+" if d30 > 0 else "") + num(d30, lang)}</b>")}</span>'
    c1 = (f'<div class="card"><div class="k">Seeded Rating</div><div class="big">{num(r["note"], lang)}</div><div style="margin-top:4px">'
          + (f'<span class="meta" style="margin:0">{T["fm_rank"]}</span>' + (f'<br><span class="meta" style="margin:0">{T["fm_few"]}</span>' if fm.get("few") else "") if fm else f'Seeded <b>{nr}{r["rank"]}</b>{mvh}')
          + (f'<span class="tag">{T["inactive"]}</span>' if r.get("inactive") else "") + d30h + "</div></div>")
    gap = r.get("gap")
    gaph = ""
    if r.get("atp_off") and ctx.get("rank_off"):
        gaph += f'<span class="meta" style="margin:0">{T["rk_off"].format(d=d_iso(ctx["rank_off"], lang))}</span><br>'
    if old_:
        gaph += f'<span class="meta" style="margin:0">{T["rk_old"].format(d=d_iso(r.get("atp_d") or "", lang))}</span>'
    elif gap is not None:
        gaph += (f'<span class="up">{T["under"].format(n=gap)}</span>' if gap >= 3 else f'<span class="down">{T["over"].format(n=-gap)}</span>' if gap <= -3 else T["inline"])
    c2 = f'<div class="card"><div class="k">{T["off"]} {C}</div><div class="v">{("≈" if old_ else "") + nr + str(off) if off else "–"}</div><div>{gaph}</div></div>'
    srows = "".join(f'<tr><td>{T[s]}</td><td class="n b">{num(r.get(s), lang)}</td>{"" if fm else '<td class="n meta" style="margin:0">' + nr + str(sum(1 for o in R if (o.get(s) or -1) > (r.get(s) or -1)) + 1) + '</td>'}</tr>'
                    for s in SURF if r.get(s) is not None)
    c3 = f'<div class="card"><div class="k">{T["by_surf"]}</div><table style="margin-top:4px">{srows}</table></div>'
    sk = (r.get("sk") or {}).get("all")
    if sk:
        skr = lambda j: sum(1 for o in R if (o.get("sk") or {}).get("all") and o["sk"]["all"][j] > sk[j]) + 1
        skh = "".join(f'<tr><td>{T[v]}</td><td class="n b">{pct(sk[j], lang)}</td><td class="n meta" style="margin:0">{nr}{skr(j)}</td></tr>' for j, v in ((0, "sv"), (1, "rt")))
        skn = T["sk_note"].format(m=home)
    else:
        skh, skn = "", T["sk_none"]
    c4 = f'<div class="card"><div class="k">{T["sk_t"]}</div><table style="margin-top:4px">{skh}</table><div class="meta" style="margin:4px 0 0;font-size:11px">{skn}</div></div>'
    wl = lambda x: f'{x[0]}{"-" if lang == "fr" else "–"}{x[1]}'
    nt = p.get("titles") or 0
    t10 = rc.get("top10") or [0, 0]
    c5 = (f'<div class="card"><div class="k">{T["m12"]}</div><div class="v">{wl(rc["all"]) if rc.get("all") else "–"}</div>'
          f'<div>{(T["titlesN"] if nt > 1 or (lang == "en" and nt != 1) else T["titles1"]).format(n=nt)}{sep}{T["vs10"].format(w=t10[0], l=t10[1])}</div></div>')
    hero = f'<div class="hero">{c1}{c2}{c3}{c4}{c5}</div>'
    # colonne de gauche : courbe, derniers matchs, palmarès
    navy = ctx["navy"]
    ch = chart(p.get("history") or [], lang, navy) + chart(p.get("history") or [], lang, navy, mob=True)
    left = f'<div class="box"><h2>{T["chart_t"]}</h2><div class="boxin">{ch}</div></div>' if ch else ""
    rows = ""
    for m in p.get("recent") or []:
        rd = RD_FR.get(m.get("rd"), m.get("rd") or "") if lang == "fr" else (m.get("rd") or "")
        sc = str(m.get("score") or "")
        if lang == "fr":
            sc = re.sub(r"\s*\bRET\b", " ab.", sc)
        rows += (f'<tr><td style="white-space:nowrap">{"≈&nbsp;" if m.get("e") else ""}{E(dt(m.get("date", ""), lang))}</td><td>{E(m.get("t", ""))}</td><td>{E(rd)}</td>'
                 f'<td>{oppl(m.get("opp_i"), m.get("opp"), m.get("opp_iso"))}</td><td class="n">{num(m.get("opp_note"), lang)}</td>'
                 f'<td class="{"up" if m.get("res") == "W" else "down"}">{T["win"] if m.get("res") == "W" else T["loss"]}</td><td>{E(sc)}</td>'
                 f'<td class="n">{hm(m.get("min")) or "–"}</td><td class="n">{pct(m.get("dom"), lang)}</td></tr>')
    if rows:
        left += (f'<div class="box"><h2>{T["recent_t"]}</h2><div class="boxin"><table><tr><th>{T["h_date"]}</th><th>{T["h_tourn"]}</th><th>{T["h_rd"]}</th>'
                 f'<th>{T["h_opp"]}</th><th>{T["h_opprt"]}</th><th></th><th>{T["h_score"]}</th><th>{T["h_dur"]}</th><th>{T["h_pts"]}</th></tr>{rows}</table>'
                 f'<div class="meta" style="margin-top:6px">{T["recent_note"]}</div></div></div>')
    pal = p.get("pal") or []
    Wn = [x for x in pal if x[7] and x[2] != "C"]
    Ln = [x for x in pal if not x[7] and x[2] != "C"]
    def cat(c, nm):
        if c == "G": return T["gs"]
        if c == "O": return T["oly"]
        if c == "F": return f"{C} Finals"
        if PCLS.get(c) == "M": return "Masters 1000" if circ == "atp" else "WTA 1000"
        if PCLS.get(c) == "c5": return f"{C} 500"
        return f"{C} 250"
    prow = "".join(f'<tr><td>{x[0][:4]}</td><td>{fl(x[8] if len(x) > 8 else "")}{E(T["oly"] if x[2] == "O" else x[1])}</td><td><span class="ct {PCLS.get(x[2], "")}">{E(cat(x[2], x[1]))}</span></td>'
                   f'<td>{oppl(x[5], x[4], x[9] if len(x) > 9 else "")}</td><td style="white-space:nowrap">{E(x[6])}</td><td>{T.get(SFK.get(x[3], ""), x[3] or "–")}</td></tr>' for x in Wn[:15])
    psum = T["pal_sum"].format(n=len(Wn), s="s" if len(Wn) > 1 or (lang == "en" and len(Wn) != 1) else "", l=len(Ln), s2="s" if len(Ln) > 1 or (lang == "en" and len(Ln) != 1) else "")
    left += (f'<div class="box"><h2>{T["pal_t"]}</h2><div class="boxin"><div class="meta" style="margin:0 0 8px;font-size:13px;color:#333">{psum}</div>'
             + (f'<table><tr><th>{T["h_year"]}</th><th>{T["h_tourn"]}</th><th>{T["h_cat"]}</th><th>{T["h_fin"]}</th><th>{T["h_score"]}</th><th>{T["h_surf"]}</th></tr>{prow}</table>' if prow else f'<div>{T["pal_none"]}</div>')
             + "</div></div>")
    # colonne de droite : boutons, fiche, bilan, plus belle victoire
    right = "" if fm else (f'<div class="box"><div class="boxin" style="text-align:center"><a class="btn shb" style="display:inline-block;margin-bottom:6px" href="{home}#player/{slug}">{T["full"]}</a><br>'
             f'<a class="btn" style="display:inline-block" href="{home}#predictor/{slug}">{T["cmp"]}</a></div></div>')
    fr_ = []
    if f.get("birthday"):
        fr_.append((T["born"], f'{d_iso(f["birthday"], lang, short=False)} ({T["age"].format(a=b.get("age"))})' + (f', {E(f["birthplace"])}' if f.get("birthplace") else "")
                    if b.get("age") else d_iso(f["birthday"], lang, short=False)))
    elif b.get("age"):
        fr_.append((T["born"], T["age"].format(a=b["age"])))
    fr_.append((T["ctry"], fl(iso) + E(ctx["cname"](iso, lang) if iso else ioc)))
    if f.get("residence"): fr_.append((T["res"], E(f["residence"])))
    ht, wt = _n(f.get("height")) or _n(b.get("ht")), _n(f.get("weight"))
    if ht and ht < 3:                      # taille parfois donnée en mètres
        ht *= 100
    if ht and not 140 <= ht <= 230:        # format inattendu : on n'affiche pas une taille fausse
        ht = None
    if wt and "lb" in str(f.get("weight")).lower():
        wt = round(wt * 0.4536)
    if ht or wt:
        fr_.append((T["body"], " · ".join(x for x in (ht and num(ht / 100, lang, 2) + " m", wt and f'{wt:g} kg') if x)))
    if f.get("plays"):
        pv = f["plays"]
        if lang == "fr":
            for a_, b_ in (("Right-Handed", "droitier"), ("Left-Handed", "gaucher"), ("Two-Handed Backhand", "revers à deux mains"), ("One-Handed Backhand", "revers à une main")):
                pv = re.sub(a_, b_, pv, flags=re.I)
        fr_.append((T["plays"], E(pv[:1].upper() + pv[1:])))
    elif b.get("hand") in ("R", "L"):
        fr_.append((T["plays"], T[b["hand"]]))
    if f.get("coach"): fr_.append((T["coach"], E(f["coach"])))
    if f.get("turned_pro"): fr_.append((T["pro"], E(str(f["turned_pro"]))))
    if f.get("best"): fr_.append((T["fbest"], T["best_v"].format(r=f["best"], d=d_iso(f.get("best_d") or "", lang, short=False, day=False))))
    fr_.append((T["ftitles"], str(len(Wn))))
    if f.get("car"): fr_.append((T["car"], T["car_v"].format(w=f["car"][0], l=f["car"][1])))
    fiche = "".join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in fr_)
    right += (f'<div class="box"><h2>{T["fi_t"]}</h2><div class="boxin"><table class="fiche">{fiche}</table>'
              f'<div class="meta" style="margin-top:6px">{T["src_ms"] if f.get("birthday") or f.get("plays") else T["src"]}</div></div></div>')
    wp = lambda x: pct(100 * x[0] / (x[0] + x[1]), lang, 0) if x and x[0] + x[1] else "–"
    rr = "".join(f'<tr><td style="white-space:normal">{"<b>" + T[k] + "</b>" if j == 0 else T[k].format(c=C)}</td><td class="n">{wl(x)}</td><td class="n{" b" if j == 0 else ""}">{wp(x)}</td></tr>'
                 for j, (k, x) in enumerate((("all", rc.get("all")), ("hard", rc.get("hard")), ("clay", rc.get("clay")), ("grass", rc.get("grass")),
                                             ("indoor", rc.get("indoor") or [0, 0]), ("main", rc.get("main")), ("top10", rc.get("top10")))) if x)
    durl = [x for x in ((r.get("m3") and T["dur3"].format(a=hm(r["m3"]), n=r.get("n3"))), (r.get("m5") and T["dur5"].format(a=hm(r["m5"]), n=r.get("n5")))) if x]
    right += (f'<div class="box"><h2>{T["rec_t"]}</h2><div class="boxin"><table><tr><th></th><th>{T["h_wl"]}</th><th>{T["h_wpct"]}</th></tr>{rr}</table>'
              + (f'<div class="meta" style="margin-top:6px">{T["dur"]}{sep.join(durl)}</div>' if durl else "") + "</div></div>")
    bw = p.get("best")
    if bw:
        rd = RD_FR.get(bw.get("rd"), bw.get("rd") or "") if lang == "fr" else (bw.get("rd") or "")
        bwh = T["best_txt"].format(o=f'<b>{oppl(bw.get("opp_i"), bw.get("opp"), bw.get("opp_iso"))}</b>', n=num(bw.get("opp_note"), lang), t=E(bw.get("t", "")), rd=E(rd),
                                   d=("≈ " if bw.get("e") else "") + dt(bw.get("date", ""), lang)) + f' · <b>{E(bw.get("score") or "")}</b>'
    else:
        bwh = T["nobest"]
    right += f'<div class="box"><h2>{T["best_t"]}</h2><div class="boxin" style="line-height:1.6">{bwh}</div></div><div class="ad mr">{T["ad_mr"]}</div>'
    body = head + hero + f'<div class="grid"><div>{left}</div><div>{right}</div></div>'
    if circ == "wta":
        body = fem_fr(body) if lang == "fr" else fem_en(body)
    jsonld = {"@context": "https://schema.org", "@type": "Person", "name": name, "url": canon, "description": desc,
              "nationality": ioc or None, "jobTitle": "Professional tennis player" if lang == "en" else ("Joueuse de tennis professionnelle" if circ == "wta" else "Joueur de tennis professionnel")}
    if f.get("birthday"):
        jsonld["birthDate"] = f["birthday"]
    jsonld = {k: v for k, v in jsonld.items() if v}
    return shell(lang, circ, title, desc if circ == "atp" or lang == "en" else fem_fr(desc), canon, alt, body, site_url, ctx, other, jsonld), alt


def index_page(ranking, slg, circ, lang, site_url, ctx, fms=()):
    T = TX[lang]
    folder, home = paths(circ, lang)
    order = sorted(range(len(ranking)), key=lambda i: slugify(ranking[i]["name"].split()[-1] + " " + ranking[i]["name"]))
    fl = lambda r: f'<span class="fl fl-{r["iso"]}"></span>' if r.get("iso") else ""
    nr = "n°" if lang == "fr" else "#"
    rows = "".join(f'<li><a class="pl" href="/{folder}/{slg[i]}/">{fl(R_)}{E(R_["name"])}</a> <span class="meta">{nr}{R_["rank"]} · {num(R_["note"], lang)}</span></li>'
                   for i in order for R_ in (ranking[i],))
    title = T["idx_t"][circ] + " | Seeded"
    desc = T["idx_d"][circ].format(n=len(ranking))
    canon = f"https://{site_url}/{folder}/"
    alt = [(l, f"https://{site_url}/{paths(circ, l)[0]}/") for l in ("en", "fr")]
    other = alt[1][1] if lang == "en" else alt[0][1]
    body = f'<h1>{E(T["idx_t"][circ])}</h1><div class="meta">{E(desc)}</div><ul class="az">{rows}</ul>'
    if fms:                                  # point 13 : joueurs sortis du top 300 (leur page reste en ligne)
        fr_ = "".join(f'<li><a class="pl" href="/{folder}/{f["slug"]}/">{fl(f["r"])}{E(f["r"]["name"])}</a> <span class="meta">{num(f["r"]["note"], lang)}</span></li>'
                      for f in sorted(fms, key=lambda f: slugify(f["r"]["name"].split()[-1] + " " + f["r"]["name"])))
        body += f'<h2 style="margin-top:18px">{E(LB[lang]["fm_h"])}</h2><ul class="az">{fr_}</ul>'
    return shell(lang, circ, title, desc, canon, alt, body, site_url, ctx, other), alt


EXTRA_CSS = """
.az{columns:3 230px;padding-left:18px;margin:10px 0 0;font-size:13px}.az li{margin:3px 0;break-inside:avoid}.az .meta{margin:0}
.fmban{background:#fff8e1;border:1px solid #eadfb8;padding:7px 10px;margin:0 0 10px;font-size:13px;color:#5a4a1a}
.plnav{justify-content:space-between}
.page{display:block}
.chm{display:none}
@media (max-width:760px){.chd{display:none}.chm{display:block}.plnav .sp{display:none}.plnav{flex-wrap:wrap;gap:4px 8px}}
"""


def build(site_data, circ, SITE, site_url, flags_css, site_html="", theme=None, former=()):
    """Écrit toutes les pages du circuit ; renvoie la liste des groupes d'adresses (pour le plan du site)."""
    R = site_data["ranking"]
    P = {p["id"]: p for p in site_data.get("players", []) if isinstance(p, dict) and p.get("id")}
    slg = slugs(R)
    m = re.search(r"<style>(.*?)</style>", site_html, re.S)
    lg = re.search(r'<a class="logo".*?</a>', site_html, re.S)
    try:                                   # noms de pays EN/FR (table figée, mêmes exceptions que la page : Taipei chinois, Grande-Bretagne)
        _cn = json.loads((Path(__file__).with_name("country_names.json")).read_text())
        cname = lambda iso, lang: (_cn.get(iso) or [iso.upper()] * 2)[lang == "fr"]
    except Exception:
        cname = None
    ctx = {"R": R, "slg": slg, "rank_off": site_data.get("rank_off"), "upd": _iso(site_data.get("date")),
           "logo": lg.group(0) if lg else f'<a class="logo" href="#home">{LOGO}<span>SEED<i>ED</i></span></a>',
           "navy": "#8a1c4a" if circ == "wta" else "#1d3557", "cname": cname or (lambda iso, lang: iso.upper())}
    (SITE / "seo").mkdir(exist_ok=True)
    groups, n, bad = [], 0, 0
    used = {r.get("iso") for r in R} | {m_.get("opp_iso") for p in P.values() for m_ in (p.get("recent") or [])} \
        | {x[k] for p in P.values() for x in (p.get("pal") or []) for k in (8, 9) if len(x) > k} | {(p.get("best") or {}).get("opp_iso") for p in P.values()}
    taken, fms = set(slg), []                 # point 13 : pages des joueurs sortis du top 300 (même adresse qu'avant)
    for f in former or []:
        s_ = slugify(f["r"]["name"])
        if s_ and s_ not in taken:
            taken.add(s_); fms.append({**f, "slug": s_})
    used |= {f["r"].get("iso") for f in fms} | {m_.get("opp_iso") for f in fms for m_ in (f["p"].get("recent") or [])} \
        | {x[k] for f in fms for x in (f["p"].get("pal") or []) for k in (8, 9) if len(x) > k}
    (SITE / "seo" / f"site-{circ}.css").write_text((m.group(1) if m else "") + EXTRA_CSS)
    (SITE / "seo" / f"flags-{circ}.css").write_text("\n".join(l for l in flags_css.split("\n") if not l.startswith(".fl-") or l[4:l.index("{")] in used))
    for lang in ("en", "fr"):
        folder = paths(circ, lang)[0]
        for i, r in enumerate(R):
            try:
                html_, alt = player_page(r, P.get(r["id"], {}), i, ctx, circ, lang, site_url)
            except Exception as e:             # une fiche bizarre ne doit jamais bloquer la mise à jour du site
                print(f"  page Google ignorée ({circ} {lang} n°{i + 1}) : {type(e).__name__}")
                bad += 1
                continue
            for a_, b_ in (theme or {}).items():
                html_ = html_.replace(a_, b_)
            d = SITE / folder / slg[i]
            d.mkdir(parents=True, exist_ok=True)
            (d / "index.html").write_text(html_, encoding="utf-8")
            if lang == "en":
                groups.append(alt); n += 1
        for f in fms:
            try:
                html_, alt = player_page(f["r"], f["p"], None, ctx, circ, lang, site_url, fm=f)
            except Exception as e:
                print(f"  page Google ignorée ({circ} {lang} hors top 300 {f['slug']}) : {type(e).__name__}")
                bad += 1
                continue
            for a_, b_ in (theme or {}).items():
                html_ = html_.replace(a_, b_)
            d = SITE / folder / f["slug"]
            d.mkdir(parents=True, exist_ok=True)
            (d / "index.html").write_text(html_, encoding="utf-8")
            if lang == "en":
                groups.append(alt)
        html_, alt = index_page(R, slg, circ, lang, site_url, ctx, fms)
        for a_, b_ in (theme or {}).items():
            html_ = html_.replace(a_, b_)
        (SITE / folder).mkdir(parents=True, exist_ok=True)
        (SITE / folder / "index.html").write_text(html_, encoding="utf-8")
        if lang == "en":
            groups.append(alt)
    old = SITE / "seo" / "seo.css"
    if old.exists():
        old.unlink()
    print(f"pages Google ({circ.upper()}) : {n} joueurs × 2 langues + {len(fms)} hors top 300 + 2 pages index" + (f" ({bad} ignorée(s))" if bad else ""))
    return groups


def _iso(s):
    """'17 Nov 2026' -> '2026-11-17' (date des données)."""
    try:
        return datetime.strptime(str(s), "%d %b %Y").strftime("%Y-%m-%d")
    except Exception:
        return datetime.now(timezone.utc).strftime("%Y-%m-%d")
