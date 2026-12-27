"""Widget « Seeded » pour les sites partenaires (point 3c) — ÉTEINT PAR DÉFAUT.

Ne s'écrit que si SEEDED_WIDGET=1 : Matchstat a demandé d'attendre sa confirmation écrite avant tout lancement.
Une seule page (site/widget/index.html), à intégrer en iframe. Elle ne contient QUE des chiffres calculés par Seeded
(notes, probabilités, chances de titre), jamais de classement officiel, de résultat ni de fiche ; pas de fichier de données à part.
Réglages dans l'adresse : f=title|duel|rating · c=atp|wta · l=fr|en · th=light|dark · t=<tournoi> · a=, b= (joueurs) · s=surface · bo=3|5
"""
import json, os
from datetime import datetime, timezone
from pathlib import Path

import flags
from logo import icon

ROOT = Path(__file__).resolve().parent.parent
RH = 6.25                                    # bonus de rythme par match sur 14 jours (même valeur que « Qui gagne ? »)
CATS = {"G": 6, "F": 5, "M": 4, "1000": 4, "500": 3, "250": 2, "C": 0, "125": 0}
FR = {"Australian Open": "Open d'Australie", "Roland Garros": "Roland-Garros", "Monte Carlo": "Monte-Carlo", "Geneva": "Genève",
      "Hamburg": "Hambourg", "Barcelona": "Barcelone", "Vienna": "Vienne", "Brussels": "Bruxelles", "Basel": "Bâle", "Beijing": "Pékin",
      "Bucharest": "Bucarest", "Copenhagen": "Copenhague", "Mallorca": "Majorque"}


def _fr(name):
    for k, v in FR.items():
        if name.startswith(k + " ") or name == k:
            return v + name[len(k):]
    return name


def _top(players):
    pl = [p for p in players if p["name"] != "BYE" and not str(p["name"]).startswith("Qualifier")]
    pl = sorted(pl, key=lambda p: -p["reach"][-1])[:5]
    return [[p["name"], p.get("iso") or flags.iso_player(p.get("ioc") or "") or "", round(p["reach"][-1], 1)] for p in pl]


def payload(site_data):
    """Uniquement nos chiffres. Le rythme, le retour d'abandon et la tendance sont fondus dans un seul ajustement."""
    rb = site_data.get("retback") or 0
    P = [[r["name"], r.get("iso") or "", r["note"], r.get("d30") or 0, r["hard"], r["clay"], r["grass"], r["indoor"],
          round(RH * (r.get("n14") or 0) - rb * (r.get("rb") or 0) + (r.get("yb") or 0), 2), round(r.get("u") or 0, 4), r.get("slug") or ""]
         for r in site_data["ranking"]]
    T = []
    for x in site_data.get("draws") or []:
        dd = (site_data.get("drawd") or {}).get(x["slug"])
        if not dd:
            continue
        T.append({"s": x["slug"], "n": [x["name"], _fr(x["name"])], "w": CATS.get(str(x["cat"]), 1), "d": x["start"], "e": int(bool(x["final"])),
                  "u": (x.get("updated") or "")[:10], "c": x["champ"][0] if x.get("champ") and x.get("final") else None, "p": _top(dd["players"])})
    now = [i for i, t in enumerate(T) if not t["e"] and t["w"]]          # par défaut : le plus gros tournoi en cours, hors Challengers
    best = max(now, key=lambda i: (T[i]["w"], T[i]["d"]), default=None)
    return {"P": P, "ps": site_data.get("pslope") or 1, "T": T, "t": best}


def html(data, demo=None):
    """data = {"atp": payload, "wta": payload}. demo : tournoi d'exemple par circuit (page de présentation seulement)."""
    used = {p[1] for c in data.values() for p in c["P"]} | {p[1] for c in data.values() for t in c["T"] for p in t["p"]} \
        | {p[1] for t in (demo or {}).values() for p in t["p"]}
    fl = "\n".join(l for l in flags.css().split("\n") if l.startswith(".fl-") and l[4:l.index("{")] in used)
    wta_icon = (ROOT / "assets" / "seeded-icon-wta.svg").read_text()
    js = json.dumps({"D": data, "demo": demo or {}, "I": {"atp": icon(), "wta": wta_icon},
                     "at": datetime.now(timezone.utc).date().isoformat()}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return TEMPLATE.replace("/*FLAGS*/", fl).replace("__DATA__", js)


def code_page(widget_html=None, banner=""):
    """Page où le partenaire choisit son widget et copie le code. widget_html : aperçu intégré (fichier autonome, sans serveur)."""
    emb = json.dumps(widget_html, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "<\\!--") if widget_html else "null"
    return CODE_PAGE.replace("__ICON__", icon()).replace("__BANNER__", banner).replace("__PL__", json.dumps(PLAYERS, ensure_ascii=False, separators=(",", ":"))).replace("__EMB__", emb)


PLAYERS = {}


def build(circuits, site):
    if os.environ.get("SEEDED_WIDGET") != "1":
        return False
    d = Path(site) / "widget"
    d.mkdir(exist_ok=True)
    data = {c: payload(x) for c, x in circuits.items()}
    (d / "index.html").write_text(html(data), encoding="utf-8")
    PLAYERS.update({c: [[p[10], p[0]] for p in x["P"]] for c, x in data.items()})
    (d / "code").mkdir(exist_ok=True)
    (d / "code" / "index.html").write_text(code_page(), encoding="utf-8")
    print("Widget écrit :", d / "index.html")
    return True


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>Seeded widget</title>
<style>
*{box-sizing:border-box}html,body{margin:0;background:transparent}
.sw{--c:#1d3557;--bg:#fff;--ink:#222;--mu:#5a6472;--ln:#d5dbe3;--tr:#dfe5ee;--l2:#9fb0c6;background:var(--bg);color:var(--ink);border:1px solid var(--ln);border-top:4px solid var(--c);
 font:14px/1.4 Verdana,"DejaVu Sans",sans-serif;width:100%;max-width:420px;padding:12px 14px 10px}
.sw.wta{--c:#8a1c4a;--tr:#f3dfe8;--l2:#d9a3bb}
.sw.dark{--c:#8fb4e6;--bg:#1b212b;--ink:#eef2f7;--mu:#a9b4c2;--ln:#323b48;--tr:#323b48;--l2:#5b6b80}.sw.wta.dark{--c:#f0a3c4;--l2:#7d5567}
.hd{display:flex;flex-direction:column;margin-bottom:9px}.hd b{font-size:15px;color:var(--c)}.hd span{font-size:12px;color:var(--mu)}
.r{display:grid;grid-template-columns:minmax(0,1fr) 24% 46px;gap:8px;align-items:center;padding:4px 0}.r.t{grid-template-columns:14px minmax(0,1fr) auto 42px}
.n{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.k{color:var(--mu);font-size:12px}
.fl{display:inline-block;width:18px;height:13.5px;margin-right:7px;vertical-align:-1.5px;border-radius:2px;background:#e5e5e5 center/cover no-repeat}
.b{height:8px;background:var(--tr);border-radius:4px;overflow:hidden}.b i{display:block;height:100%;background:var(--c)}
.p{text-align:right;font-weight:bold;font-variant-numeric:tabular-nums;white-space:nowrap}
.v{text-align:right;font-size:12px;color:var(--mu);white-space:nowrap}.v.up{color:#2e7d32}.v.dn{color:#c62828}.dark .v.up{color:#7fd487}.dark .v.dn{color:#ff9a94}
.du{display:flex;justify-content:space-between;gap:10px}.du span:last-child{text-align:right}.du span:last-child .fl{margin:0 0 0 7px}.fv{font-weight:bold}.pp{font-size:19px;font-variant-numeric:tabular-nums}
.db{display:flex;height:10px;border-radius:5px;overflow:hidden;margin:9px 0 4px}.db i{display:block}.db .d{background:var(--c)}.db .l{background:var(--l2)}
.ft{display:flex;justify-content:space-between;align-items:center;border-top:1px solid var(--ln);margin-top:10px;padding-top:9px;font-size:12px;gap:8px}
.lg{display:flex;align-items:center;gap:6px}.lg svg{width:18px;height:18px}.ft a{color:var(--c);text-align:right}.nt a{color:inherit}.nt{font-size:11px;color:var(--mu);margin-top:5px}
/*FLAGS*/
</style></head><body><div id="w"></div>
<script>
const X = __DATA__, Q = new URLSearchParams(window.SEEDED_Q || location.search);
const W = {
  en: {title: 'Title chances', duel: 'Who would win?', rating: 'Seeded Rating', sub: 'Out of 100 · 30-day change', see: 'See it on Seeded', est: 'Seeded estimate · not betting advice', data: 'Data:',
       upd: 'updated ', won: () => 'Winner: ', none: 'Title chances are back with the next draw', s: {hard: 'Hard court', clay: 'Clay', grass: 'Grass', indoor: 'Indoor hard'}, bo: n => ', best of ' + n, bad: 'Player not found: '},
  fr: {title: 'Chances de titre', duel: 'Qui gagnerait ?', rating: 'Seeded Rating', sub: 'Note sur 100 · évolution sur 30 jours', see: 'Voir sur Seeded', est: 'Estimation Seeded · pas un conseil de pari', data: 'Données :',
       upd: 'mis à jour le ', won: C0 => C0 === 'wta' ? 'Gagnante : ' : 'Vainqueur : ', none: 'Les chances de titre reviennent au prochain tableau', s: {hard: 'Sur dur', clay: 'Sur terre battue', grass: 'Sur gazon', indoor: 'Sur dur en salle'}, bo: n => ', ' + n + ' sets', bad: 'Joueur introuvable : '}};
const L = Q.get('l') === 'fr' ? 'fr' : 'en', C = Q.get('c') === 'wta' ? 'wta' : 'atp', T = W[L], D = X.D[C], dark = Q.get('th') === 'dark';
document.documentElement.lang = L;
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const num = v => L === 'fr' ? v.toFixed(1).replace('.', ',') : v.toFixed(1);
const pc = v => { const s = v > 0 && v < 1 ? '< 1' : v > 99 && v < 100 ? '> 99' : String(Math.round(v)); return L === 'fr' ? s + ' %' : s.replace(' ', '') + '%'; };
const day = d => d ? new Date(d + 'T12:00:00Z').toLocaleDateString(L === 'fr' ? 'fr-FR' : 'en-GB', {day: 'numeric', month: 'short', timeZone: 'UTC'}) : '';
const fl = i => i ? `<span class="fl fl-${esc(i)}"></span>` : '';
const SITE = 'https://seeded-tennis.com/' + (L === 'fr' ? 'fr/' : '') + (C === 'wta' ? 'wta.html' : '');
function bo5(p) { let lo = 0, hi = 1, s; for (let k = 0; k < 40; k++) { s = (lo + hi) / 2; if (s * s * (3 - 2 * s) > p) hi = s; else lo = s; } return s * s * s * (10 - 15 * s + 6 * s * s); }
function chance(a, b, sf, bo) {                   // même calcul que « Qui gagne ? » sur le site
  const k = {hard: 4, clay: 5, grass: 6, indoor: 7}[sf];
  const p = 1 / (1 + Math.pow(10, -(((a[k] - b[k]) * 15 + a[8] - b[8]) * D.ps / Math.sqrt(1 + a[9] + b[9])) / 400));
  return bo === 5 ? bo5(p) : p;
}
function frame(k, sub, body, href) {
  return `<div class="sw ${C}${dark ? ' dark' : ''}"><div class="hd"><b>${k}</b><span>${sub}</span></div>${body}
<div class="ft"><span class="lg">${X.I[C]}<b>Seeded</b></span><a href="${esc(href)}" target="_blank" rel="noopener">${T.see} →</a></div>
<div class="nt">${T.est}<br>${T.data} <a href="https://tennismylife.org" target="_blank" rel="noopener">TennisMyLife</a>, <a href="https://matchstat.com" target="_blank" rel="noopener">Matchstat</a></div></div>`;
}
function rating(sub) {
  return frame(T.rating, sub || T.sub, D.P.slice(0, 5).map((p, i) => `<div class="r t"><span class="k">${i + 1}</span><span class="n">${fl(p[1])}${esc(p[0])}</span><span class="v ${p[3] > 0 ? 'up' : p[3] < 0 ? 'dn' : ''}">${p[3] ? (p[3] > 0 ? '▲ ' : '▼ ') + num(Math.abs(p[3])) : '='}</span><span class="p">${num(p[2])}</span></div>`).join(''), SITE + '#rating');
}
function title() {
  const s = Q.get('t'), t = s === 'demo' ? X.demo[C] : s ? D.T.find(x => x.s === s) : D.t === null ? null : D.T[D.t];
  if (!t) return rating(T.none);                  // jamais de cadre vide chez un partenaire
  const m = Math.max(...t.p.map(p => p[2])) || 1, name = esc(t.n[L === 'fr' ? 1 : 0]);
  if (t.c) return frame(T.title, name, `<div class="r"><span class="n">${T.won(C)}<b>${esc(t.c)}</b></span></div>`, SITE + '#tournament/' + t.s);
  return frame(T.title, name + ' · ' + (t.x ? t.x[L === 'fr' ? 1 : 0] : T.upd + day(t.u)), t.p.map(p => `<div class="r"><span class="n">${fl(p[1])}${esc(p[0])}</span><span class="b"><i style="width:${(100 * p[2] / m).toFixed(1)}%"></i></span><span class="p">${pc(p[2])}</span></div>`).join(''), SITE + '#tournament' + (t.s ? '/' + t.s : ''));
}
function duel() {
  const f = (s, d) => s ? D.P.find(p => p[10] === s) : D.P[d], qa = Q.get('a'), qb = Q.get('b'), a = f(qa, 0), b = f(qb, 1);
  if (!a || !b || a === b) return rating();       // joueur sorti du top 300 : on montre les notes à la place
  const sf = T.s[Q.get('s')] ? Q.get('s') : 'hard', bo = Q.get('bo') === '5' && C === 'atp' ? 5 : 3, p = chance(a, b, sf, bo), A = Math.round(100 * p), ga = p >= .5;
  return frame(T.duel, T.s[sf] + T.bo(bo), `<div class="du"><span class="${ga ? 'fv' : ''}">${fl(a[1])}${esc(a[0])}</span><span class="${ga ? '' : 'fv'}">${esc(b[0])}${fl(b[1])}</span></div>
<div class="db"><i class="${ga ? 'd' : 'l'}" style="width:${100 * p}%"></i><i class="${ga ? 'l' : 'd'}" style="width:${100 - 100 * p}%"></i></div>
<div class="du pp"><span class="${ga ? 'fv' : ''}">${pc(A)}</span><span class="${ga ? '' : 'fv'}">${pc(100 - A)}</span></div>`, SITE + '#predictor/' + a[10] + '/' + b[10]);
}
document.getElementById('w').innerHTML = ({title, duel, rating}[Q.get('f')] || title)();
</script></body></html>
"""


CODE_PAGE = r"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>Widget Seeded</title><style>
*{box-sizing:border-box}body{margin:0;background:#eef1f5;color:#222;font:15px/1.55 Verdana,"DejaVu Sans",sans-serif}
.bn{background:#ffe58a;font-weight:bold;font-size:13px;text-align:center;padding:7px 14px}
header{background:#1d3557;color:#fff}header div{max-width:980px;margin:0 auto;padding:12px 18px;display:flex;align-items:center;gap:10px}header svg{width:28px;height:28px}header b{font-size:18px;flex:1}
header button{background:none;border:1px solid #9fb0c6;color:#fff;font:13px Verdana,"DejaVu Sans",sans-serif;padding:6px 11px;cursor:pointer}
main{max-width:980px;margin:0 auto;padding:26px 18px 50px}h1{font-size:24px;line-height:1.3;margin:0 0 8px;color:#1d3557;text-wrap:balance}h2{font-size:16px;margin:0 0 12px;color:#1d3557}p{margin:0 0 14px;max-width:68ch}
.g{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,400px);gap:20px;align-items:start;margin:20px 0}.bx{background:#fff;border:1px solid #d5dbe3;padding:16px}.bx.dk{background:#12161d}.bx.dk h2{color:#eef2f7}
label{display:block;font-size:13px;color:#5a6472;margin-bottom:12px}select{display:block;width:100%;margin-top:4px;font:16px Verdana,"DejaVu Sans",sans-serif;padding:8px;border:1px solid #9fb0c6;background:#fff;color:#222;border-radius:0}
.two{display:grid;grid-template-columns:1fr 1fr;gap:0 12px}iframe{border:0;display:block;width:100%}
pre{background:#1d3557;color:#fff;padding:14px;font:13px/1.5 ui-monospace,Menlo,"DejaVu Sans Mono",monospace;white-space:pre-wrap;word-break:break-word;margin:0 0 12px}
.cp{background:#1d3557;color:#fff;border:0;font:bold 15px Verdana,"DejaVu Sans",sans-serif;padding:11px 18px;cursor:pointer}button:focus-visible,select:focus-visible{outline:3px solid #9fd36b;outline-offset:2px}
ul{margin:0;padding-left:20px}li{margin-bottom:6px}
@media(max-width:760px){.g{grid-template-columns:minmax(0,1fr)}main{padding:18px 12px 40px}h1{font-size:21px}}
</style></head><body>__BANNER__
<header><div>__ICON__<b>Seeded</b><button id="lg" type="button"></button></div></header>
<main><h1 data-i="h"></h1><p data-i="p"></p>
<div class="g"><div class="bx"><h2 data-i="s1"></h2>
<label><span data-i="f"></span><select id="f"></select></label>
<div class="two"><label><span data-i="c"></span><select id="c"><option value="atp">ATP</option><option value="wta">WTA</option></select></label>
<label><span data-i="th"></span><select id="th"></select></label></div>
<div id="du"><div class="two"><label><span data-i="a"></span><select id="a"></select></label><label><span data-i="b"></span><select id="b"></select></label>
<label><span data-i="s"></span><select id="s"></select></label><label id="lbo"><span data-i="bo"></span><select id="bo"><option>3</option><option>5</option></select></label></div></div>
<label style="margin:0"><span data-i="l"></span><select id="l"><option value="fr">Français</option><option value="en">English</option></select></label></div>
<div class="bx" id="pv"><h2 data-i="s2"></h2><iframe id="fr" title="Seeded"></iframe></div></div>
<div class="bx"><h2 data-i="s3"></h2><pre id="code"></pre><button class="cp" id="cp" type="button"></button></div>
<div class="bx" style="margin-top:20px"><h2 data-i="s4"></h2><ul id="ok"></ul></div></main>
<script>
const PL = __PL__, EMB = __EMB__, $ = i => document.getElementById(i);
const TX = {
  fr: {h: 'Ajoute les probabilités Seeded à ton site', p: "C'est gratuit et sans pub. Tu choisis ton widget, tu copies le code dans ton article, et les chiffres se mettent à jour tout seuls.", s1: '1. Choisis', s2: '2. Aperçu', s3: '3. Copie le code', s4: 'Bon à savoir',
       f: 'Format', c: 'Circuit', th: 'Couleur', a: 'Joueur 1', b: 'Joueur 2', s: 'Surface', bo: 'Sets', l: 'Langue du widget', cp: 'Copier le code', ok: 'Copié ✓', no: 'Sélectionne le code et copie-le', lg: 'English',
       F: {title: 'Chances de titre du tournoi en cours', duel: 'Qui gagnerait ? (un match au choix)', rating: 'Top 5 du Seeded Rating'}, TH: {light: 'Clair', dark: 'Sombre'}, S: {hard: 'Dur', clay: 'Terre battue', grass: 'Gazon', indoor: 'Dur en salle'},
       L: ['Le widget ne dépose aucun cookie et ne suit pas tes lecteurs.', "Entre deux tournois, « Chances de titre » affiche le top 5 du Seeded Rating : tu n'as jamais de cadre vide.", 'Merci de garder le logo Seeded, le lien et les crédits visibles.', 'Ce sont des estimations, pas des conseils de pari.']},
  en: {h: 'Add Seeded probabilities to your site', p: 'It is free, with no ads. Pick your widget, paste the code into your article, and the figures update on their own.', s1: '1. Choose', s2: '2. Preview', s3: '3. Copy the code', s4: 'Good to know',
       f: 'Format', c: 'Tour', th: 'Colour', a: 'Player 1', b: 'Player 2', s: 'Surface', bo: 'Best of', l: 'Widget language', cp: 'Copy the code', ok: 'Copied ✓', no: 'Select the code and copy it', lg: 'Français',
       F: {title: 'Title chances for the current tournament', duel: 'Who would win? (any match-up)', rating: 'Seeded Rating top 5'}, TH: {light: 'Light', dark: 'Dark'}, S: {hard: 'Hard', clay: 'Clay', grass: 'Grass', indoor: 'Indoor hard'},
       L: ['The widget sets no cookies and does not track your readers.', 'Between tournaments, “Title chances” shows the Seeded Rating top 5, so you never get an empty box.', 'Please keep the Seeded logo, the link and the credits visible.', 'These are estimates, not betting advice.']}};
let U = new URLSearchParams(location.search).get('l') === 'en' ? 'en' : 'fr';
const opt = (o, v) => Object.entries(o).map(([k, t]) => `<option value="${k}"${k === v ? ' selected' : ''}>${t}</option>`).join('');
function players() { for (const [id, i] of [['a', 0], ['b', 1]]) { $(id).innerHTML = PL[$('c').value].map(([s, n]) => `<option value="${s}">${n}</option>`).join(''); $(id).selectedIndex = i; } }
function text() { const t = TX[U]; document.documentElement.lang = U; document.querySelectorAll('[data-i]').forEach(e => e.textContent = t[e.dataset.i]);
  $('f').innerHTML = opt(t.F, $('f').value || 'title'); $('th').innerHTML = opt(t.TH, $('th').value || 'light'); $('s').innerHTML = opt(t.S, $('s').value || 'hard');
  $('lg').textContent = t.lg; $('cp').textContent = t.cp; $('ok').innerHTML = t.L.map(x => `<li>${x}</li>`).join(''); }
function draw() {
  const f = $('f').value, c = $('c').value, q = new URLSearchParams({f, c, l: $('l').value, th: $('th').value});
  $('du').style.display = f === 'duel' ? '' : 'none'; $('lbo').style.display = c === 'atp' ? '' : 'none';
  if (f === 'duel') { q.set('a', $('a').value); q.set('b', $('b').value); q.set('s', $('s').value); if (c === 'atp') q.set('bo', $('bo').value); }
  const h = f === 'duel' ? 260 : 305, fr = $('fr');
  $('pv').classList.toggle('dk', $('th').value === 'dark'); fr.style.height = h + 'px';
  const dq = new URLSearchParams(q); if (EMB && f === 'title') dq.set('t', 'demo');
  if (EMB) fr.srcdoc = EMB.replace('<script>', '<script>window.SEEDED_Q=' + JSON.stringify(dq.toString()) + ';</' + 'script><script>'); else fr.src = '../?' + q;
  $('code').textContent = `<iframe src="https://seeded-tennis.com/widget/?${q.toString().replace(/&/g, '&amp;')}" width="100%" height="${h}" style="border:0;max-width:420px" title="Seeded" loading="lazy"></iframe>`;
}
$('lg').onclick = () => { U = U === 'fr' ? 'en' : 'fr'; $('l').value = U; text(); draw(); };
$('c').onchange = () => { players(); draw(); };
['f', 'th', 'a', 'b', 's', 'bo', 'l'].forEach(i => $(i).onchange = draw);
$('cp').onclick = async () => { let ok = false; try { await navigator.clipboard.writeText($('code').textContent); ok = true; } catch (e) {
    const r = document.createRange(); r.selectNodeContents($('code')); const s = getSelection(); s.removeAllRanges(); s.addRange(r); try { ok = document.execCommand('copy'); } catch (e2) {} }
  $('cp').textContent = ok ? TX[U].ok : TX[U].no; setTimeout(() => $('cp').textContent = TX[U].cp, 2000); };
$('l').value = U; text(); players(); draw();
</script></body></html>"""
