"""
Génère le site Seeded (bilingue EN/FR) :
  site/index.html        -> la version publiée (face-à-face dans site/data/h2h.json et pages joueurs dans site/data/p/<id>.json, chargés à la demande)
  outputs/seeded-standalone.html -> version tout-en-un (un seul fichier, à ouvrir directement)
Tous les chiffres viennent des sorties du calcul (source de vérité) : outputs/facts.json, site_data.json…
"""
from pathlib import Path
from page_tournoi import CSS as T_CSS, JS as T_JS
import methodo, logo, shutil, legal, match_log

import json, html
from datetime import datetime, timezone
from paths import OUT, SITE, TOURNAMENTS, ROOT, STATE

SITE_URL = "seeded-tennis.com"   # point 12 : adresse du site (balises de référencement, plan du site)
FEEDBACK_FORM = "o9RgDP"        # formulaire Tally « Seeded — Feedback » (réponses : tally.so)
CONFIG = json.loads((TOURNAMENTS / "tournaments.json").read_text())
DRAWS_IDX = json.loads((OUT / "draws_index.json").read_text()) if (OUT / "draws_index.json").exists() else []   # point 17
facts_atp = json.loads((OUT / "facts.json").read_text())        # (point 16 : la Méthodologie WTA a désormais ses propres chiffres)


def _with_isos(txt):
    """8/12 : ajoute le drapeau (iso) de chaque joueur d'un tableau (démo comprise)."""
    d = json.loads(txt)
    for p in d.get("players", []):
        p["iso"] = flags.iso_player(p.get("ioc") or "") or ""
    return json.dumps(d, ensure_ascii=False)


def load_circuit(circ):
    """Données du site pour un circuit : 'atp' -> index.html, 'wta' -> wta.html (point 19)."""
    suf = "_wta" if circ == "wta" else ""
    feat = next(t for t in CONFIG if t.get("featured") and t.get("circuit", "atp") == circ)
    return (json.loads((OUT / f"site_data{suf}.json").read_text()), json.loads((OUT / f"facts{suf}.json").read_text()),
            _with_isos((OUT / f"{feat['slug']}_data.json").read_text()))        # écrit par tournoi.py


# Thème WTA « Framboise » (choix de Cyrus, 20/11) : chaque couleur du thème ATP a sa jumelle rose
WTA_THEME = {"#1d3557": "#8a1c4a", "#1d4f91": "#b0285f", "#eef2f7": "#fbeef3", "#d9e4f1": "#f6d6e3", "#9fb3cc": "#d9a3b9",
             "#9fd36b": "#f7a8c8", "#2c4a73": "#a8325f", "#dfe7f2": "#f7dce7", "#6f86a3": "#c993ab", "#d5dde8": "#efd0dc",
             "#c5ef93": "#fbd0e2", "#7fb34b": "#d9799f", "#7a8ea8": "#c993ab", "#c9d3df": "#efd0dc"}

HTML = r"""<!DOCTYPE html>
<html lang="__HL__"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
__SEO__
__FAV__
<style>
*{box-sizing:border-box}
body{font-family:Verdana,Arial,sans-serif;font-size:13px;color:#222;background:#fff;margin:0}
a{color:#1d4f91;text-decoration:none} a:hover{text-decoration:underline}
.top{background:#1d3557;color:#fff}
.topin{max-width:1180px;margin:0 auto;display:flex;align-items:center;gap:18px;padding:0 10px;height:40px}
.logo{font-weight:bold;font-size:17px;letter-spacing:1px;color:#fff;display:inline-flex;align-items:center;gap:7px;flex:0 0 auto}
.logo:hover{text-decoration:none;color:#fff} .logo:hover svg circle{fill:#c5ef93} .logo svg{width:22px;height:22px;display:block}
.logo i{font-style:normal;color:#9fd36b}
/* point 47 : le menu tient sur une ligne ; s'il manque de place, il défile au lieu de passer à la ligne */
.nav{display:flex;flex:0 1 auto;min-width:0;overflow-x:auto;white-space:nowrap;scrollbar-width:none} .nav::-webkit-scrollbar{display:none}
.nav a{color:#dfe7f2;padding:12px 7px;display:inline-block;font-size:12.5px;flex:0 0 auto}
@media(min-width:761px) and (max-width:1120px){.nav a{padding:12px 5px;font-size:12px} .topin{gap:10px}}
.nav a.on{background:#2c4a73;color:#fff;font-weight:bold}
.sp{flex:1}
.lang{font-size:11px;color:#6f86a3} .lang a{color:#9fb3cc;padding:2px 3px;cursor:pointer} .lang a.on{color:#fff;font-weight:bold}
.circ{display:inline-flex;border:1px solid #6f86a3;border-radius:3px;overflow:hidden;flex:0 0 auto}
.circ a{color:#dfe7f2;padding:3px 9px;font-size:11.5px;font-weight:bold;letter-spacing:.5px} .circ a:hover{text-decoration:none;background:#2c4a73}
.circ a.on{background:#fff;color:#1d3557}
.wnote{background:#fbeef3;border-left:4px solid #8a1c4a;padding:8px 12px;margin:0 0 12px;max-width:900px}
.plus{background:#9fd36b;color:#1d3557;font-weight:bold;padding:4px 9px;font-size:12px}
.sub{background:#eef2f7;border-bottom:1px solid #d5dde8}
.mvw{display:flex;gap:14px;flex-wrap:wrap} .mvw table{flex:1 1 240px;min-width:0}
.subin{max-width:1180px;margin:0 auto;padding:5px 10px;font-size:12px;color:#445}
.subin b{color:#1d3557}
.wrap{max-width:1180px;margin:0 auto;padding:10px}
.ad{background:repeating-linear-gradient(45deg,#f3f3f3,#f3f3f3 8px,#ececec 8px,#ececec 16px);border:1px dashed #bbb;color:#888;
    display:flex;align-items:center;justify-content:center;font-size:11px;letter-spacing:1px;margin:8px auto}
.lb{width:728px;height:90px} .mr{width:300px;height:250px}
h1{font-size:19px;margin:10px 0 2px} h2{font-size:14px;margin:0;padding:5px 8px;background:#e6e6e6;border:1px solid #ccc;border-bottom:none}
.meta{color:#666;font-size:12px;margin-bottom:8px}
.grid{display:grid;grid-template-columns:1fr 300px;gap:14px}
.box{margin-bottom:14px} .boxin{border:1px solid #ccc;padding:8px}
.dpk{display:block;color:#1d3557;font-weight:bold} .dpkb{border:1px solid #c9d3df;background:#f4f7fb;padding:7px 10px;margin:0 0 10px;font-size:14px;max-width:900px}
.okm{color:#2e7d32;font-weight:bold} .kom{color:#c62828;font-weight:bold}   /* 21/12 (Cyrus) : ✓ vert / ✗ rouge partout */
.um-box{border:1px solid #ccc;margin:0 0 14px;background:#fff;max-width:900px}
.um-g{display:flex;gap:8px;align-items:center;flex-wrap:wrap;background:#eef2f7;border-bottom:1px solid #ccc;padding:7px 10px;font-size:14px}
.um-g b{color:#1d3557} .um-gm{color:#666;font-size:12px} .um-gl{margin-left:auto;font-size:12.5px}
.um{display:grid;grid-template-columns:64px minmax(0,1fr) 46px 110px 46px minmax(0,1fr);column-gap:8px;align-items:center;padding:7px 10px;border-top:1px solid #eee;font-size:13.5px}
.um:nth-child(2){border-top:0} .um:nth-child(odd){background:#fafbfc}
.um-rd{font-size:11.5px;color:#777} .um-nm{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;text-align:right} .um-nb{text-align:left}
.um-nm.fav,.um-pa.fav,.um-pb.fav{font-weight:bold} .um-pa{text-align:right} .um-pb{text-align:left} .um-pa,.um-pb{white-space:nowrap;color:#444} .um-pa.fav,.um-pb.fav{color:#1d3557}
.um-b{display:flex;height:6px;border-radius:3px;overflow:hidden;background:#c9d3df} .um-b div{background:#1d3557}
.um-x{grid-column:2/-1;font-size:11.5px;color:#666;text-align:center;margin-top:2px} .um-x a{white-space:nowrap}
.um-r{display:inline-flex;align-items:center;justify-content:center;width:16px;height:16px;border-radius:3px;text-align:center;color:#fff;font-style:normal;font-weight:bold;font-size:11px;margin-right:4px;vertical-align:-3px}
.um-r.ok{background:#2e7d32} .um-r.ko{background:#c62828} .um-r.na{background:#9e9e9e} .um-nm.win{font-weight:bold;color:#111} .um-past .um-nm.fav{font-weight:normal}
.um-past.ret{color:#888} .um-past.ret .um-b{opacity:.45}
.um-days{max-width:900px;margin:8px 0 4px} .um-nav{display:flex;align-items:center;justify-content:space-between;gap:8px;border:1px solid #c9d3df;background:#f4f7fb;padding:6px}
.um-arr{border:1px solid #1d3557;background:#fff;color:#1d3557;width:42px;height:36px;font-size:22px;line-height:1;border-radius:3px;cursor:pointer;flex:none}
.um-arr:disabled{border-color:#ccc;color:#ccc;cursor:default} .um-day{text-align:center;font-weight:bold;color:#1d3557;font-size:15px} .um-day small{display:block;font-weight:normal;color:#666;font-size:12px;margin-top:1px} .um-sum{max-width:900px;border:1px solid #c9d3df;background:#f4f7fb;padding:8px 10px;margin:4px 0 12px;font-size:14px}
.um-sum .okm{color:#2e7d32;font-weight:bold}
@media(max-width:760px){
 .um{grid-template-columns:minmax(0,1fr) auto;grid-template-areas:"rd rd" "a pa" "b pb" "bar bar" "x x";row-gap:2px;padding:8px 10px}
 .um-rd{grid-area:rd} .um-nm{grid-area:a;text-align:left} .um-nb{grid-area:b} .um-pa{grid-area:pa;text-align:right} .um-pb{grid-area:pb;text-align:right}
 .um-b{grid-area:bar;margin-top:3px} .um-x{grid-area:x;text-align:left}
}
.note{background:#f4f4f4;border:1px solid #ddd;padding:6px 8px;margin:8px 0;font-size:12px;line-height:1.5}
table{border-collapse:collapse;width:100%}
th{background:#f0f0f0;border:1px solid #ccc;padding:4px 5px;white-space:nowrap;font-size:12px}
td{border:1px solid #ddd;padding:3px 5px;white-space:nowrap}
td.n{text-align:right;font-variant-numeric:tabular-nums} td.b{font-weight:bold;background:#eef5e6}
tr:nth-child(even) td{background-color:#fafafa} tr:nth-child(even) td.b{background:#e6f0dc}
.up{color:#1a7f1a;font-weight:bold} .down{color:#c0392b;font-weight:bold} .z{color:#aaa}
.mv{font-size:11px;margin-left:5px;font-weight:bold;white-space:nowrap} td.rkn{padding-right:1px;border-right:none !important} td.mvc{border-left:none !important;padding-left:0;padding-right:6px;text-align:left;width:1%;white-space:nowrap} td.mvc .mv{margin-left:3px} .mv.z{font-weight:normal} .mv.nw{color:#888;font-weight:normal;font-style:italic}
.tag{font-size:10px;color:#a65e00;background:#fff3df;border:1px solid #f0d2a0;padding:0 4px;margin-left:4px}
.lock{color:#999;background:#f7f7f7!important;text-align:center}
.btn{font:inherit;font-size:12px;padding:4px 10px;border:1px solid #bbb;background:#f6f6f6;cursor:pointer;margin-right:3px}
.btn.on{background:#d9e4f1;border-color:#1d3557;font-weight:bold}
.fl-big,h1 .fl{width:24px;height:18px;vertical-align:-2px;margin-right:8px}
__FLAGS_CSS__
.lag{display:inline-block;margin-left:6px;background:#fff3cd;color:#6b4e00;border:1px solid #e8c766;border-radius:4px;padding:1px 7px;font-size:12px}
.lag a{color:#6b4e00;text-decoration:underline}
.rviews{margin:8px 0 2px;display:flex;flex-wrap:wrap;gap:0}
.rviews .btn{font-size:13px;padding:5px 12px;border-radius:0;margin:0 -1px 0 0}
.rviews .btn:first-child{border-radius:4px 0 0 4px}.rviews .btn:last-child{border-radius:0 4px 4px 0}

.hero{display:flex;gap:14px;align-items:stretch;margin-bottom:14px}
.card{flex:1;border:1px solid #ccc;padding:10px;background:#fbfcfe}
.card .k{font-size:11px;color:#777;text-transform:uppercase;letter-spacing:.5px}
.card .v{font-size:22px;font-weight:bold;color:#1d3557;margin:3px 0}
.big{font-size:40px;font-weight:bold;color:#1d3557;line-height:1}
table.fiche{width:100%} table.fiche td{border:0;padding:3px 6px 3px 0;vertical-align:top;white-space:normal !important} table.fiche td:first-child{color:#666;white-space:nowrap !important;width:1%} table.fiche tr{border-bottom:1px solid #f0f0f0}
.c3r{display:flex;flex-direction:column} .c3d{margin-top:auto;padding-top:8px;display:flex;justify-content:center;gap:2px} .c3d button{width:22px;height:22px;border:0;background:none;padding:0;cursor:pointer;display:flex;align-items:center;justify-content:center} .c3d span{width:8px;height:8px;border-radius:50%;background:#c5cdd8;display:block} .c3d button[aria-selected=true] span{background:#1d3557} .c3bar{flex:1;height:7px;background:#dfe5ee;border-radius:4px;overflow:hidden;display:flex} .c3bar>div{background:#1d3557;height:100%}
.uo{display:flex;gap:7px;align-items:flex-start;margin:3px 0} .uo>span{font-size:14px;line-height:22px} .uo b{font-size:16px}
.na-row{margin:0 0 6px} .na-row select{max-width:46%} .na-teams{display:flex;gap:10px;margin:6px 0} .na-teams>div{flex:1;border:1px solid #ddd;padding:6px 8px;font-size:13px}
.na-teams select{width:100%;margin:2px 0;font-size:12px} .na-tie{border-top:1px solid #eee;padding:6px 0} .na-tie:first-child{border-top:0}
.na-nx{cursor:pointer} .na-nx:hover{background:#f6f9fc} .na-nx.off{cursor:default} .na-nx.off:hover{background:none}
.na-nxr{display:flex;justify-content:space-between;gap:8px;align-items:baseline} .na-nxr .p{font-size:12px;color:#555;white-space:nowrap}
.na-nxb{display:flex;height:6px;border-radius:3px;overflow:hidden;background:#c9d3df;margin-top:4px} .na-nxb div{background:#1d3557}
.na-nxx{font-size:12.5px;margin:3px 0} .na-r2h{font-weight:bold;font-size:13.5px;margin:4px 0 2px;color:#1d3557} .na-r2{font-size:12.5px;padding:4px 0}
.pbar{display:flex;height:34px;border:1px solid #999;margin:10px 0;font-weight:bold;color:#fff}
.pbar div{display:flex;align-items:center;padding:0 8px;white-space:nowrap;overflow:hidden}
select,input{font:inherit;padding:4px 6px;border:1px solid #bbb}
.nl input{width:100%;margin:6px 0} .nl button{width:100%;font:inherit;font-weight:bold;background:#1d3557;color:#fff;border:none;padding:6px;cursor:pointer}
.foot{border-top:3px solid #1d3557;margin-top:20px;padding:10px 0;color:#777;font-size:11px;line-height:1.7}
.mock{position:fixed;bottom:8px;right:8px;background:#fff3df;border:1px solid #f0d2a0;color:#a65e00;font-size:11px;padding:4px 8px}
.page{display:none}
.fb-btn{position:fixed;right:14px;bottom:14px;z-index:50;font:inherit;font-size:13px;font-weight:bold;background:#1d3557;color:#fff;border:0;border-left:4px solid #9fd36b;
  padding:9px 15px;cursor:pointer;box-shadow:0 3px 12px rgba(29,53,87,.35)} .fb-btn:hover{background:#264673}
/* une seule fois, à la 1re visite : le bouton « Ton avis » attire l'œil deux fois puis reste calme */
@keyframes fbHey{0%,100%{transform:translateY(0)}30%{transform:translateY(-6px)}60%{transform:translateY(0)}80%{transform:translateY(-3px)}}
.fb-btn.hey{animation:fbHey 1.1s ease-in-out 2}
.fb-panel{position:fixed;right:14px;bottom:52px;z-index:51;width:380px;max-width:calc(100vw - 28px);height:560px;max-height:calc(100vh - 80px);
  background:#fff;border:1px solid #1d3557;box-shadow:0 4px 18px rgba(0,0,0,.18);display:none;flex-direction:column}
.fb-panel.on{display:flex} .fb-head{background:#1d3557;color:#fff;padding:6px 10px;font-weight:bold;display:flex;justify-content:space-between;align-items:center}
.fb-head button{background:none;border:none;color:#fff;font-size:18px;cursor:pointer;line-height:1}
.fb-panel iframe{flex:1;border:0;width:100%} .fb-alt{font-size:11px;color:#777;padding:5px 10px;border-top:1px solid #eee}
a.pl{color:#1d3557}
.mkt{margin-top:8px;font-size:12.5px} .mkt b{color:#1d3557}
.arc-t{border:1px solid #d5dde8;padding:6px 8px;margin:0 0 10px} .arc-t h3{margin:0 0 4px;font-size:14px} .arc-t p{margin:2px 0 6px}
.btn.shb{background:#1d3557;color:#fff;border-color:#1d3557;font-weight:bold}
.sh-ov{position:fixed;inset:0;background:rgba(0,0,0,.55);z-index:60;display:none;align-items:center;justify-content:center;padding:10px}
.sh-ov.on{display:flex} .sh-box{background:#fff;width:440px;max-width:100%;max-height:100%;display:flex;flex-direction:column}
.sh-in{padding:10px;overflow:auto;text-align:center} #sh-img{width:100%;max-width:380px;border:1px solid #d5dde8;display:block;margin:0 auto 8px}
.sh-act .btn{margin:3px}
.ct-m{border:1px solid #d5dde8;padding:8px 10px;margin-bottom:8px} .ct-n{display:flex;justify-content:space-between;gap:8px;font-weight:bold;color:#1d3557}
.ct-n .pc{font-size:18px} .ct-pk{display:flex;gap:8px;margin:6px 0 4px} .ct-pk button{flex:1;font:inherit;font-weight:bold;color:#1d3557;background:#fff;border:1px solid #9fb3cc;padding:8px 6px;cursor:pointer;text-align:center}
.ct-pk button small{display:block;font-weight:normal;font-size:11px;color:#6f86a3} .ct-pk button.on{background:#1d3557;color:#fff;border-color:#1d3557} .ct-pk button.on small{color:#dfe7f2}
.ct-f{display:flex;justify-content:space-between;flex-wrap:wrap;gap:4px;font-size:11px;color:#6f86a3}
.ct-bar{position:relative;height:8px;background:#9fb3cc;margin:8px 0 4px} .ct-bar .f{position:absolute;left:0;top:0;bottom:0;background:#1d3557}
.ct-bar .sd{position:absolute;top:-6px;bottom:-6px;width:3px;background:#9fd36b;margin-left:-1px}
.ct-sc{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px} .ct-sc div{flex:1;min-width:110px;border:1px solid #d5dde8;padding:6px;text-align:center}
.ct-sc b{display:block;font-size:22px;color:#1d3557} .ct-sc .me{background:#1d3557;color:#fff} .ct-sc .me b{color:#fff}
.um-sec{font-size:16px;font-weight:bold;color:#1d3557;margin:16px 0 6px;padding:5px 8px;background:#eef1f5;border-bottom:2px solid #1d3557;max-width:884px} .um-sec span{font-weight:normal;font-size:12px;color:#666} .um-tabs{margin:0 0 6px}
.ct-tabs{display:flex;flex-wrap:wrap;gap:4px;margin:0 0 8px} .ct-tabs button{font:inherit;font-size:13px;border:1px solid #b7c4d6;background:#fff;color:#1d3557;padding:3px 9px;border-radius:12px;cursor:pointer} .ct-tabs button.on{background:#1d3557;color:#fff;border-color:#1d3557}
.lg-row{display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;border-bottom:1px solid #e3e8ef;padding:6px 0} .lg-row:last-of-type{border-bottom:0} .lg-code{font-family:monospace;font-size:14px;letter-spacing:1px;background:#eef2f7;padding:1px 6px;border-radius:3px}
.lg-f{display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin-top:8px} .lg-f input[type=text]{font:inherit;padding:4px 6px;width:170px} .lg-inv{border:2px solid #1d3557;background:#eef2f7;padding:10px;margin-bottom:12px}
.ct-lead tr.bot td{background:#f3f9ec;font-weight:bold} .ct-lead tr.me td{background:#eef2f7;font-weight:bold} .ct-lead a{cursor:pointer}
.ct-ok{color:#1a7f37} .ct-err{color:#c0392b}
.calfav{font-size:12px;color:#555;margin-top:2px;white-space:normal}
/* point 17 : tableaux disponibles (liste en haut de la page Tableaux, lien depuis le Calendrier) */
.dsel{max-width:1180px;margin:0 auto;padding:10px 10px 0} .dsel h3{margin:0 0 6px;font-size:13px;color:#1d3557}
.dgr{margin-bottom:8px} .dgr>.k{font-size:11px;font-weight:bold;color:#6f86a3;text-transform:uppercase;letter-spacing:.5px;margin:0 0 4px}
.dch{display:flex;gap:6px;overflow-x:auto;padding-bottom:4px;scrollbar-width:thin}
.dc{flex:0 0 auto;display:block;border:1px solid #d5dde8;background:#fff;padding:6px 9px;min-width:150px;max-width:290px;color:#222;white-space:nowrap}
.dc:hover{text-decoration:none;border-color:#9fb3cc;background:#eef2f7} .dc.on{border:2px solid #1d3557;padding:5px 8px;background:#eef2f7}
.dc b{color:#1d3557} .dc .ct{font-size:10px;padding:0 4px;margin-left:4px;vertical-align:1px} .dc small{display:block;color:#666;font-size:11px;margin-top:2px;overflow:hidden;text-overflow:ellipsis}
.dlk{font-size:11px;margin-left:6px;white-space:nowrap}
.dpr{display:flex;align-items:center;gap:6px;overflow-x:auto;padding:2px 0 8px;scrollbar-width:thin}
.dpk-l{flex:0 0 auto;font-size:10.5px;font-weight:bold;color:#6f86a3;text-transform:uppercase;letter-spacing:.5px;margin:0 2px 0 6px} .dpk-l:first-child{margin-left:0}
.dp{flex:0 0 auto;display:inline-flex;align-items:center;gap:5px;border:1px solid #c9d2de;background:#fff;color:#1d3557;padding:5px 11px;border-radius:999px;font-size:12.5px;white-space:nowrap}
.dp:hover{text-decoration:none;background:#eef2f7;border-color:#9fb3cc} .dp.on{background:#1d3557;border-color:#1d3557;color:#fff;font-weight:bold}
.dp.live::before{content:'';width:6px;height:6px;border-radius:50%;background:#2e9e44;flex:0 0 auto} .dp.on.live::before{background:#7ee08f}
.dp.done{color:#555}
.dpf{flex:0 0 auto;font:inherit;font-size:12px;border:1px dashed #b5c2d3;background:#f6f8fb;color:#1d3557;padding:5px 11px;border-radius:999px;cursor:pointer;margin-left:6px;white-space:nowrap} .dpf.on{border-style:solid} a.dpf:hover{text-decoration:none;background:#eef2f7}
/* 18/12 (point 12b) : page Tournois passés */
#p-past{max-width:1180px;margin:0 auto} .ps-f{display:flex;gap:8px;flex-wrap:wrap;margin:10px 0 6px}
.ps-f select,.ps-f input{font:inherit;font-size:13px;padding:5px 8px;border:1px solid #c9d2de;background:#fff;color:#1d3557}
.ps-f input{flex:1;min-width:180px;max-width:340px} .ps-f select{font-weight:bold}
#p-past .dpr button.dp{font:inherit;font-size:12.5px;cursor:pointer}
.ps-wk{font-size:11px;font-weight:bold;color:#6f86a3;text-transform:uppercase;letter-spacing:.5px;margin:14px 0 4px}
.ps-t{width:100%;border-collapse:collapse;font-size:12.5px} .ps-t th{text-align:left;font-size:11px;color:#666;font-weight:normal;padding:2px 6px;border-bottom:1px solid #ddd}
.ps-t{table-layout:fixed} .ps-t th:nth-child(1){width:27%} .ps-t th:nth-child(2){width:10%} .ps-t th:nth-child(3),.ps-t th:nth-child(4){width:19%} .ps-t td.ps-fv{white-space:normal}
.ps-t td{padding:6px;border-bottom:1px solid #eee;vertical-align:middle;overflow:hidden;text-overflow:ellipsis;white-space:nowrap} @media (hover:hover){.ps-t tr:hover td{background:#f6f8fb}}
.ps-t .ps-nm a{font-weight:bold;color:#1d3557} .ps-t .ct{font-size:10px;padding:0 4px;margin-left:5px;vertical-align:1px} .ps-t .sf{font-size:10px}
.ps-t .ps-sc{color:#555;white-space:nowrap} .ps-new{font-size:10px;color:#2e7d32;border:1px solid #9ccf9f;padding:0 4px;margin-left:4px}
@media (max-width:760px){.ps-t thead{display:none} .ps-t,.ps-t tbody,.ps-t tr,.ps-t td{display:block;width:100%}
 .ps-t tr{border:1px solid #d5dde8;margin:0 0 8px;padding:6px 8px;background:#fff} .ps-t td{border:none;padding:2px 0}
 .ps-t td[data-k]::before{content:attr(data-k) ' : ';color:#888;font-size:11.5px} .ps-t td.ps-nm{font-size:14px;padding-bottom:4px}}
.fb-idea{display:block;background:#fff8e1;border-bottom:1px solid #eadfb8;padding:7px 12px;font-size:13px;color:#1d3557}
/* point 9 : tableau complet d'un tournoi passé */
.pd-h{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;margin:4px 0 2px} .pd-h h1{margin:0;font-size:20px;color:#1d3557}
.pd-ch{background:#eef2f7;border-left:4px solid #1d3557;padding:8px 12px;margin:10px 0;font-size:13px}
.pd-g{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:8px}
#pd-app tr.pdq td{background:#e3f1d6} #pd-app .st-l.lose a{color:#8a99ad} #pd-app .st-vbar{margin:12px 0 8px} #pd-app .st-rd{width:275px}
@media (max-width:760px){#pd-app .st-rd{width:225px}}
.pd-path td{padding:3px 8px 3px 0} .pd-path td:first-child,.pd-path td:has(.pd-res){width:1%;white-space:nowrap;padding-right:14px} .pd-res{display:inline-block;min-width:62px;text-align:center;padding:1px 8px;border-radius:3px;font-size:12px;font-weight:bold} .pd-res.v{color:#1a7f37;background:#e3f1e6} .pd-res.d{color:#c0392b;background:#f8e4e2}
.ok{color:#1a7f37;font-weight:bold} .ko{color:#c0392b;font-weight:bold}
.tag.dis{background:#fde2c4;color:#8a4b00;border-color:#f0c08a} .tag.demo{background:#c0392b;color:#fff;border-color:#c0392b}
tr.click{cursor:pointer} tr.click:hover td{background:#eef4fb!important}
.sf{display:inline-block;color:#fff;font-size:10.5px;padding:1px 6px;border-radius:2px;white-space:nowrap} .sf:hover{text-decoration:none;opacity:.85}
.sf.H{background:#2f6db5} .sf.IH{background:#4a5f7a} .sf.CL{background:#c4622d} .sf.G{background:#3f8f2f}
.ct{font-size:10.5px;font-weight:bold;padding:1px 5px;border:1px solid #bbb;background:#f6f6f6;white-space:nowrap}
.ct.G{background:#1d3557;color:#fff;border-color:#1d3557} .ct.M{background:#e6dcf5;border-color:#b9a3dc;color:#4b2a7a} .ct.c5{background:#d9e4f1;border-color:#9fb3cc;color:#1d3557} .ct.c2{background:#eef0f2;border-color:#c9ced4;color:#444} .ct.T,a.ct.T{background:#b3261e;border-color:#b3261e;color:#fff} .ct.O{background:#f6dc8a;border-color:#d9b84a;color:#5c4300} .ct.F{background:#9fd36b;border-color:#7fb34b;color:#1d3557} .ct.C{background:#fff;color:#777;border-color:#ddd;font-weight:normal}
tr.mo td{background:#eef2f7!important;font-weight:bold;color:#1d3557;font-size:12px}
tr.nx td,tr.hl td{background:#fffbe6!important} td.tbc{color:#999} a.pl:hover{color:#1d4f91;text-decoration:underline}
.ql{color:inherit;text-decoration:underline dotted #9aa8bb;text-underline-offset:3px} .ql:hover{color:#1d4f91;text-decoration:underline solid}
a.ct{color:inherit;text-decoration:none} a.ct:hover{text-decoration:underline} a.ct.G:hover,a.ct.G{color:#fff} .card a.v,.card a.ql{color:inherit}
.plnav{display:flex;align-items:center;gap:8px;margin-top:6px;font-size:12px} .plnav input{width:240px}
td.sp{padding:1px 4px;text-align:center}
.tw{overflow-x:auto;-webkit-overflow-scrolling:touch;max-width:100%} svg{max-width:100%} #pl-chart{height:auto}
.grid>div,.cmp>div,.box,.boxin,.page{min-width:0} .cmp .boxin{overflow-x:auto}
/* ---------------- téléphone ---------------- */
@media (max-width:760px){
  body{font-size:12.5px}
  .topin{flex-wrap:wrap;height:auto;padding:6px 8px 0;gap:6px 10px}
  .nav{order:3;width:100%;display:flex;overflow-x:auto;white-space:nowrap;scrollbar-width:none;-webkit-overflow-scrolling:touch}
  .nav::-webkit-scrollbar{display:none} .nav a{padding:9px 9px;flex:0 0 auto}
  .subin{font-size:11px;padding:4px 8px} .wrap{padding:8px}
  .ad.lb{width:100%;height:50px;margin:6px 0 10px;font-size:0} .ad.lb::after{content:'320×50';font-size:11px} .ad.mr{width:100%;max-width:300px;height:250px;margin:10px auto}
  .grid{grid-template-columns:1fr!important;gap:0} .cmp{grid-template-columns:1fr!important;gap:0}
  .hero{flex-wrap:wrap;gap:8px} .card{flex:1 1 calc(50% - 8px);min-width:150px;padding:8px}
  .big{font-size:32px} .card .v{font-size:19px} h1{font-size:17px}
  th,td{padding:3px 4px} th{font-size:11.5px}
  .btn{margin-bottom:4px;padding:5px 9px}
  #rq,#pq{width:100%!important;margin:6px 0 0!important}
  .plnav{flex-wrap:wrap} .plnav #pq{order:-1} .plnav .sp{display:none} #pl-next{margin-left:auto}
  #pa,#pb,#ps,#pbo{width:100%;margin:2px 0} .pbar div{font-size:12px;padding:0 5px}
  .fb-btn{right:8px;bottom:8px;font-size:12.5px;padding:8px 12px}
  .fb-panel{right:6px;left:6px;width:auto;bottom:44px;height:75vh}
  .note{font-size:12px} .boxin{overflow-x:auto;-webkit-overflow-scrolling:touch}
  .nav{margin:0;padding:0;width:100%}
} td.sp svg{display:block;margin:auto}
__M_CSS__
.cmp{display:grid;grid-template-columns:1fr 1.3fr 1fr;gap:14px;margin-top:14px}
.cmp .big{font-size:34px} .cmp .kv{display:flex;justify-content:space-between;padding:3px 0;border-bottom:1px solid #eee}
.cmp .kv b{font-variant-numeric:tabular-nums}
.sq{display:inline-block;width:20px;height:20px;line-height:20px;text-align:center;color:#fff;font-size:11px;font-weight:bold;margin:1px;cursor:default}
.sq.W{background:#3f8f2f} .sq.L{background:#c0392b}
.h2hbig{text-align:center;font-size:15px;margin:4px 0 8px} .h2hbig b{font-size:30px;color:#1d3557;margin:0 8px;vertical-align:middle}
.h2hsub{text-align:center;color:#555;margin-bottom:8px;font-size:12px}
td.wa{font-weight:bold;color:#1d3557}
__TCSS__
</style></head><body>
<div class="top"><div class="topin">
  <a class="logo" href="#home" data-i-title="nav_home">__LOGO__<span>SEED<i>ED</i></span></a>
  <span class="nav">
    <a href="#tournament" data-i="nav_draws"></a><a href="#matches" data-i="nav_matches"></a><a href="#calendar" data-i="nav_cal"></a><a href="#rating" data-i="nav_rating"></a>
    <a href="#player" data-i="nav_players"></a><a href="#predictor" data-i="nav_predictor"></a><a href="#contest" data-i="nav_contest"></a><a href="#record" data-i="nav_record"></a>
  </span>
  <span class="sp"></span>
  <span class="circ"><a href="index.html" data-circ="atp">ATP</a><a href="wta.html" data-circ="wta">WTA</a></span>
  <span class="lang"><a data-lang="en">EN</a> | <a data-lang="fr">FR</a></span>
  <span class="plus">Seeded+</span>
</div></div>
<div class="sub"><div class="subin"><span data-i="sub"></span> <span id="dd"></span></div></div>

<div class="wrap">
<div class="ad lb" data-i="ad_lb"></div>

<!-- ================= HOME ================= -->
<div class="page" id="p-home">
  <div class="hero">
    <div class="card"><div class="k" data-i="c1k"></div><div class="v" id="h1"></div><div id="h1s"></div></div>
    <div class="card"><div class="k" data-i="c2k"></div><div class="v" id="c2v"></div><div data-i="c2s"></div></div>
    <div class="card c3r" id="c3card"><div class="k" id="c3k"></div><div id="c3b"></div><div class="c3d" id="c3d"></div></div>
    <div class="card"><div class="k" data-i="c4k"></div><div id="h4"></div></div>
  </div>
  <div class="grid"><div>
    <div class="box"><h2><a class="ql" href="#tournament" id="ao-t" data-i="ao_mini_t"></a></h2><div class="boxin">
      <table id="ao-mini"></table>
      <div style="margin-top:6px"><a href="#tournament" id="ao-more" data-i="ao_more"></a></div></div></div>
    <div class="box"><h2><a class="ql" href="#rating" data-i="top10_t"></a></h2><div class="boxin"><table id="r-mini"></table>
      <div style="margin-top:6px"><a href="#rating" data-i="rank_more"></a></div></div></div>
    <div class="box"><h2><a class="ql" href="#rating" data-i="movers_t"></a></h2><div class="boxin" id="movers"></div></div>
  </div><div>
    <div class="ad mr" style="margin-top:0" data-i="ad_mr"></div>
    <div class="box"><h2 data-i="home_next_t"></h2><div class="boxin"><table id="home-next"></table>
      <div style="margin-top:6px"><a href="#calendar" data-i="cal_more"></a></div></div></div>
    <div class="box"><h2 data-i="nl_t"></h2><div class="boxin nl"><span data-i="nl_txt"></span>
      <input placeholder="your@email.com"><button data-i="nl_btn"></button></div></div>
    <div class="box"><h2>Seeded+</h2><div class="boxin" style="line-height:1.6" data-i="plus_txt"></div></div>
    <div class="box"><h2 data-i="nav_predictor"></h2><div class="boxin" data-i="pred_teaser"></div></div>
  </div></div>
</div>

<!-- ================= MATCHS À VENIR (point 9) ================= -->
<div class="page" id="p-matches">
  <h1 data-i="um_t"></h1><div class="meta" id="um-meta"></div>
  <div id="um-d" class="um-days"></div><div id="um-f" style="margin:6px 0"></div><div id="um-sum"></div><div id="um-list"></div>
</div>

<!-- ================= RATING ================= -->
<div class="page" id="p-rating">
  <h1 data-i="rating_t"></h1><div class="meta" data-i="rating_meta" id="r-meta"></div>
  <div class="rviews"><button class="btn on" data-v="gen" data-i="v_gen"></button><button class="btn" data-v="sv" data-i="v_sv"></button><button class="btn" data-v="rt" data-i="v_rt"></button></div>
  <div style="margin:6px 0"><button class="btn on" data-s="note" data-i="all_surf"></button><button class="btn" data-s="hard" data-i="hard"></button>
  <button class="btn" data-s="clay" data-i="clay"></button><button class="btn" data-s="grass" data-i="grass"></button><button class="btn" data-s="indoor" data-i="indoor"></button>
  <input id="rq" style="margin-left:10px"> <span class="meta" id="r-sflinks" style="margin-left:10px"></span></div>
  <div class="meta" id="r-skn" style="display:none"></div>
  <table id="r-full"></table>
</div>

<!-- ================= TOURNAMENT (page tournoi complète + What if) ================= -->
<div class="page" id="p-tournament"><div id="dsel" class="dsel"></div><div id="dpk"></div><div id="tour-app"></div></div>

<!-- ================= PLAYER (une page par joueur du top 300 : #player/<nom>) ================= -->
<div class="page" id="p-player">
  <div class="plnav"><span id="pl-prev"></span><span class="sp"></span>
    <input id="pq" list="pl-list" autocomplete="off"><datalist id="pl-list"></datalist><span class="sp"></span><span id="pl-next"></span></div>
  <div style="margin:6px 0 10px"><h1 id="pl-name" style="margin:0"></h1><div class="meta" id="pl-meta" style="margin:2px 0 0"></div></div>
  <div class="hero">
    <div class="card"><div class="k">Seeded Rating</div><div class="big" id="pl-note"></div><div id="pl-rank" style="margin-top:4px"></div></div>
    <div class="card"><div class="k" data-i="atp_rk"></div><div class="v" id="pl-atp"></div><div id="pl-gap"></div></div>
    <div class="card"><div class="k" data-i="by_surf"></div><table id="pl-surf" style="margin-top:4px"></table></div>
    <div class="card"><div class="k" data-i="sk_t"></div><table id="pl-sk" style="margin-top:4px"></table><div class="meta" id="pl-skn" style="margin:4px 0 0;font-size:11px"></div></div>
    <div class="card"><div class="k" data-i="pl_12m"></div><div class="v" id="pl-wl"></div><div id="pl-wls"></div></div>
  </div>
  <div class="grid"><div>
    <div class="box"><h2 data-i="chart_t"></h2><div class="boxin"><svg id="pl-chart" width="100%" height="190" viewBox="0 0 820 190"></svg></div></div>
    <div class="box"><h2 data-i="recent_t"></h2><div class="boxin"><table id="pl-recent"></table>
      <div class="meta" style="margin-top:6px" data-i="recent_note"></div></div></div>
    <div class="box" id="pl-pal-box"><h2 data-i="pal_t"></h2><div class="boxin"><div class="meta" id="pl-pal-sum" style="margin:0 0 8px;font-size:13px;color:#333"></div>
      <div id="pl-pal-tabs" class="ct-tabs"></div><table id="pl-pal"></table><div id="pl-pal-more" style="margin-top:6px"></div>
      <div class="meta" id="pl-pal-note" style="margin-top:6px"></div></div></div>
  </div><div>
    <div class="box"><div class="boxin" style="text-align:center"><a id="pl-cmp" class="btn" style="display:inline-block"></a> <button class="btn shb" data-share="player" data-i="sh_btn"></button></div></div>
    <div class="box" id="pl-fiche-box"><h2 data-i="fi_t"></h2><div class="boxin"><table id="pl-fiche" class="fiche"></table><div class="meta" id="pl-fiche-src" style="margin-top:6px"></div></div></div>
    <div class="box"><h2 data-i="pl_surf_t"></h2><div class="boxin"><table id="pl-rec"></table><div class="meta" id="pl-dur" style="margin-top:6px"></div></div></div>
    <div class="box"><h2 data-i="pl_best"></h2><div class="boxin" id="pl-best" style="line-height:1.6"></div></div>
    <div class="ad mr" data-i="ad_mr"></div>
    <div class="box"><h2 data-i="pl_plus_t"></h2><div class="boxin lock" data-i="pl_plus"></div></div>
  </div></div>
</div>

<!-- ================= CALENDAR ================= -->
<div class="page" id="p-calendar">
  <h1 id="cal-h"></h1><div class="meta" id="cal-meta"></div>
  <div style="margin:6px 0 0"><a class="btn" href="#nations" id="cal-na" style="display:inline-block"></a></div>
  <div style="margin:6px 0"><button class="btn" data-cc="all"></button><button class="btn" data-cc="big"></button><button class="btn" data-cc="500"></button><button class="btn" data-cc="250"></button><button class="btn" data-cc="C"></button></div>
  <div class="note" id="cal-sum" style="max-width:1000px"></div>
  <table id="cal-t" style="max-width:1000px"></table>
</div>

<!-- ================= NATIONS : Coupe Davis / BJK Cup (#nations, point 18) ================= -->
<div class="page" id="p-nations">
  <div class="meta" style="margin:0 0 4px"><a class="ql" href="#calendar" data-i="ev_back"></a></div>
  <h1 id="na-h" style="margin:0"></h1><div class="meta" id="na-meta" style="margin:4px 0 10px"></div>
  <div class="grid"><div>
    <div class="box" id="na-next-b" style="display:none"><h2 data-i="na_next_t"></h2><div class="boxin"><div class="meta" id="na-next-m" style="margin:0 0 4px"></div>
      <div id="na-next"></div><div id="na-next-x" style="margin-top:8px"></div><div class="meta" style="margin-top:6px" data-i="na_next_note"></div></div></div>
    <div class="box" id="na-sim-b"><h2 data-i="na_sim_t"></h2><div class="boxin">
      <div class="na-row"><select id="na-a"></select> <b>vs</b> <select id="na-b"></select></div>
      <div class="na-row"><select id="na-s"><option value="hard" data-i="hard"></option><option value="clay" data-i="clay"></option><option value="grass" data-i="grass"></option><option value="indoor" data-i="indoor"></option></select>
        <select id="na-f"><option value="fin" data-i="na_f_fin"></option><option value="qual" data-i="na_f_qual"></option></select></div>
      <div class="na-teams"><div id="na-ta"></div><div id="na-tb"></div></div>
      <div class="pbar"><div id="na-ba" style="background:#1d3557"></div><div id="na-bb" style="background:#7a8ea8"></div></div>
      <table id="na-rub"></table>
      <div class="meta" style="margin-top:6px" data-i="na_note"></div>
    </div></div>
    <div class="box"><h2 data-i="na_ties_t"></h2><div class="boxin"><div id="na-ties"></div><div class="meta" style="margin-top:6px" data-i="na_ties_note"></div></div></div>
  </div><div>
    <div class="box"><h2 data-i="na_rank_t"></h2><div class="boxin"><div id="na-rs" class="ct-tabs"></div><table id="na-rank"></table><div class="meta" style="margin-top:6px" id="na-rnote"></div></div></div>
  </div></div>
</div>

<!-- ================= TOURNOI : historique (#event/<clé>, point 10 bis) ================= -->
<!-- ================= TOURNOIS PASSÉS (point 12b : #past) ================= -->
<div class="page" id="p-past"><h1 data-i="ps_h"></h1><div class="meta" data-i="ps_meta"></div><div id="past-app"></div></div>
<!-- ================= TABLEAU D'UN TOURNOI PASSÉ (point 9 : #draw/<id>) ================= -->
<div class="page" id="p-pdraw"><div class="meta" style="margin:0 0 4px"><a class="ql" href="javascript:history.back()" data-i="pd_back"></a></div><div id="pd-app"></div></div>

<div class="page" id="p-event">
  <div class="meta" style="margin:0 0 4px"><a class="ql" href="#calendar" data-i="ev_back"></a></div>
  <h1 id="ev-h" style="margin:0"></h1><div class="meta" id="ev-meta" style="margin:4px 0 10px"></div>
  <div class="hero">
    <div class="card"><div class="k" data-i="ev_holder"></div><div class="v" id="ev-holder"></div><div class="meta" id="ev-holder2" style="margin:2px 0 0"></div></div>
    <div class="card"><div class="k" data-i="ev_most"></div><div class="v" id="ev-most"></div><div class="meta" id="ev-most2" style="margin:2px 0 0"></div></div>
    <div class="card"><div class="k" data-i="ev_editions"></div><div class="v" id="ev-n"></div><div class="meta" id="ev-n2" style="margin:2px 0 0"></div></div>
  </div>
  <div class="grid"><div>
    <div class="box"><h2 data-i="ev_list_t"></h2><div class="boxin"><table id="ev-list"></table><div class="meta" style="margin-top:6px" data-i="ev_note"></div></div></div>
  </div><div>
    <div class="box"><h2 data-i="ev_most_t"></h2><div class="boxin"><table id="ev-most-t"></table></div></div>
    <div class="box"><h2 data-i="ev_ctry_t"></h2><div class="boxin"><table id="ev-ctry"></table></div></div>
  </div></div>
</div>

<!-- ================= SURFACE (#surface/hard|clay|grass|indoor) ================= -->
<div class="page" id="p-surface">
  <h1 id="sf-h"></h1><div class="meta" id="sf-meta"></div>
  <div style="margin:6px 0" id="sf-tabs"></div>
  <div class="grid"><div>
    <div class="box"><h2 id="sf-top-t"></h2><div class="boxin"><table id="sf-top"></table></div></div>
  </div><div>
    <div class="box"><h2 data-i="sf_spec_t"></h2><div class="boxin"><table id="sf-spec"></table><div class="meta" style="margin:6px 0 0" data-i="sf_spec_note"></div></div></div>
    <div class="box"><h2 data-i="sf_next_t"></h2><div class="boxin"><table id="sf-next"></table></div></div>
    <div class="box"><h2 id="sf-titles-t"></h2><div class="boxin"><table id="sf-titles"></table></div></div>
  </div></div>
</div>

<!-- ================= PREDICTOR ================= -->
<div class="page" id="p-predictor">
  <h1 data-i="nav_predictor"></h1><div class="meta" data-i="pred_meta"></div>
  <div class="boxin" style="max-width:820px">
    <select id="pa"></select> vs <select id="pb"></select>
    <select id="ps"><option value="hard" data-i="hard"></option><option value="clay" data-i="clay"></option><option value="grass" data-i="grass"></option><option value="indoor" data-i="indoor"></option></select>
    <select id="pbo"><option value="3" data-i="bo3"></option><option value="5" data-i="bo5"></option></select>
    <div class="pbar"><div id="ba" style="background:#1d3557"></div><div id="bb" style="background:#7a8ea8"></div></div>
    <div id="pexp" class="meta"></div>
    <div id="pmkt" class="mkt"></div>
    <div style="margin-top:8px"><button class="btn shb" data-share="match" data-i="sh_btn"></button></div>
  </div>
  <div class="cmp">
    <div class="box"><h2 id="ca-h"></h2><div class="boxin" id="ca"></div></div>
    <div class="box"><h2 data-i="h2h_t"></h2><div class="boxin" id="ch"></div></div>
    <div class="box"><h2 id="cb-h"></h2><div class="boxin" id="cb"></div></div>
  </div>
  <div class="box" style="max-width:1000px;margin-top:4px"><h2 data-i="odds_t"></h2><div class="boxin"><table id="odds-t"></table>
    <div class="meta" id="odds-note" style="margin-top:6px"></div></div></div>
  <div class="box" style="max-width:1000px;margin-top:4px"><h2 id="grid-t"></h2><div class="boxin"><table id="grid"></table></div></div>
</div>

<!-- ================= TRACK RECORD ================= -->
<div class="page" id="p-record">
  <h1 data-i="nav_record"></h1><div class="meta"><span data-i="rec_meta"></span> <a class="ql" href="#archives" data-i="rec_arch"></a> · <a class="ql" href="#past" data-i="ps_link"></a></div>
  <div class="grid"><div>
    <div class="box"><h2 data-i="rec_t1"></h2><div class="boxin"><table id="bilan"></table></div></div>
  </div><div>
    <div class="box"><h2 data-i="rec_t2"></h2><div class="boxin"><table id="calib"></table>
    <div class="meta" style="margin-top:6px" data-i="rec_calib_note"></div></div></div>
  </div></div>
  <div class="box" style="max-width:1000px"><h2 id="orec-h"></h2><div class="boxin" id="orec"></div></div>
</div>

<!-- ================= CONCOURS « BATTEZ LE MODÈLE » (point 15a) ================= -->
<div class="page" id="p-contest">
  <h1 data-i="ct_h"></h1><div class="meta" data-i="ct_meta"></div>
  <div id="ct-inv"></div>
  <div class="grid"><div>
    <div class="note" style="margin-top:0" data-i="ct_how"></div>
    <div id="ct-me"></div>
    <div class="box"><h2 data-i="ct_open_h"></h2><div class="boxin" id="ct-open"></div></div>
    <div class="box"><h2 data-i="ct_done_h"></h2><div class="boxin" id="ct-done"></div></div>
  </div><div>
    <div class="box"><h2 data-i="ct_lead_h"></h2><div class="boxin"><div id="ct-tabs" class="ct-tabs"></div><div id="ct-lead"></div></div></div>
    <div class="box"><h2 data-i="lg_h"></h2><div class="boxin" id="ct-lg"></div></div>
    <div class="box" id="ct-pl-box" style="display:none"><h2 id="ct-pl-h"></h2><div class="boxin" id="ct-pl"></div></div>
  </div></div>
</div>

<!-- ================= ARCHIVES (point 16) ================= -->
<div class="page" id="p-archives">
  <h1 data-i="nav_arch"></h1><div class="meta" id="arc-meta"></div>
  <div class="box" style="max-width:1000px"><h2 data-i="arc_rec_h"></h2><div class="boxin" id="arc-rec"></div></div>
  <div class="box" style="max-width:1000px"><h2 data-i="arc_cf_h"></h2><div class="boxin" id="arc-cf"></div></div>
  <div class="box" style="max-width:1000px"><h2 data-i="arc_t_h"></h2><div class="boxin" id="arc-t"></div></div>
  <div class="box" style="max-width:1000px"><h2 data-i="arc_m_h"></h2><div class="boxin">
    <div style="margin:0 0 6px"><button class="btn" data-af="all"></button><button class="btn" data-af="pend"></button><button class="btn" data-af="done"></button></div>
    <table id="arc-m"></table><div id="arc-more" style="margin-top:6px"></div></div></div>
</div>

<!-- ================= METHODOLOGY ================= -->
<div class="page" id="p-method"><div class="mt" data-mlang="en">__M_EN__</div><div class="mt" data-mlang="fr">__M_FR__</div></div>
__LEGAL__

<div class="foot" data-i="foot"></div>
<div class="foot" style="padding-top:0"><a id="seo-idx"></a></div>
<div class="sh-ov" id="sh-ov" onclick="if(event.target===this)shClose()"><div class="sh-box">
  <div class="fb-head"><span data-i="sh_t"></span><button onclick="shClose()" aria-label="close">×</button></div>
  <div class="sh-in"><img id="sh-img" alt=""><div class="sh-act"><button class="btn shb" id="sh-go"></button><button class="btn" id="sh-dl"></button><button class="btn" id="sh-cp"></button></div>
  <div class="meta" id="sh-msg" style="margin:6px 0 0"></div></div></div></div>
<button class="fb-btn" id="fb-btn" onclick="fbToggle()"></button>
<div class="fb-panel" id="fb-panel"><div class="fb-head"><span id="fb-title"></span><button onclick="fbToggle(false)" aria-label="close">×</button></div>
  <div class="fb-idea" id="fb-idea"></div>
  <iframe id="fb-frame" title="Feedback"></iframe><div class="fb-alt" id="fb-alt"></div></div>
</div>


<script>
const D = __DATA__;
const F = __FACTS__;
const DT = __TOUR__;
__TJS__
const $ = s => document.querySelector(s);

// ------------------------------------------------------------ traductions
const T = {
 en: {
  nav_home: 'Home', nav_draws: 'Draws', nav_matches: 'Matches', nav_rating: 'Seeded Rating', nav_players: 'Players', nav_predictor: 'Predictor', nav_record: 'Track record', nav_method: 'Methodology',
  sub: () => (D.live.length ? `<b>Live:</b> ${D.live.map(dLive).join(', ')} · ` : '') + (D.next ? `<b>Next:</b> ${D.next.en.replace(/^([^—]+?)(\s*—.*|$)/, '<a class="ql" href="#calendar">$1</a>')} · ` : '') + 'Data through',
  upd_at: w => `updated ${w}`,
  lag: (h, w) => `⚠ No new result from our data source for ${h} h (last one received ${w}): the latest matches may be missing. <a href="#method/9">Why?</a>`,
  ad_lb: 'ADVERTISEMENT · 728×90', ad_mr: 'ADVERTISEMENT · 300×250',
  c1k: 'Seeded #1', c2k: () => `Model accuracy (ATP, ${F.first_test_year}–${String(F.last_year).slice(2)})`, c2s: () => `vs ${pct(F.main.atp)} for the ATP ranking`, 
  r_gs: 'Next Grand Slam', r_gs_live: 'Grand Slam in progress', r_gs_from: d => `from ${d}`, r_gs_odds: (d, p) => `our title odds once the draw is out, around ${d} · our #1: ${p}`,
  r_gs_fav: (p, v) => `our favourite: ${p} · ${v} to win the title`, r_gs_see: 'Title odds and draw →', r_gs_cal: 'Calendar →',
  r_form: 'Hot / cold', r_form_s: (v, r) => `${v} pts in 30 days · Seeded #${r}`, r_form_more: 'Seeded rating →',
  r_match: 'Match of the day', r_match_s: 'the tightest match of the day according to Seeded', r_match_more: "Today's matches →",
  r_fact: 'Stat of the day', r_more: 'Player page →', rd_long: x => ({F: 'final', SF: 'semi-final', QF: 'quarter-final'})[x] || x,
  f_streak: p => `straight wins for ${p}, the longest current run`,
  f_upset: (w, l, tr) => `chance Seeded gave ${w} before beating ${l} (${tr}): the biggest upset of the week`,
  f_titles: (y, p) => `titles in ${y} for ${p}: nobody has won more this season`,
  f_young: (p, r) => `years old: ${p} is the youngest player in the Seeded top 100 (#${r})`,
  c4k: 'Underrated / overrated', uo_up: 'most underrated', uo_down: 'most overrated', uo_more: 'Ranking by gap →',
  ao_mini_t: 'Australian Open 2026 — replay demo (after round 3)', ao_more: 'Full title odds &amp; draw →',
  n1_30: 'in 30 days', n1_off: tl => `Official ${tl} ranking:`, n1_lead: (g, p) => `${g} points ahead of ${p}`,
  ao_s_live: 'live title odds', ao_s_next: 'title odds before the first ball', ao_s_done: 'final odds',
  dr_h: 'Draws', dr_live: 'In progress', dr_next: 'Draw out', dr_done: 'Finished', dr_fav: (n, p) => `in the lead: ${n} ${p}`, dr_pick: n => `Our favourite: ${n}`, pick_out_wo: 'walkover — not counted', pick_out_ret: 'retired — not counted', pick_outs_wo: 'walkover', pick_outs_ret: 'retired',
  dr_pick_pre: d => `picked before the first match, on ${d}, then frozen`, dr_pick_late: d => `picked with the ratings from the start of the tournament, frozen on ${d}`,
  dr_pick_wait: 'Our favourite: coming soon', dr_size: n => `draw of ${n}`, dr_now: 'updated just now', dr_ago: h => `updated ${h} h ago`, dr_on: d => `updated on ${d}`, dr_pick_wait_l: 'Our favourite: named as soon as the draw is complete (qualifiers placed), at the latest when the tournament starts',
  dr_champ: n => `champion: ${n}`, dr_start: d => `starts ${d}`, dr_load: 'Loading the draw…', dr_err: 'This draw could not be loaded. Try again in a moment.',
  dr_demo: () => `No draw is out right now. Every ${D.circuit === 'wta' ? 'WTA draw' : 'ATP draw (and the Challengers)'} appears here automatically as soon as it is made, with each player's chances updated after every match. Meanwhile, a replay demo: the Australian Open 2026 as if we were after round 3.`,
  cal_draw: 'Draw →',
  id_fb: '💡 An idea, a bug, a remark? <b>Write to us here: we read everything and we reply.</b>',
  pd_hint: 'Click a year or a score to see the full draw.', pd_back: '← Back', pd_link: 'Full draw of this tournament', pd_err: 'This draw could not be loaded. Try again in a moment.', pd_alone: 'In this preview file, only the draws of the top 10 are included: the full site has all of them.',
  pd_ko: 'Semis → Final', pd_group: g => `Group ${g}`, pd_wl: 'W-L', pd_sets: 'Sets', pd_games: 'Games', pd_q: 'In green: qualified for the semis.', pd_all: 'Draw', pd_qff: 'Quarters → Final', pd_part: q => `Section ${q}`, pd_bye: 'bye', pd_f: 'Final', pd_sf: 'Semis', pd_qf: 'Quarters', pd_r16: 'R16', pd_rn: () => '', pd_rr: 'Round robin', pd_win: 'Win', pd_loss: 'Loss', pd_champ: 'Champion:', pd_beat: 'beat',
  pd_meta: (d, n, rr) => rr ? `Week of ${d} · ${n} players: round robin, then semis` : `Week of ${d} · draw of ${n}`, pd_path: n => `${n}'s path to the title`,
  pd_note: 'From our match data (same source as the rest of the site): every round, score and seed [n]. Q = qualifier, WC = wild card, LL = lucky loser, PR = protected ranking, SE = special exempt. W/O = walkover, RET = retirement.',
  top10_t: 'Seeded Rating — top 10', rank_more: () => `Full ranking (${R.length} players) →`,
  mv_t: n => n > 0 ? `+${n} place${n > 1 ? 's' : ''} in 7 days` : n < 0 ? `${n} place${n < -1 ? 's' : ''} in 7 days` : 'Same place as 7 days ago', mv_new: 'new', mv_new_t: 'Not in the ranking 7 days ago', movers_t: 'Biggest movers — last 30 days (Seeded top 100)',
  nl_t: 'Newsletter', nl_txt: 'Title odds in your inbox every night of a Grand Slam.', nl_btn: 'Subscribe — free',
  plus_txt: 'Unlimited "what if" draw simulator, round-by-round odds for every tournament, upset alerts, full player stats.<br><b>€3 / month</b> · or €5 per Grand Slam',
  pred_teaser: 'Who wins Sinner vs Alcaraz on clay? <a href="#predictor">Try it →</a>',
  rating_t: 'Seeded Rating — ATP', rating_meta: 'Real level out of 100 · 10 points ≈ 70% chance to win · 15+ matches in the last 12 months · <a href="#method">How is it calculated?</a>',
  v_gen: 'Overall', v_sv: 'Serve', v_rt: 'Return', sk_t: 'Serve & return (12 months)',
  rmeta_sv: 'Share of service points won against an average returner on the tour (adjusted for the level of opponents) · last 12 months · <a href="#method/7">How is it calculated?</a>',
  rmeta_rt: 'Share of return points won against an average server on the tour (adjusted for the level of opponents) · last 12 months · <a href="#method/7">How is it calculated?</a>',
  sk_miss: n => `${n} player${n > 1 ? 's' : ''} of the ranking not shown here: not enough points played with stats on this surface in 12 months.`,
  h_sv: 'Serve', h_rt: 'Return', h_bps: 'Break points<br>saved', h_bpc: 'Break points<br>converted',
  sk_none: 'Not enough matches with stats in the last 12 months.', sk_empty: 'Nobody has played enough matches with stats on this surface in the last 12 months yet.',
  sk_pl_note: 'Against an average opponent · <a href="#method/7">how?</a>',
  all_surf: 'All surfaces', hard: 'Hard', clay: 'Clay', grass: 'Grass', indoor: 'Indoor', search: 'Search a player…',
  t_title: 'Australian Open 2026 — title &amp; round probabilities', t_meta: 'Replay demo · state after the round of 16 · 50,000 simulated draws',
  t_note: 'On the real site this page has three tabs (<b>Title odds</b> | <b>Draw</b> with the scores | <b>What if?</b>): in What if?, click any player in the draw to make him win and the whole tournament is replayed instantly — open <a href="australian-open-2026.html">australian-open-2026.html</a> to try it.',
  atp_rk: 'ATP ranking', by_surf: 'By surface', chart_t: 'Seeded Rating — last 24 months', recent_t: 'Last matches (12 months)',
  odds_t: 'Upcoming matches · Seeded vs bookmakers', odds_home_t: 'Seeded vs bookmakers · biggest disagreements',
  h_match: 'Match', h_seeded: 'Seeded', h_book: 'Bookmakers', h_gap: 'Gap', odds_dis: 'Disagreement', odds_demo: 'EXAMPLE — fake odds for this preview',
  odds_first: 'chance of the first-named player', odds_more: 'All upcoming matches →',
  odds_none: 'No odds right now. We collect bookmaker odds for Grand Slams, Masters 1000 and ATP 500 events.',
  odds_note: u => `Bookmakers = average of about 15 European bookmakers (offshore sites excluded), margin removed. <b>Seeded never uses odds</b>: our model only looks at match results, so disagreeing with the market is normal — that is the point. ${u ? 'Odds updated ' + u + '. ' : ''}Click a match to open it in the comparator.`,
  odds_resp: '18+ · Information, not betting advice. Gambling involves risks: debt, isolation, addiction. Help (France): 09 74 75 13 13.',
  pred_mkt: (who, p, k, d, tr) => `📊 <b>Bookmakers</b> (${tr}): ${who} <b>${p}</b> — average of ${k} bookmakers, margin removed. Gap with Seeded: <b>${d}</b>.`,
  pts: d => `${d > 0 ? '+' : ''}${d} pts`,
  orec_h: d => `Seeded vs bookmakers · live record${d ? ' (since ' + d + ')' : ''}`,
  orec_none: n => `No finished match yet${n ? ` — ${n} match${n > 1 ? 'es' : ''} waiting for a result` : ''}. Our probability and the market's are saved at the same time, before each match covered (Grand Slams, Masters 1000, ATP 500); the result is checked afterwards.`,
  orec_small: n => `⚠ Small sample (${n} match${n > 1 ? 'es' : ''}): too early to conclude — it takes several hundred matches.`,
  orec_fav: 'Right favourite', orec_ll: 'Log-loss (lower = better)', orec_dis: (n, k) => `Disagreements on the favourite: <b>${n}</b> — Seeded was right <b>${k}</b> time${k > 1 ? 's' : ''}, the bookmakers <b>${n - k}</b>.`,
  orec_last: 'Latest matches', h_winner2: 'Winner', h_closer: 'Closer',
  orec_note: 'Both probabilities are recorded at the same moment, before the match. Retirements and walkovers excluded. The model never uses odds.',
  pl_search: () => `Find a player (top ${R.length})…`,
  nav_cal: 'Calendar', cal_h: y => `ATP calendar ${y}`, cal_res_h: y => `ATP ${y} — results`, cal_next: y => `${y} season`, cal_past: y => `${y} results`,
  cal_meta: 'Date = tournament week (official ATP calendar, January 2026). Favourite = best Seeded player in the draw, named once the draw is complete, then frozen. Live title chances are on the Draws page.',
  cal_fav: 'Favourite:',
  cal_res_meta: 'Every tournament of the season: champion, final, and where the champion stood among our pre-tournament favourites (rating + 14-day rhythm, exactly as in our predictions).',
  cc_all: 'All', cc_big: 'Slams &amp; Masters', h_cat: 'Category', h_surf2: 'Surface', h_favs: 'Seeded favourite (surface)', h_final: 'Final',
  h_ourfav: 'Our favourite', h_winrk: 'Champion\'s Seeded rank', tbc: 'TBC', cat: c => ({G: 'Grand Slam', M: 'Masters 1000', F: 'ATP Finals', '500': 'ATP 500', '250': 'ATP 250', C: 'Challenger'})[c] || c,
  cal_noC: 'The 2027 Challenger calendar is released by the ATP in several parts: coming soon.',
  cal_none: 'The 2027 calendar is coming very soon.',
  cal_chNote: (upto, v) => `The ATP releases the 2027 Challenger calendar in several parts: tournaments up to the week of ${upto} so far${v ? ' (ATP version of ' + v + ')' : ''}. More will be added as they are announced.`,
  cal_sum_ch: n => `<b>${n}</b> Challengers announced so far for 2027.`,
  cal_sum_chW: n => `<b>${n}</b> WTA 125 tournaments announced so far for 2027.`, cal_noCW: 'The 2027 WTA 125 calendar is released by the WTA in several parts: coming soon.',
  cal_chNoteW: (upto, v) => `The WTA releases its 2027 WTA 125 calendar in several parts: tournaments up to the week of ${upto} so far (official WTA calendar${v ? ', as of ' + v : ''}). More will be added as they are announced.`,
  surf2: c => ({H: 'Hard', IH: 'Indoor', CL: 'Clay', G: 'Grass'})[c], cal_more: 'Full calendar →',
  um_t: 'Matches', um_meta: 'Every match whose two players are known, in the draws we follow (main tour and Challengers), with the Seeded chance of each player. The bookmakers\' figure is shown when we have it, for information. Days and times are not known yet for the Challengers. Updated with every new result we receive (usually a few hours after the match).',
  um_none: 'No upcoming match in our draws right now. They appear as soon as a draw is made (the 2027 season starts in the last days of December).',
  um_all: 'All', um_main: 'Main tour', um_ch: 'Challengers', um_q: 'Qualifier', um_tbd: 'day to be confirmed', um_mkt: p => `bookmakers ${p}`,
  um_full: 'Full analysis →', um_draw: 'Draw →', um_pick: 'Make a pick →', um_n: n => `${n} match${n > 1 ? 'es' : ''}`,
  um_up: n => `Upcoming (${n})`, um_up_s: 'in the current draws', um_prev: 'previous day', um_next: 'next day', um_today: 'Today', um_yday: 'Yesterday', um_yday2: '2 days ago', um_won: n => `won by ${n}`,
  um_pmeta: since => `Every finished match in the draws we follow, with the Seeded chance <b>saved before the match</b> (frozen as soon as both players are known, never changed afterwards). ${umIc('ok')} our favourite won · ${umIc('ko')} our favourite lost · ${umIc('na')} retirement or walkover, not counted.` + (since ? ` Tracked since ${since}.` : ''),
  um_sum: (d, ok, n, r) => `<b>${d}</b>: <span class="okm">${ok} right pick${ok > 1 ? 's' : ''}</span> out of ${n} (${n ? Math.round(100 * ok / n) : 0} %)` + (r ? ` · ${r} retirement${r > 1 ? 's' : ''}/walkover${r > 1 ? 's' : ''} not counted` : ''),
  um_pnone: 'No finished match on that day in our draws.',
  um_t_all: 'All', um_t_res: n => `Finished (${n})`, um_t_up: n => `To play (${n})`, um_h_res: n => `Finished today (${n})`, um_rnone: 'No finished match yet today.',
  um_upnote: 'No order of play for the Challengers: some of these matches will be played tomorrow.',
  um_late: n => `Result pending (${n})`, um_latenote: 'The tournament should be over, but our source has not sent the result yet: it usually arrives overnight.',
  hm_t: 'Upcoming matches', hm_more: 'All upcoming matches →', home_next_t: 'Next tournaments',
  cal_sum_next: (n, b, nx) => `<b>${n}</b> tournaments, including <b>${b}</b> Grand Slams &amp; Masters 1000.` + (nx ? `<br>Next: <b>${nx}</b>.` : '') + '<br>Seeded title odds are published as soon as each draw is out.',
  cal_sum_past: (n, f, t3) => `<b>${n}</b> tournaments completed.<br>Our pre-tournament favourite won <b>${f}</b> of them; the champion was in our top 3 in <b>${t3}</b>.<br><span class="meta">A 250 or 500 favourite usually has only a 20–35% title chance: a few wins out of many is expected.</span>`,
  wrk: (k, n) => k == null ? '–' : k === 1 ? '<b class="up">favourite</b>' : `#${k} / ${n}`, live_t: 'in progress',
  sf_h: s => `${s} — Seeded Rating`, sf_meta_in: 'Indoor = hard courts under a roof (Paris, Vienna, Basel, the ATP Finals…). The indoor rating mixes the hard-court rating and the rating on indoor matches only. Specialty = places gained (or lost) compared with the overall Seeded ranking.', sf_meta: 'Ratings on this surface (recent matches on it count double). Specialty = places gained (or lost) compared with the overall Seeded ranking.', h_allrk: 'Overall rank',
  sf_top_t: s => `Top 50 on ${s.toLowerCase()}`, h_srt: 'Surface', h_all: 'Overall', h_spec: 'Specialty',
  sf_spec_t: 'Specialists (Seeded top 100)', sf_spec_note: 'Most places gained on this surface compared with the overall ranking.',
  sf_next_t: 'Next tournaments on this surface', sf_titles_t: y => `${y} ATP titles on this surface`, sf_links: 'Surface pages:', sf_none: 'No tournament on this surface for now.', pl_cmp: 'Compare with another player →', pl_12m: 'Last 12 months',
  pl_titles: n => `${n} title${n === 1 ? '' : 's'}`, pl_vs10: (w, l) => `${w}–${l} vs top 10`, pl_age: a => `${a} years old`,
  pl_hand: h => h === 'L' ? 'left-handed' : 'right-handed', pl_rhythm: n => `${n} match${n > 1 ? 'es' : ''} in the last 14 days`,
  pl_rb: 'retired during last match played (small penalty next match)', rb_line: n => `${n} retired during the last match played: small penalty for this match <a href="#method/4">(?)</a>`,
  pl_surf_t: 'Record — last 12 months', h_wl: 'W–L', h_wpct: 'Win %', pl_all: 'All matches', pl_main: 'Tour level (no Challengers/qualifying)',
  pl_top10: 'vs top 10 (ATP rank at the time)', pl_best: 'Best win — last 12 months', pl_nobest: 'No win in the last 12 months.',
  pl_best_txt: (o, n, tr, rd, d) => `${o} <span class="meta">(rated ${n})</span><br>${tr} · ${rd} · ${d}`, pl_d30: d => `30 days: ${d}`,
  recent_note: 'Points won = share of all points won in the match (the core of the Seeded Rating). ≈ = date estimated from the round (our source sometimes only gives the start date of the tournament).',
  d_est: 'Date estimated from the round: our source only gives the start date of this tournament',
  na_h: c => c === 'wta' ? 'Billie Jean King Cup' : 'Davis Cup', na_btn: c => c === 'wta' ? '🏆 Billie Jean King Cup' : '🏆 Davis Cup',
  na_meta: c => c === 'wta' ? '2027: Qualifiers on 9–10 April, Final 8 in the USA (city and dates to be announced), Play-offs in November.' : '2027: Qualifiers in February and September, Final 8 in Bologna in November (exact dates to be confirmed).',
  na_sim_t: 'Simulate a tie', na_f_fin: 'Finals (2 singles + 1 doubles)', na_f_qual: 'Qualifiers (4 singles + 1 doubles)',
  na_s1: 'Singles No. 1', na_s2: 'Singles No. 2', na_dbl: 'Doubles', na_rub_t: 'Rubber', na_dbl_lbl: 'Doubles',
  na_note: 'Each rubber uses the Seeded Rating on the chosen surface; the doubles uses the average rating of the two players who play it (we have no doubles ratings). Players are picked by default as the two best of each country on the surface; change them once the teams are announced.',
  na_rank_t: 'Strongest nations (Seeded)', na_rank_note: n => `Team rating = average of the two best players of the country on the surface (Seeded top ${n} only). Russia and Belarus are suspended from team competitions.`,
  na_team: 'Team', na_p1: 'No. 1', na_p2: 'No. 2', na_ties_t: 'Ties of the last 12 months',
  na_next_t: 'Davis Cup 2027 — Qualifiers', na_next_m: '1st round · 5–7 February 2027 · exact days (5–6 or 6–7) and surface chosen by the home nation, shown once announced · home nation first',
  na_next_note: 'Seeded chances on the surface announced by the home nation (hard court until it is known), with the two best players of each country: the teams (announced about 28 days before) can change a lot. « not enough data »: fewer than two ranked players for one of the countries. Tap a tie to open it in the simulator.',
  na_next_na: 'not enough data', na_next_bye: c => `${c}: exempt from the 1st round, starts in the 2nd round (17–19 Sep 2027) against the winner of Japan–Hungary.`,
  na_next_wc: c => `${c}: already qualified for the Final 8 as host nation.`,
  na_r2_t: d => `2nd round · ${d}`, na_r2_m: c => `Set by the draw; home nations not known yet (exact days chosen by them). ${c}, 2026 finalist, is exempt from the 1st round. The 7 winners join Italy at the Final 8 in Bologna (dates to be confirmed).`, cal_tbcd: 'exact days to be confirmed',
  na_ties_note: 'Singles only (our source has no doubles): a 1–1 tie was decided in the doubles.', na_none: 'No tie in our data over the last 12 months.',
  na_singles: (a, b) => `${a}–${b} in singles`, na_bt: 'd.',
  ev_back: '← Calendar', ev_holder: 'Defending champion', ev_most: 'Most titles since 1990', ev_editions: 'Finals in our data',
  ev_list_t: 'Roll of honour', ev_most_t: 'Most titles', ev_ctry_t: 'Titles by country', h_champ: 'Champion', h_finalist: 'Runner-up', h_titles: 'Titles',
  ev_meta: d => `${CALY} edition: ${d}`, ev_since: y => `since ${y}`, ev_tie: n => `${n} players tied`, ev_none2: 'Nobody has won it twice since 1990.',
  ev_none: 'No history for this tournament in our data yet.', ev_last: (y, s) => `${y} · final: ${s}`, ev_link: 'History of the tournament',
  ev_note: 'Click a year or a score to see the full draw. Finals since 1990, from the same match data as the rest of the site. A tournament that changed name, city, surface or category keeps a single history here (the Surface column shows it).',
  fi_t: 'Player profile', fi_born: 'Born', fi_bday: 'Happy birthday! 🎂', fi_ctry: 'Country', fi_res: 'Lives in', fi_body: 'Height / weight', fi_plays: 'Plays',
  fi_coach: 'Coach', fi_pro: 'Turned pro', fi_best: 'Career-high ranking', fi_titles: 'Titles', fi_car: 'Career record', fi_age: a => `${a} years old`,
  fi_best_v: (r, d) => `#${r} <span class="meta" style="margin:0">(first reached in ${d})</span>`, fi_car_v: (w, l) => `${w}–${l} <span class="meta" style="margin:0">(main tour since 1990)</span>`,
  fi_src: has => 'Ranking, titles and record: our match data (since 1990).' + (has ? ' Profile: Matchstat.' : ' Full profile (date of birth, backhand, coach…) coming in the next few days.'),
  fi_plays_v: p => p, fi_r: 'Right-handed', fi_l: 'Left-handed',
  pal_t: 'Career titles', pal_tab_w: n => `Titles (${n})`, pal_tab_l: n => `Finals lost (${n})`, pal_tab_c: n => `Challenger titles (${n})`,
  pal_none: 'No title yet.', pal_none_l: 'No final lost.', pal_more: n => `Show all (${n})`, pal_less: 'Show less',
  h_year: 'Year', h_fin_w: 'Final against', h_fin_l: 'Lost to', carpet: 'Carpet',
  pal_sum: (n, l) => `<b>${n}</b> title${n === 1 ? '' : 's'} · ${l} final${l === 1 ? '' : 's'} lost`,
  pal_note: wta => 'Since 1990 · main-tour finals (team events and exhibitions excluded) · titles won by retirement or walkover included.' + (wta ? (D.wx ? ' WTA 125 and ITF titles are not included.' : ' WTA 125 and ITF events are not in our data.') : ''),
  pcat: (c, n, k) => ({G: k > 1 ? 'Grand Slams' : 'Grand Slam', O: k ? 'Olympic gold' : 'Olympics', M: 'Masters 1000', C: 'Challenger', PM: 'Premier Mandatory', P5: 'Premier 5', P: 'Premier', I: 'International', T1: 'Tier I', T2: 'Tier II', T3: 'Tier III', T4: 'Tier IV', T5: 'Tier V', W: 'WTA'})[c],
  pl_plus_t: 'Seeded+ · player stats', pl_plus: '🔒 Serve &amp; return profile, clutch stats',
  pred_meta: 'Pick two players and a surface — powered by the Seeded Rating (real data)', bo3: 'Best of 3', bo5: 'Best of 5',
  rec_meta: 'Every number published before the tournament, checked after it. No hiding.',
  rec_t1: 'Grand Slams 2024–2026: our pre-tournament odds', rec_t2: () => `Calibration (${F.n_slams_calib} Grand Slams)`, rec_calib_note: 'When we say X%, it happens about X% of the time.',
  foot: 'SEEDED · tennis by the numbers · <a href="#about">About</a> · <a href="#method">Methodology</a> · <a href="javascript:fbToggle(true)">Contact</a> (<a class="mailto"></a>) · <a class="mailto" data-s="Advertising on Seeded" data-keep="1">Advertise with us</a> · <a href="#legal">Legal notice</a> · <a href="#privacy">Privacy</a><br><a href="https://tennismylife.org" target="_blank" rel="noopener">Tennis data provided by TennisMyLife</a> · official rankings, player cards, draws' + (typeof D !== 'undefined' && D.wx ? ', WTA 125 and ITF results' : '') + ': Matchstat. Seeded is an independent project, not affiliated with the ATP. Not betting advice.',
  mock: 'MOCKUP — real data, layout to discuss',
  // tableaux
  fb_btn: '💬 Feedback · got an idea?', fb_title: 'Your feedback helps Seeded', fb_alt: u => `Form not showing? <a href="${u}" target="_blank" rel="noopener">Open it in a new tab</a>`,
  h_trend: 'Trend (6 mo)', spark_tip: (a, b) => `6 months ago: ${a} → now: ${b}`,
  h_player: 'Player', h_ctry: 'Ctry', h_rating: 'Rating', h_gap: 'Gap', h_30: '30 days', h_30s: '30 d', h_rising: 'Rising', h_falling: 'Falling',
  h_qf: 'QF', h_sf: 'SF', h_f: 'Final', h_win: 'Title', h_upset: 'Upset alert', h_date: 'Date', h_tourn: 'Tournament', h_rd: 'Rd', h_opp: 'Opponent',
  h_opprt: 'Opp. rating', h_score: 'Score', h_pts: 'Points won', h_dur: 'Length',
  pl_dur: (a3, n3, a5, n5) => 'Average match length (completed matches, 12 months): ' + [a3 && `<b>${a3}</b> best of 3 (${n3} matches)`, a5 && `<b>${a5}</b> best of 5 (${n5} matches)`].filter(Boolean).join(' · '),
  cmp_dur: bo => `Avg match length (${bo === '5' ? 'best of 5' : 'best of 3'})`, h_champ: 'Champion', h_odds: 'Our odds', h_ourrk: 'Our rank', h_fav: 'Our #1 favourite',
  h_said: 'We said', h_exp: 'Expected titles', h_act: 'Actual',
  inactive: 'inactive', last_match: 'last match', under: n => `Underrated by ${n} places`, over: n => `Overrated by ${n} places`, inline: 'In line with his level',
  win: 'W', loss: 'L', grid_t: s => `Top 8 head-to-head grid — chance that the row player beats the column player (${s}, best of 3)`,
  pred_exp: (s, a, av, b, bv, g) => `${s} rating: ${a} <b>${av}</b> vs ${b} <b>${bv}</b> (gap ${g} points).`,
  young_line: (who, d) => `Age and recent trend: <b>+${d} for ${who}</b> <a href="#method">(?)</a>`,
  unc_line: (who, d, un) => `Rating reliability: <b>−${d} for ${who}</b> (${un}'s rating is less certain: few recent matches or a break) <a href="#method">(?)</a>`,
  rhythm_line: (who, d, an, a, bn, b) => `Rhythm: ${an} ${a} match${a === 1 ? '' : 'es'} in the last 14 days, ${bn} ${b}` + (who ? ` → <b>+${d} for ${who}</b>` : ' → no real effect') + ' <a href="#method">(?)</a>',
  pred_lock: 'Head-to-head is shown for context only: we tested it, and adding it does not improve our predictions (log-loss 0.6043 → 0.6042 on 2023–26 matches).',
  h2h_t: 'Head-to-head', on_surf: s => `On ${s.toLowerCase()}`, last_meet: 'Last meeting', never: 'They have never played each other (tour, Challenger or qualifying).',
  form_t: 'Last 10 matches', rec: (w, l) => `${w}–${l}`, trend: 'Last 30 days', srank: 'Seeded rank', atprank: 'ATP rank', rk_off: d => `Official ATP ranking of ${d}`, rk_off_pl: d => `official ranking of ${d}`, rk_old: d => `ATP rank at his last match (${d}): it may have changed since`, rk_old_pl: d => `rank at his last match, on ${d} — it may have changed since`, surf_rt: s => `${s} rating`,
  won: n => `${n} won`, all_meet: 'All meetings', h_date2: 'Date', h_surf: 'Surface', h_winner: 'Winner', more: n => `+ ${n} older`,
  tour: x => x, round: x => x,
  nav_contest: 'Contest', ct_h: 'Beat the model', ct_meta: 'Pick the winner of each match. The less Seeded believed in your player, the more points you score.',
  ct_how: `<b>How to play</b><ol style="margin:4px 0 0 18px;padding:0"><li>Click the player you think will win (you can change until the match starts).</li><li>Right pick: you score the points shown on the button. The bigger the underdog for Seeded, the more it pays (favourite at 80% → 13 pts, underdog at 20% → 50 pts).</li><li>Wrong pick: 0 point. Seeded always plays its favourite: finish above it!</li></ol>`,
  lg_h: 'Private leagues', lg_all: 'Overall', lg_intro: 'Play against your friends: create a league, send them the code, and get a leaderboard just for you (same points as the overall one).',
  lg_need: 'Choose a username first (top of the page) to create or join a league.', lg_members: n => `${n} member${n > 1 ? 's' : ''}`, lg_owner: 'you created it',
  lg_invite: 'Invite', lg_copied: 'Link copied ✓', lg_copy_hint: 'Copy this link and send it to your friends:', lg_leave: 'leave', lg_delete: 'delete',
  lg_conf_leave: 'Leave this league? Your points stay in the overall leaderboard.', lg_conf_del: 'Delete this league for all its members? Their points stay in the overall leaderboard.',
  lg_name_ph: 'League name', lg_bot: 'add Seeded 🤖', lg_create: 'Create', lg_code_ph: 'Code', lg_join_btn: 'Join',
  lg_created: (n, c) => `League “${n}” created ✓ Its code: <b>${c}</b> — click “Invite” to send it.`,
  lg_invited: (n, o, k) => `You are invited to the league “${n}” (created by ${o}, ${k} member${k > 1 ? 's' : ''}).`, lg_unknown: c => `No league with the code ${c}.`,
  lg_note: 'League members only (+ Seeded if the league includes it). Same points as the overall leaderboard, on all finished matches.',
  lg_share_txt: (n, c) => `Join my league “${n}” on Seeded and try to beat me (and the model)! Code: ${c}`,
  lg_e_code: 'Unknown code (6 letters/digits).', lg_e_full: 'This league is full (200 members).', lg_e_many: 'Too many leagues (20 joined / 10 created max).', lg_e_name: 'League name: 3 to 30 characters.',
  ct_open_h: 'Open matches', ct_done_h: 'Started and finished matches', ct_lead_h: 'Leaderboard',
  ct_off: 'The contest will open soon.', ct_err: 'Could not reach the contest right now. Try again in a moment.',
  ct_pseudo: 'Pick a nickname to play (3 to 20 letters, digits, . _ -). No account, no email.', ct_go: 'Play', ct_you: n => `You play as <b>${n}</b>`, ct_change: 'change',
  ct_taken: 'This nickname is already taken.', ct_reserved: '“Seeded” is the model\'s name: pick another nickname.', ct_badpseudo: '3 to 20 characters: letters, digits, . _ -',
  ct_none_open: 'No match open right now. Matches appear as soon as bookmakers price them (Grand Slams, 1000 and 500 events, usually 1–2 days before). Next: the 2027 season, early January.',
  ct_none_done: 'No match played yet.', ct_closes: d => `🔒 closes ${d}`, ct_save: 'Save', ct_saved: '✓ saved', ct_pick: 'Your pick', ct_tap: 'Click your winner', ct_closed: 'This match has started: picks are closed.', ct_need: 'Pick a nickname first (above).',
  ct_mine: (p, s) => `You: ${p}` + (s ? ` · Seeded: ${s}` : ''), ct_res: w => `${w} won`, ct_pts: (m, s) => `you <b>${m}</b> · Seeded <b>${s}</b>`, ct_nopick: 'no pick',
  ct_all: 'See everyone\'s picks', ct_nobody: 'Nobody played this match.', ct_live: 'in progress', ct_void: 'cancelled (walkover / retirement): does not count',
  ct_avg: 'Your points', ct_model: '🤖 Seeded', ct_n: 'Matches', ct_rank: 'Your rank', ct_lead_none: 'The leaderboard starts with the first finished match.', ct_lead_note: 'Total points on finished matches. Click a nickname to see their picks.',
  ct_pl_h: n => `${n}'s picks`, ct_pl_none: 'No pick on a started match yet.',
  sh_btn: '📤 Share this visual', sh_t: 'Share this visual', sh_go: 'Share…', sh_dl: 'Download the image', sh_cp: 'Copy the link', sh_cpd: 'Link copied ✓',
  sh_hint: 'Post the image on Instagram, X, WhatsApp… The link brings people straight back to this page.', sh_win: 'chance of winning',
  sh_surf: s => `On ${s.toLowerCase()}`, sh_rank: (s, a) => `Seeded #${s}` + (a ? `  ·  ATP #${a}` : ''), sh_12m: 'last 12 months', sh_titles: n => `${n} title${n === 1 ? '' : 's'}`,
  sh_title_odds: 'Title chances', sh_h2h: 'Head-to-head', sh_by: 'Seeded Rating by surface', sh_est: 'Seeded estimate · not betting advice',
  sh_scen: 'What-if scenario',
  nav_arch: 'Archives', rec_arch: 'See every prediction archived before the matches →',
  ps_h: 'Past tournaments', ps_link: 'Past tournaments →', ps_meta: 'Every finished tournament with its full draw. Click a tournament to open its draw.',
  ps_q: 'Tournament, winner or finalist…', ps_all: 'All', ps_alls: 'All surfaces', ps_week: (d, n) => `Week of ${d} · ${n} tournament${n > 1 ? 's' : ''}`,
  ps_win: 'Winner', ps_run: 'Finalist', ps_fin: 'Final', ps_fav: 'Our favourite', ps_none: 'No tournament matches these filters.', ps_load: 'Loading…', ps_err: 'Could not load this season.',
  ps_more: n => `Show ${n} more`, ps_n: n => `${n} tournament${n > 1 ? 's' : ''}`, ps_fav_note: 'Our favourite: named once the draw is complete and never changed (✓ he won the title, ✗ he lost). Only since December 2026.', ps_new: 'new',
  arc_meta: 'Every Seeded prediction is saved <b>before</b> the match or the tournament, with its date, and never changed afterwards. Only the result is added once it is known.',
  arc_proof: u => ` Proof: the archive files are public, and their <a href="${u}" target="_blank" rel="noopener">history on GitHub</a> shows when each entry was saved.`,
  arc_rec_h: 'Live record', arc_cf_h: 'Seeded favourites announced in the Calendar', arc_cf_none: 'The first favourites will be named as soon as the draws of the first 2027 tournaments are complete, then frozen until the end of each tournament.', arc_t_h: 'Tournaments — title odds before each round', arc_m_h: 'Matches — our pre-match probability',
  arc_rec: (n, acc, pend, since) => `Since ${since}: <b>${n}</b> finished match${n > 1 ? 'es' : ''} archived, our favourite won <b>${acc}</b>.` + (pend ? ` ${pend} waiting for a result.` : ''),
  arc_rec_none: (pend, since) => `No finished match yet${since ? ' (archive started on ' + since + ')' : ''}.` + (pend ? ` <b>${pend}</b> prediction${pend > 1 ? 's' : ''} waiting for a result.` : '') + ' Full tournaments are archived from the 2027 Australian Open draw onwards.',
  arc_small: 'Still very few matches: this percentage will only mean something after a few hundred.',
  arc_demo: (n, acc) => `<span class="tag demo" style="margin:0">EXAMPLE</span> Real tournaments will appear here from January 2027. Meanwhile, here is what the page will look like, with the 2026 Australian Open: ${n} matches, our favourite won ${acc}. This example does not count in the live record.`,
  arc_demo_tag: 'EXAMPLE',
  arc_stage: x => x === 'before' ? 'Before the 1st match' : `After ${x}`,
  h_stage: 'Step', h_wchances: w => `${w}'s chances`, h_saved: 'Saved', h_res: 'Result', arc_pend: 'pending',
  arc_win: (w, rk, p) => `Champion: <b>${w}</b>` + (rk ? ` — our #${rk} favourite before the 1st match (${p})` : ''),
  arc_live: 'In progress', arc_leg: 'Seeded = the chances of our favourite (in bold). ✓ = our favourite won, ✗ = it lost. A favourite out on a walkover or retirement once the tournament has started is not counted; one who withdraws before the tournament starts is replaced.', af_all: 'All', af_pend: 'Waiting', af_done: 'Finished', arc_more: n => `Show ${n} more`, arc_none_t: 'No tournament archived yet.',
 },
 fr: {
  nav_home: 'Accueil', nav_draws: 'Tableaux', nav_matches: 'Matchs', nav_rating: 'Seeded Rating', nav_players: 'Joueurs', nav_predictor: 'Comparateur', nav_record: 'Bilan', nav_method: 'Méthodologie',
  sub: () => (D.live.length ? `<b>En cours :</b> ${D.live.map(dLive).join(', ')} · ` : '') + (D.next ? `<b>À venir :</b> ${D.next.fr.replace(/^([^—]+?)(\s*—.*|$)/, '<a class="ql" href="#calendar">$1</a>')} · ` : '') + 'Données au',
  upd_at: w => `mis à jour le ${w}`,
  lag: (h, w) => `⚠ Aucun nouveau résultat reçu de notre source depuis ${h} h (dernier reçu le ${w}) : les derniers matchs peuvent manquer. <a href="#method/9">Pourquoi ?</a>`,
  ad_lb: 'PUBLICITÉ · 728×90', ad_mr: 'PUBLICITÉ · 300×250',
  c1k: 'N°1 Seeded', c2k: () => `Précision du modèle (ATP, ${F.first_test_year}-${String(F.last_year).slice(2)})`, c2s: () => `contre ${pct(F.main.atp)} pour le classement ATP`, 
  r_gs: 'Prochain Grand Chelem', r_gs_live: 'Grand Chelem en cours', r_gs_from: d => `à partir du ${d}`, r_gs_odds: (d, p) => `nos chances de titre dès le tirage, vers le ${d} · notre n°1 : ${p}`,
  r_gs_fav: (p, v) => `notre favori : ${p} · ${v} de chances de titre`, r_gs_see: 'Chances de titre et tableau →', r_gs_cal: 'Calendrier →',
  r_form: 'En forme / en panne', r_form_s: (v, r) => `${v} pts en 30 jours · Seeded n°${r}`, r_form_more: 'Classement Seeded →',
  r_match: 'Le match du jour', r_match_s: 'le match le plus serré du jour selon Seeded', r_match_more: 'Voir les matchs du jour →',
  r_fact: 'Le chiffre du jour', r_more: 'Sa fiche →', rd_long: x => ({F: 'finale', SF: 'demi-finale', QF: 'quart de finale'})[x] || t('round', x),
  f_streak: p => `victoires de suite pour ${p} : la plus longue série en cours`,
  f_upset: (w, l, tr) => `de chances pour ${w} selon Seeded avant sa victoire contre ${l} (${tr}) : la plus grosse surprise de la semaine`,
  f_titles: (y, p) => `titres en ${y} pour ${p} : personne n'a fait mieux cette saison`,
  f_young: (p, r) => `ans : ${p} est le plus jeune du top 100 Seeded (n°${r})`,
  c4k: 'Sous-coté / sur-coté', uo_up: 'le plus sous-coté', uo_down: 'le plus sur-coté', uo_more: 'Classement par écart →',
  ao_mini_t: 'Open d\'Australie 2026 — démo rejouée (après le 3e tour)', ao_more: 'Toutes les probabilités et le tableau →',
  n1_30: 'en 30 jours', n1_off: tl => `Classement officiel ${tl} :`, n1_lead: (g, p) => `${g} points d'avance sur ${p}`,
  ao_s_live: 'chances de titre en direct', ao_s_next: 'chances de titre avant le premier match', ao_s_done: 'chances finales',
  dr_h: 'Tableaux', dr_live: 'En cours', dr_next: 'Tirage fait', dr_done: 'Terminés', dr_fav: (n, p) => `en tête : ${n} ${p}`, dr_pick: n => `Notre favori : ${n}`, pick_out_wo: 'forfait — non compté', pick_out_ret: 'abandon — non compté', pick_outs_wo: 'forfait', pick_outs_ret: 'abandon',
  dr_pick_pre: d => `choisi avant le 1er match, le ${d}, puis figé`, dr_pick_late: d => `choisi avec les notes du début du tournoi, figé le ${d}`,
  dr_pick_wait: 'Notre favori : à venir', dr_size: n => `tableau de ${n}`, dr_now: 'mis à jour à l\'instant', dr_ago: h => `mis à jour il y a ${h} h`, dr_on: d => `mis à jour le ${d}`, dr_pick_wait_l: 'Notre favori : désigné dès que le tableau est complet (qualifiés placés), au plus tard au début du tournoi',
  dr_champ: n => `vainqueur : ${n}`, dr_start: d => `début le ${d}`, dr_load: 'Chargement du tableau…', dr_err: 'Ce tableau n\'a pas pu être chargé. Réessaie dans un instant.',
  dr_demo: () => `Aucun tableau n'est sorti en ce moment. Chaque ${D.circuit === 'wta' ? 'tableau WTA' : 'tableau ATP (et les Challengers)'} s'affiche ici tout seul dès le tirage, avec les chances de chaque joueur mises à jour après chaque match. En attendant, une démo rejouée : l'Open d'Australie 2026 comme si on était après le 3e tour.`,
  cal_draw: 'Tableau →',
  id_fb: '💡 Une idée, un bug, une remarque ? <b>Écris-nous ici : on lit tout et on répond.</b>',
  pd_hint: 'Clique sur une année ou un score pour voir le tableau complet.', pd_back: '← Retour', pd_link: 'Tableau complet de ce tournoi', pd_err: 'Ce tableau n\'a pas pu être chargé. Réessaie dans un instant.', pd_alone: 'Dans ce fichier d\'aperçu, seuls les tableaux du top 10 sont inclus : le vrai site les a tous.',
  pd_ko: 'Demies → Finale', pd_group: g => `Groupe ${g}`, pd_wl: 'V-D', pd_sets: 'Sets', pd_games: 'Jeux', pd_q: 'En vert : qualifiés pour les demies.', pd_all: 'Tableau', pd_qff: 'Quarts → Finale', pd_part: q => `Partie ${q}`, pd_bye: 'exempté', pd_f: 'Finale', pd_sf: 'Demies', pd_qf: 'Quarts', pd_r16: '8es', pd_rn: () => '', pd_rr: 'Poules', pd_win: 'Victoire', pd_loss: 'Défaite', pd_champ: 'Vainqueur :', pd_beat: 'bat',
  pd_meta: (d, n, rr) => rr ? `Semaine du ${d} · ${n} joueurs : poules, puis demies` : `Semaine du ${d} · tableau de ${n}`, pd_path: n => `Le parcours de ${n}`,
  pd_note: 'D\'après nos données de matchs (la même source que le reste du site) : chaque tour, chaque score, et les têtes de série [n]. Q = qualifié, WC = invité (wild card), LL = repêché (lucky loser), PR = classement protégé, SE = exemption spéciale. W/O = forfait, RET = abandon.',
  top10_t: 'Seeded Rating — top 10', rank_more: () => `Classement complet (${R.length} joueurs) →`,
  mv_t: n => n > 0 ? `+${n} place${n > 1 ? 's' : ''} en 7 jours` : n < 0 ? `${n} place${n < -1 ? 's' : ''} en 7 jours` : 'Même place qu’il y a 7 jours', mv_new: 'entrée', mv_new_t: 'Pas dans le classement il y a 7 jours', movers_t: 'Plus fortes évolutions — 30 derniers jours (top 100 Seeded)',
  nl_t: 'Newsletter', nl_txt: 'Les chances de titre dans ta boîte mail chaque soir de Grand Chelem.', nl_btn: 'S\'inscrire — gratuit',
  plus_txt: 'Simulateur « Et si ? » illimité, probabilités tour par tour pour chaque tournoi, alertes surprises, stats complètes des joueurs.<br><b>3 € / mois</b> · ou 5 € par Grand Chelem',
  pred_teaser: 'Qui gagne Sinner contre Alcaraz sur terre ? <a href="#predictor">Essaie →</a>',
  rating_t: 'Seeded Rating — ATP', rating_meta: 'Le vrai niveau, noté sur 100 · 10 points d\'écart ≈ 70 % de chances de gagner · 15 matchs ou plus sur 12 mois · <a href="#method">Comment c\'est calculé ?</a>',
  v_gen: 'Général', v_sv: 'Service', v_rt: 'Retour', sk_t: 'Service et retour (12 mois)',
  rmeta_sv: 'Part des points gagnés au service face à un retour moyen du circuit (corrigée du niveau des adversaires) · 12 derniers mois · <a href="#method/7">Comment c\'est calculé ?</a>',
  rmeta_rt: 'Part des points gagnés au retour face à un service moyen du circuit (corrigée du niveau des adversaires) · 12 derniers mois · <a href="#method/7">Comment c\'est calculé ?</a>',
  sk_miss: n => `${n} joueur${n > 1 ? 's' : ''} du classement n'apparai${n > 1 ? 'ssent' : 't'} pas ici : pas assez de points joués avec statistiques sur cette surface en 12 mois.`,
  h_sv: 'Service', h_rt: 'Retour', h_bps: 'Balles de break<br>sauvées', h_bpc: 'Balles de break<br>converties',
  sk_none: 'Pas assez de matchs avec statistiques sur les 12 derniers mois.', sk_empty: 'Personne n\'a encore joué assez de matchs avec statistiques sur cette surface en 12 mois.',
  sk_pl_note: 'Face à un adversaire moyen · <a href="#method/7">comment&nbsp;?</a>',
  all_surf: 'Toutes surfaces', hard: 'Dur', clay: 'Terre battue', grass: 'Gazon', indoor: 'Indoor', search: 'Chercher un joueur…',
  t_title: 'Open d\'Australie 2026 — probabilités par tour et de titre', t_meta: 'Démo rejouée · état après les huitièmes de finale · 50 000 tableaux simulés',
  t_note: 'Sur le vrai site, cette page a trois onglets (<b>Chances de titre</b> | <b>Tableau</b> avec les scores | <b>Et si ?</b>) : dans Et si ?, clique sur n\'importe quel joueur du tableau pour le faire gagner, et tout le tournoi est rejoué instantanément — ouvre <a href="australian-open-2026.html">australian-open-2026.html</a> pour l\'essayer (en anglais pour l\'instant).',
  atp_rk: 'Classement ATP', by_surf: 'Par surface', chart_t: 'Seeded Rating — 24 derniers mois', recent_t: 'Derniers matchs (12 mois)',
  odds_t: 'Matchs à venir · Seeded contre les bookmakers', odds_home_t: 'Seeded contre les bookmakers · plus gros désaccords',
  h_match: 'Match', h_seeded: 'Seeded', h_book: 'Bookmakers', h_gap: 'Écart', odds_dis: 'Désaccord', odds_demo: 'EXEMPLE — fausses cotes pour l\'aperçu',
  odds_first: 'chances du 1er joueur cité', odds_more: 'Tous les matchs à venir →',
  odds_none: 'Pas de cotes pour l\'instant. On relève les cotes des bookmakers pour les Grands Chelems, Masters 1000 et ATP 500.',
  odds_note: u => `Bookmakers = moyenne d'une quinzaine de bookmakers européens (sites offshore exclus), marge retirée. <b>Seeded n'utilise jamais les cotes</b> : notre modèle ne regarde que les résultats des matchs, donc être en désaccord avec le marché est normal — c'est tout l'intérêt. ${u ? 'Cotes relevées le ' + u + '. ' : ''}Clique sur un match pour l'ouvrir dans le comparateur.`,
  odds_resp: '18+ · Information, pas un conseil de pari. Jouer comporte des risques : endettement, isolement, dépendance. Pour être aidé : 09 74 75 13 13 (appel non surtaxé).',
  pred_mkt: (who, p, k, d, tr) => `📊 <b>Bookmakers</b> (${tr}) : ${who} <b>${p}</b> — moyenne de ${k} bookmakers, marge retirée. Écart avec Seeded : <b>${d}</b>.`,
  pts: d => `${d > 0 ? '+' : ''}${d} pts`,
  orec_h: d => `Seeded contre les bookmakers · bilan en direct${d ? ' (depuis le ' + d + ')' : ''}`,
  orec_none: n => `Pas encore de match terminé${n ? ` — ${n} match${n > 1 ? 's' : ''} en attente du résultat` : ''}. Notre proba et celle du marché sont enregistrées au même moment, avant chaque match couvert (Grands Chelems, Masters 1000, ATP 500) ; le résultat est vérifié ensuite.`,
  orec_small: n => `⚠ Échantillon encore petit (${n} match${n > 1 ? 's' : ''}) : trop tôt pour conclure — il faut plusieurs centaines de matchs.`,
  orec_fav: 'Bon favori', orec_ll: 'Log-loss (plus bas = mieux)', orec_dis: (n, k) => `Désaccords sur le favori : <b>${n}</b> — Seeded avait raison <b>${k}</b> fois, les bookmakers <b>${n - k}</b>.`,
  orec_last: 'Derniers matchs', h_winner2: 'Vainqueur', h_closer: 'Plus proche',
  orec_note: 'Les deux probabilités sont enregistrées au même moment, avant le match. Abandons et forfaits exclus. Le modèle n\'utilise jamais les cotes.',
  pl_search: () => `Chercher un joueur (top ${R.length})…`,
  nav_cal: 'Calendrier', cal_h: y => `Calendrier ATP ${y}`, cal_res_h: y => `ATP ${y} — résultats`, cal_next: y => `Saison ${y}`, cal_past: y => `Résultats ${y}`,
  cal_meta: 'Date = semaine du tournoi (calendrier officiel ATP, janvier 2026). Favori = meilleur joueur Seeded du tableau, désigné dès que le tableau est complet puis figé. Les chances en direct sont sur la page Tableaux.',
  cal_fav: 'Favori :',
  cal_res_meta: 'Tous les tournois de la saison : vainqueur, finale, et la place du vainqueur parmi nos favoris d\'avant-tournoi (note + rythme sur 14 jours, exactement comme dans nos prédictions).',
  cc_all: 'Tous', cc_big: 'Grands Chelems et Masters', h_cat: 'Catégorie', h_surf2: 'Surface', h_favs: 'Favori Seeded (surface)', h_final: 'Finale',
  h_ourfav: 'Notre favori', h_winrk: 'Rang Seeded du vainqueur', tbc: 'à confirmer', cat: c => ({G: 'Grand Chelem', M: 'Masters 1000', F: 'ATP Finals', '500': 'ATP 500', '250': 'ATP 250', C: 'Challenger'})[c] || c,
  cal_noC: 'Le calendrier Challenger 2027 est publié par l\'ATP en plusieurs fois : bientôt ici.',
  cal_none: 'Le calendrier 2027 arrive très bientôt.',
  cal_chNote: (upto, v) => `L'ATP publie le calendrier Challenger 2027 en plusieurs fois : pour l'instant, les tournois jusqu'à la semaine du ${upto}${v ? ' (version ATP du ' + v + ')' : ''}. La suite sera ajoutée au fur et à mesure.`,
  cal_sum_ch: n => `<b>${n}</b> Challengers annoncés pour l'instant en 2027.`,
  cal_sum_chW: n => `<b>${n}</b> tournois WTA 125 annoncés pour l'instant en 2027.`, cal_noCW: 'Le calendrier WTA 125 2027 est publié par la WTA en plusieurs fois : bientôt ici.',
  cal_chNoteW: (upto, v) => `La WTA publie le calendrier WTA 125 2027 en plusieurs fois : pour l'instant, les tournois jusqu'à la semaine du ${upto} (calendrier officiel WTA${v ? ', relevé le ' + v : ''}). La suite sera ajoutée dès sa publication.`,
  surf2: c => ({H: 'Dur', IH: 'Indoor', CL: 'Terre battue', G: 'Gazon'})[c], cal_more: 'Tout le calendrier →',
  um_t: 'Matchs', um_meta: 'Tous les matchs dont les deux joueurs sont connus, dans les tableaux que nous suivons (circuit principal et Challengers), avec les chances Seeded de chacun. Le chiffre des bookmakers est affiché quand on l\'a, pour info. Jours et heures pas encore connus pour les Challengers. Mis à jour à chaque nouveau résultat reçu (en général quelques heures après le match).',
  um_none: 'Aucun match à venir dans nos tableaux pour l\'instant. Ils apparaissent dès qu\'un tableau est tiré (la saison 2027 démarre dans les derniers jours de décembre).',
  um_all: 'Tous', um_main: 'Circuit principal', um_ch: 'Challengers', um_q: 'Qualifié', um_tbd: 'jour à confirmer', um_mkt: p => `bookmakers ${p}`,
  um_full: 'Analyse complète →', um_draw: 'Tableau →', um_pick: 'Pronostiquer →', um_n: n => `${n} match${n > 1 ? 's' : ''}`,
  um_up: n => `À venir (${n})`, um_up_s: 'dans les tableaux en cours', um_prev: 'jour précédent', um_next: 'jour suivant', um_today: 'Aujourd\'hui', um_yday: 'Hier', um_yday2: 'Avant-hier', um_won: n => `gagné par ${n}`,
  um_pmeta: since => `Tous les matchs terminés des tableaux que nous suivons, avec les chances Seeded <b>enregistrées avant le match</b> (figées dès que les deux joueurs sont connus, jamais modifiées ensuite). ${umIc('ok')} notre favori a gagné · ${umIc('ko')} notre favori a perdu · ${umIc('na')} abandon ou forfait, non compté.` + (since ? ` Suivi depuis le ${since}.` : ''),
  um_sum: (d, ok, n, r) => `<b>${d}</b> : <span class="okm">${ok} bon${ok > 1 ? 's' : ''} pronostic${ok > 1 ? 's' : ''}</span> sur ${n} (${n ? Math.round(100 * ok / n) : 0} %)` + (r ? ` · ${r} abandon${r > 1 ? 's' : ''} ou forfait${r > 1 ? 's' : ''} non compté${r > 1 ? 's' : ''}` : ''),
  um_pnone: 'Aucun match terminé ce jour-là dans nos tableaux.',
  um_t_all: 'Tout', um_t_res: n => `Terminés (${n})`, um_t_up: n => `À jouer (${n})`, um_h_res: n => `Terminés aujourd'hui (${n})`, um_rnone: 'Aucun match terminé pour l\'instant aujourd\'hui.',
  um_upnote: 'Pas d\'ordre de jeu pour les Challengers : certains de ces matchs se joueront demain.',
  um_late: n => `Résultat en attente (${n})`, um_latenote: 'Le tournoi devrait être fini, mais notre source n\'a pas encore envoyé le résultat : il arrive en général dans la nuit.',
  hm_t: 'Matchs à venir', hm_more: 'Tous les matchs à venir →', home_next_t: 'Prochains tournois',
  cal_sum_next: (n, b, nx) => `<b>${n}</b> tournois, dont <b>${b}</b> Grands Chelems et Masters 1000.` + (nx ? `<br>Prochain : <b>${nx}</b>.` : '') + '<br>Les chances de titre Seeded sont publiées dès la sortie de chaque tableau.',
  cal_sum_past: (n, f, t3) => `<b>${n}</b> tournois terminés.<br>Notre favori d\'avant-tournoi en a gagné <b>${f}</b> ; le vainqueur était dans notre top 3 pour <b>${t3}</b> d\'entre eux.<br><span class="meta">Le favori d\'un 250 ou d\'un 500 n\'a souvent que 20 à 35 % de chances de titre : quelques victoires sur beaucoup de tournois, c\'est normal.</span>`,
  wrk: (k, n) => k == null ? '–' : k === 1 ? '<b class="up">favori</b>' : `n°${k} / ${n}`, live_t: 'en cours',
  sf_h: s => `${s} — Seeded Rating`, sf_meta_in: 'Indoor = dur en salle (Paris, Vienne, Bâle, les ATP Finals…). La note indoor mélange la note sur dur et la note sur les seuls matchs en salle. Spécialité = places gagnées (ou perdues) par rapport au classement Seeded général.', sf_meta: 'Notes sur cette surface (les matchs récents joués dessus comptent double). Spécialité = places gagnées (ou perdues) par rapport au classement Seeded général.', h_allrk: 'Rang général',
  sf_top_t: s => `Top 50 sur ${s.toLowerCase()}`, h_srt: 'Surface', h_all: 'Générale', h_spec: 'Spécialité',
  sf_spec_t: 'Spécialistes (top 100 Seeded)', sf_spec_note: 'Ceux qui gagnent le plus de places sur cette surface par rapport au classement général.',
  sf_next_t: 'Prochains tournois sur cette surface', sf_titles_t: y => `Titres ATP ${y} sur cette surface`, sf_links: 'Pages surface :', sf_none: 'Aucun tournoi sur cette surface pour l\'instant.', pl_cmp: 'Comparer avec un autre joueur →', pl_12m: '12 derniers mois',
  pl_titles: n => `${n} titre${n > 1 ? 's' : ''}`, pl_vs10: (w, l) => `${w}-${l} contre le top 10`, pl_age: a => `${a} ans`,
  pl_hand: h => h === 'L' ? 'gaucher' : 'droitier', pl_rhythm: n => `${n} match${n > 1 ? 's' : ''} sur les 14 derniers jours`,
  pl_rb: 'a abandonné lors de son dernier match (petit malus au prochain)', rb_line: n => `${n} a abandonné lors de son dernier match : petit malus pour ce match <a href="#method/4">(?)</a>`,
  pl_surf_t: 'Bilan — 12 derniers mois', h_wl: 'V-D', h_wpct: '% vict.', pl_all: 'Tous les matchs', pl_main: 'Circuit principal (hors Challengers et qualifs)',
  pl_top10: 'Contre le top 10 (classement ATP du moment)', pl_best: 'Plus belle victoire — 12 derniers mois', pl_nobest: 'Aucune victoire sur les 12 derniers mois.',
  pl_best_txt: (o, n, tr, rd, d) => `${o} <span class="meta">(noté ${n})</span><br>${tr} · ${rd} · ${d}`, pl_d30: d => `30 jours : ${d}`,
  recent_note: 'Points gagnés = part de tous les points du match remportés par le joueur (le cœur du Seeded Rating). ≈ = date estimée d\'après le tour (notre source ne donne parfois que la date de début du tournoi).',
  d_est: 'Date estimée d\'après le tour : notre source ne donne que la date de début de ce tournoi',
  na_h: c => c === 'wta' ? 'Billie Jean King Cup' : 'Coupe Davis', na_btn: c => c === 'wta' ? '🏆 Billie Jean King Cup' : '🏆 Coupe Davis',
  na_meta: c => c === 'wta' ? '2027 : qualifications les 9 et 10 avril, Final 8 aux États-Unis (ville et dates à annoncer), play-offs en novembre.' : '2027 : qualifications en février et en septembre, Final 8 à Bologne en novembre (dates exactes à confirmer).',
  na_sim_t: 'Simuler une rencontre', na_f_fin: 'Phase finale (2 simples + 1 double)', na_f_qual: 'Qualifications (4 simples + 1 double)',
  na_s1: 'Simple n°1', na_s2: 'Simple n°2', na_dbl: 'Double', na_rub_t: 'Match', na_dbl_lbl: 'Double',
  na_note: 'Chaque simple utilise le Seeded Rating sur la surface choisie ; le double utilise la moyenne des notes des deux joueurs qui le jouent (nous n\'avons pas de note de double). Par défaut, les deux meilleurs joueurs du pays sur la surface ; change-les quand les équipes sont annoncées.',
  na_rank_t: 'Les nations les plus fortes (Seeded)', na_rank_note: n => `Note d'équipe = moyenne des deux meilleurs joueurs du pays sur la surface (top ${n} Seeded seulement). La Russie et la Biélorussie sont suspendues des compétitions par équipes.`,
  na_team: 'Équipe', na_p1: 'N°1', na_p2: 'N°2', na_ties_t: 'Rencontres des 12 derniers mois',
  na_next_t: 'Coupe Davis 2027 — qualifications', na_next_m: '1er tour · 5-7 février 2027 · jours exacts (5-6 ou 6-7) et surface choisis par le pays qui reçoit, affichés dès l\'annonce · le pays qui reçoit est cité en premier',
  na_next_note: 'Chances Seeded sur la surface annoncée par le pays qui reçoit (sur dur tant qu\'elle n\'est pas connue), avec les deux meilleurs joueurs de chaque pays : les équipes (annoncées environ 28 jours avant) peuvent beaucoup changer la donne. « pas assez de données » : moins de deux joueurs classés chez nous pour l\'un des pays. Touche une rencontre pour l\'ouvrir dans le simulateur.',
  na_next_na: 'pas assez de données', na_next_bye: c => `${c} : exemptée du 1er tour, entre au 2e tour (17-19 sept. 2027) contre le vainqueur de Japon–Hongrie.`,
  na_next_wc: c => `${c} : équipe déjà qualifiée pour le Final 8, en tant que pays hôte.`,
  na_r2_t: d => `2e tour · ${d}`, na_r2_m: c => `Affiches fixées par le tirage ; pays qui reçoit pas encore connu (il choisira les jours exacts). ${c}, finaliste 2026, est exemptée du 1er tour. Les 7 vainqueurs rejoignent l'Italie au Final 8 à Bologne (dates à confirmer).`, cal_tbcd: 'jours exacts à confirmer',
  na_ties_note: 'Simples seulement (notre source n\'a pas les doubles) : une rencontre à 1-1 s\'est jouée au double.', na_none: 'Aucune rencontre dans nos données sur les 12 derniers mois.',
  na_singles: (a, b) => `${a}-${b} en simples`, na_bt: 'bat',
  ev_back: '← Calendrier', ev_holder: 'Tenant du titre', ev_most: 'Le plus titré depuis 1990', ev_editions: 'Finales dans nos données',
  ev_list_t: 'Palmarès du tournoi', ev_most_t: 'Les plus titrés', ev_ctry_t: 'Titres par pays', h_champ: 'Vainqueur', h_finalist: 'Finaliste', h_titles: 'Titres',
  ev_meta: d => `Édition ${CALY} : ${d}`, ev_since: y => `depuis ${y}`, ev_tie: n => `${n} ex æquo`, ev_none2: 'Personne ne l\'a gagné deux fois depuis 1990.',
  ev_none: 'Pas encore d\'historique pour ce tournoi dans nos données.', ev_last: (y, s) => `${y} · finale : ${s}`, ev_link: 'Historique du tournoi',
  ev_note: 'Clique sur une année ou un score pour voir le tableau complet. Finales depuis 1990, avec les mêmes données de matchs que le reste du site. Un tournoi qui a changé de nom, de ville, de surface ou de catégorie garde ici un seul palmarès (la colonne Surface le montre).',
  fi_t: 'Fiche du joueur', fi_born: 'Naissance', fi_bday: 'Joyeux anniversaire ! 🎂', fi_ctry: 'Pays', fi_res: 'Résidence', fi_body: 'Taille / poids', fi_plays: 'Jeu',
  fi_coach: 'Entraîneur', fi_pro: 'Pro depuis', fi_best: 'Meilleur classement', fi_titles: 'Titres', fi_car: 'Bilan en carrière', fi_age: a => `${a} ans`,
  fi_best_v: (r, d) => `n°${r} <span class="meta" style="margin:0">(atteint pour la première fois en ${d})</span>`, fi_car_v: (w, l) => `${w}-${l} <span class="meta" style="margin:0">(circuit principal depuis 1990)</span>`,
  fi_src: has => 'Classement, titres et bilan : nos données de matchs (depuis 1990).' + (has ? ' Fiche : Matchstat.' : ' Fiche complète (date de naissance, revers, entraîneur…) en cours de récupération, elle arrive dans les prochains jours.'),
  fi_plays_v: p => p.replace(/Right-Handed/i, 'droitier').replace(/Left-Handed/i, 'gaucher').replace(/Two-Handed Backhand/i, 'revers à deux mains').replace(/One-Handed Backhand/i, 'revers à une main'),
  fi_r: 'Droitier', fi_l: 'Gaucher',
  pal_t: 'Palmarès', pal_tab_w: n => `Titres (${n})`, pal_tab_l: n => `Finales perdues (${n})`, pal_tab_c: n => `Titres Challenger (${n})`,
  pal_none: 'Aucun titre pour l\'instant.', pal_none_l: 'Aucune finale perdue.', pal_more: n => `Tout afficher (${n})`, pal_less: 'Réduire',
  h_year: 'Année', h_fin_w: 'Finale contre', h_fin_l: 'Battu par', carpet: 'Moquette',
  pal_sum: (n, l) => `<b>${n}</b> titre${n > 1 ? 's' : ''} · ${l} finale${l > 1 ? 's' : ''} perdue${l > 1 ? 's' : ''}`,
  pal_note: wta => 'Depuis 1990 · finales du circuit principal (hors épreuves par équipes et exhibitions) · titres gagnés sur abandon ou forfait compris.' + (wta ? (D.wx ? ' Les titres WTA 125 et ITF ne sont pas comptés.' : ' Les WTA 125 et ITF ne sont pas dans nos données.') : ''),
  pcat: (c, n, k) => ({G: k > 1 ? 'Grands Chelems' : 'Grand Chelem', O: k ? 'or olympique' : 'JO', M: 'Masters 1000', C: 'Challenger', PM: 'Premier Mandatory', P5: 'Premier 5', P: 'Premier', I: 'International', T1: 'Tier I', T2: 'Tier II', T3: 'Tier III', T4: 'Tier IV', T5: 'Tier V', W: 'WTA'})[c],
  pl_plus_t: 'Seeded+ · stats joueur', pl_plus: '🔒 Profil service / retour, stats sur les points importants',
  pred_meta: 'Choisis deux joueurs et une surface — calculé avec le Seeded Rating (vraies données)', bo3: '2 sets gagnants', bo5: '3 sets gagnants',
  rec_meta: 'Chaque chiffre publié avant le tournoi, vérifié après. Sans rien cacher.',
  rec_t1: 'Grands Chelems 2024-2026 : nos probabilités avant le tournoi', rec_t2: () => `Calibration (${F.n_slams_calib} Grands Chelems)`, rec_calib_note: 'Quand on annonce X %, ça arrive environ X % du temps.',
  foot: 'SEEDED · le tennis en chiffres · <a href="#about">À propos</a> · <a href="#method">Méthodologie</a> · <a href="javascript:fbToggle(true)">Contact</a> (<a class="mailto"></a>) · <a class="mailto" data-s="Publicité sur Seeded" data-keep="1">Annoncer chez nous</a> · <a href="#legal">Mentions légales</a> · <a href="#privacy">Confidentialité</a><br><a href="https://tennismylife.org" target="_blank" rel="noopener">Tennis data provided by TennisMyLife</a> · classement officiel, fiches, tableaux' + (typeof D !== 'undefined' && D.wx ? ', résultats WTA 125 et ITF' : '') + ' : Matchstat. Seeded est un projet indépendant, sans lien avec l\'ATP. Pas un conseil de paris.',
  mock: 'MAQUETTE — vraies données, mise en page à discuter',
  fb_btn: '💬 Ton avis · une idée ?', fb_title: 'Ton avis aide Seeded à progresser', fb_alt: u => `Le formulaire ne s'affiche pas ? <a href="${u}" target="_blank" rel="noopener">Ouvre-le dans un nouvel onglet</a>`,
  h_trend: 'Tendance (6 mois)', spark_tip: (a, b) => `Il y a 6 mois : ${a} → aujourd'hui : ${b}`,
  h_player: 'Joueur', h_ctry: 'Pays', h_rating: 'Note', h_gap: 'Écart', h_30: '30 jours', h_30s: '30 j', h_rising: 'En hausse', h_falling: 'En baisse',
  h_qf: '1/4', h_sf: '1/2', h_f: 'Finale', h_win: 'Titre', h_upset: 'Alerte surprise', h_date: 'Date', h_tourn: 'Tournoi', h_rd: 'Tour', h_opp: 'Adversaire',
  h_opprt: 'Note adv.', h_score: 'Score', h_pts: 'Points gagnés', h_dur: 'Durée',
  pl_dur: (a3, n3, a5, n5) => 'Durée moyenne d\'un match (matchs terminés, 12 mois) : ' + [a3 && `<b>${a3}</b> en 2 sets gagnants (${n3} matchs)`, a5 && `<b>${a5}</b> en 3 sets gagnants (${n5} matchs)`].filter(Boolean).join(' · '),
  cmp_dur: bo => `Durée moyenne d'un match (${bo === '5' ? '3 sets gagnants' : '2 sets gagnants'})`, h_champ: 'Vainqueur', h_odds: 'Nos chances', h_ourrk: 'Notre rang', h_fav: 'Notre favori n°1',
  h_said: 'On annonçait', h_exp: 'Titres attendus', h_act: 'Titres réels',
  inactive: 'inactif', last_match: 'dernier match le', under: n => `Sous-coté de ${n} places`, over: n => `Surcoté de ${n} places`, inline: 'Conforme à son niveau',
  win: 'V', loss: 'D', grid_t: s => `Face-à-face du top 8 — chances que le joueur en ligne batte le joueur en colonne (${s}, 2 sets gagnants)`,
  pred_exp: (s, a, av, b, bv, g) => `Note ${s.toLowerCase()} : ${a} <b>${av}</b> contre ${b} <b>${bv}</b> (écart de ${g} points).`,
  young_line: (who, d) => `Âge et tendance récente : <b>+${d} pour ${who}</b> <a href="#method">(?)</a>`,
  unc_line: (who, d, un) => `Fiabilité des notes : <b>−${d} pour ${who}</b> (note de ${un} moins sûre : peu de matchs récents ou pause) <a href="#method">(?)</a>`,
  rhythm_line: (who, d, an, a, bn, b) => `Rythme : ${an} ${a} match${a > 1 ? 's' : ''} sur les 14 derniers jours, ${bn} ${b}` + (who ? ` → <b>+${d} pour ${who}</b>` : ' → effet négligeable') + ' <a href="#method">(?)</a>',
  pred_lock: 'Le face-à-face est affiché pour info : on l\'a testé, et l\'ajouter n\'améliore pas nos prédictions (log-loss 0,6043 → 0,6042 sur les matchs 2023-26).',
  h2h_t: 'Face-à-face', on_surf: s => `Sur ${s.toLowerCase()}`, last_meet: 'Dernier match', never: 'Ils ne se sont jamais affrontés (circuit, Challenger ou qualifs).',
  form_t: '10 derniers matchs', rec: (w, l) => `${w} V – ${l} D`, trend: '30 derniers jours', srank: 'Rang Seeded', atprank: 'Classement ATP', rk_off: d => `Classement ATP officiel du ${d}`, rk_off_pl: d => `classement officiel du ${d}`, rk_old: d => `Classement ATP à son dernier match (${d}) : il a pu changer depuis`, rk_old_pl: d => `rang à son dernier match, le ${d} — il a pu changer depuis`, surf_rt: s => `Note ${s.toLowerCase()}`,
  won: n => `victoire ${/^[aeiouyhéèêâîôû]/i.test(n) ? "d'" : 'de '}${n}`, all_meet: 'Toutes les confrontations', h_date2: 'Date', h_surf: 'Surface', h_winner: 'Vainqueur', more: n => `+ ${n} plus anciennes`,
  tour: x => ({'Australian Open': 'Open d\'Australie', 'Roland Garros': 'Roland-Garros', 'Paris Masters': 'Masters de Paris',
               'Indian Wells Masters': 'Indian Wells', 'Miami Masters': 'Miami', 'Monte Carlo Masters': 'Monte-Carlo',
               'Madrid Masters': 'Madrid', 'Rome Masters': 'Rome', 'Canada Masters': 'Canada', 'Cincinnati Masters': 'Cincinnati',
               'Shanghai Masters': 'Shanghai', 'Monte Carlo': 'Monte-Carlo', 'Bucharest': 'Bucarest', 'Geneva': 'Genève', 'Hamburg': 'Hambourg', 'Barcelona': 'Barcelone',
               'Vienna': 'Vienne', 'Brussels': 'Bruxelles', 'Basel': 'Bâle', 'Beijing': 'Pékin', 'Kitzbuhel': 'Kitzbühel', 'Bastad': 'Båstad',
               'Mallorca': 'Majorque', "'s-Hertogenbosch": 'Bois-le-Duc', 'Queen\'s Club': 'Queen\'s', 'Washington': 'Washington', 'Copenhagen': 'Copenhague'})[x] || x,
  round: x => ({R128: '64es', R64: '32es', R32: '16es', R16: '8es', QF: '1/4', SF: '1/2', F: 'F', RR: 'Poules', BR: '3e place'})[x] || x,
  nav_contest: 'Concours', ct_h: 'Battez le modèle', ct_meta: "Trouve le vainqueur de chaque match. Moins Seeded croyait en ton joueur, plus ça rapporte.",
  ct_how: `<b>Comment jouer</b><ol style="margin:4px 0 0 18px;padding:0"><li>Clique sur le joueur que tu vois gagner (modifiable jusqu'au début du match).</li><li>Bon choix : tu gagnes les points affichés sur le bouton. Plus ton joueur était outsider pour Seeded, plus ça rapporte (favori à 80 % → 13 pts, outsider à 20 % → 50 pts).</li><li>Mauvais choix : 0 point. Seeded joue toujours son favori : finis devant lui !</li></ol>`,
  lg_h: 'Ligues privées', lg_all: 'Général', lg_intro: 'Joue contre tes potes : crée une ligue, envoie-leur le code, et vous avez votre classement rien qu\'à vous (mêmes points que le général).',
  lg_need: 'Choisis d\'abord un pseudo (en haut de la page) pour créer ou rejoindre une ligue.', lg_members: n => `${n} membre${n > 1 ? 's' : ''}`, lg_owner: 'créée par toi',
  lg_invite: 'Inviter', lg_copied: 'Lien copié ✓', lg_copy_hint: 'Copie ce lien et envoie-le à tes amis :', lg_leave: 'quitter', lg_delete: 'supprimer',
  lg_conf_leave: 'Quitter cette ligue ? Tes points restent dans le classement général.', lg_conf_del: 'Supprimer cette ligue pour tous ses membres ? Leurs points restent dans le classement général.',
  lg_name_ph: 'Nom de la ligue', lg_bot: 'ajouter Seeded 🤖', lg_create: 'Créer', lg_code_ph: 'Code', lg_join_btn: 'Rejoindre',
  lg_created: (n, c) => `Ligue « ${n} » créée ✓ Son code : <b>${c}</b> — clique sur « Inviter » pour l\'envoyer.`,
  lg_invited: (n, o, k) => `Tu es invité dans la ligue « ${n} » (créée par ${o}, ${k} membre${k > 1 ? 's' : ''}).`, lg_unknown: c => `Aucune ligue avec le code ${c}.`,
  lg_note: 'Seulement les membres de la ligue (+ Seeded si la ligue l\'a ajouté). Mêmes points que le classement général, sur tous les matchs terminés.',
  lg_share_txt: (n, c) => `Rejoins ma ligue « ${n} » sur Seeded et essaie de me battre (et le modèle aussi) ! Code : ${c}`,
  lg_e_code: 'Code inconnu (6 lettres/chiffres).', lg_e_full: 'Cette ligue est pleine (200 membres).', lg_e_many: 'Trop de ligues (20 rejointes / 10 créées au maximum).', lg_e_name: 'Nom de la ligue : 3 à 30 caractères.',
  ct_open_h: 'Matchs ouverts', ct_done_h: 'Matchs commencés et terminés', ct_lead_h: 'Classement',
  ct_off: 'Le concours ouvre bientôt.', ct_err: 'Impossible de joindre le concours pour le moment. Réessaie dans un instant.',
  ct_pseudo: 'Choisis un pseudo pour jouer (3 à 20 lettres, chiffres, . _ -). Pas de compte, pas d\'e-mail.', ct_go: 'Jouer', ct_you: n => `Tu joues sous le pseudo <b>${n}</b>`, ct_change: 'changer',
  ct_taken: 'Ce pseudo est déjà pris.', ct_reserved: '« Seeded » est le nom du modèle : choisis un autre pseudo.', ct_badpseudo: '3 à 20 caractères : lettres, chiffres, . _ -',
  ct_none_open: "Aucun match ouvert pour l'instant. Les matchs apparaissent dès que les bookmakers les cotent (Grands Chelems, 1000 et 500, en général 1 à 2 jours avant). Prochain rendez-vous : la saison 2027, début janvier.",
  ct_none_done: 'Aucun match joué pour l\'instant.', ct_closes: d => `🔒 ferme ${d}`, ct_save: 'Enregistrer', ct_saved: '✓ enregistré', ct_pick: 'Ton choix', ct_tap: 'Clique sur ton vainqueur', ct_closed: 'Ce match a commencé : les pronostics sont fermés.', ct_need: 'Choisis d\'abord un pseudo (au-dessus).',
  ct_mine: (p, s) => `Toi : ${p}` + (s ? ` · Seeded : ${s}` : ''), ct_res: w => `Victoire ${/^[AEIOUYÉÈH]/i.test(w) ? "d'" : 'de '}${w}`, ct_pts: (m, s) => `toi <b>${m}</b> · Seeded <b>${s}</b>`, ct_nopick: 'pas de pronostic',
  ct_all: 'Voir les pronostics de tous', ct_nobody: 'Personne n\'a joué ce match.', ct_live: 'en cours', ct_void: 'annulé (forfait / abandon) : ne compte pas',
  ct_avg: 'Tes points', ct_model: '🤖 Seeded', ct_n: 'Matchs', ct_rank: 'Ton rang', ct_lead_none: 'Le classement démarre avec le premier match terminé.', ct_lead_note: 'Total des points sur les matchs terminés. Clique sur un pseudo pour voir ses pronostics.',
  ct_pl_h: n => `Pronostics de ${n}`, ct_pl_none: 'Aucun pronostic sur un match commencé pour l\'instant.',
  sh_btn: '📤 Partager ce visuel', sh_t: 'Partager ce visuel', sh_go: 'Partager…', sh_dl: "Télécharger l'image", sh_cp: 'Copier le lien', sh_cpd: 'Lien copié ✓',
  sh_hint: "Poste l'image sur Instagram, X, WhatsApp… Le lien ramène directement sur cette page.", sh_win: 'de chances de gagner',
  sh_surf: s => `Sur ${s.toLowerCase()}`, sh_rank: (s, a) => `Seeded n°${s}` + (a ? `  ·  ATP n°${a}` : ''), sh_12m: 'sur 12 mois', sh_titles: n => `${n} titre${n > 1 ? 's' : ''}`,
  sh_title_odds: 'Chances de titre', sh_h2h: 'Face-à-face', sh_by: 'Seeded Rating par surface', sh_est: 'Estimation Seeded · pas un conseil de pari',
  sh_scen: 'Scénario « Et si ? »',
  nav_arch: 'Archives', rec_arch: 'Voir toutes les prédictions archivées avant les matchs →',
  ps_h: 'Tournois passés', ps_link: 'Tournois passés →', ps_meta: 'Tous les tournois terminés, avec leur tableau complet. Clique sur un tournoi pour ouvrir son tableau.',
  ps_q: 'Tournoi, vainqueur ou finaliste…', ps_all: 'Tous', ps_alls: 'Toutes surfaces', ps_week: (d, n) => `Semaine du ${d} · ${n} tournoi${n > 1 ? 's' : ''}`,
  ps_win: 'Vainqueur', ps_run: 'Finaliste', ps_fin: 'Finale', ps_fav: 'Notre favori', ps_none: 'Aucun tournoi pour ces filtres.', ps_load: 'Chargement…', ps_err: 'Impossible de charger cette saison.',
  ps_more: n => `Voir ${n} de plus`, ps_n: n => `${n} tournoi${n > 1 ? 's' : ''}`, ps_fav_note: 'Notre favori : désigné quand le tableau est complet, jamais changé ensuite (✓ il a gagné le titre, ✗ il a perdu). Seulement depuis décembre 2026.', ps_new: 'nouveau',
  arc_meta: 'Chaque prédiction Seeded est enregistrée <b>avant</b> le match ou le tournoi, avec sa date, et n\'est jamais modifiée ensuite. Seul le résultat vient s\'ajouter une fois connu.',
  arc_proof: u => ` La preuve : les fichiers d'archives sont publics, et leur <a href="${u}" target="_blank" rel="noopener">historique sur GitHub</a> montre la date de chaque enregistrement.`,
  arc_rec_h: 'Bilan en direct', arc_cf_h: 'Favoris Seeded annoncés dans le Calendrier', arc_cf_none: 'Les premiers favoris seront désignés dès que les tableaux des premiers tournois 2027 seront complets, puis figés jusqu\'à la fin de chaque tournoi.', arc_t_h: 'Tournois — chances de titre avant chaque tour', arc_m_h: 'Matchs — notre proba avant le match',
  arc_rec: (n, acc, pend, since) => `Depuis le ${since} : <b>${n}</b> match${n > 1 ? 's' : ''} terminé${n > 1 ? 's' : ''} archivé${n > 1 ? 's' : ''}, notre favori a gagné <b>${acc}</b>.` + (pend ? ` ${pend} en attente du résultat.` : ''),
  arc_rec_none: (pend, since) => `Pas encore de match terminé${since ? ' (archives ouvertes le ' + since + ')' : ''}.` + (pend ? ` <b>${pend}</b> prédiction${pend > 1 ? 's' : ''} en attente du résultat.` : '') + ' Les tournois complets sont archivés à partir du tirage de l\'Open d\'Australie 2027.',
  arc_small: 'Encore très peu de matchs : ce pourcentage ne voudra vraiment dire quelque chose qu\'après quelques centaines.',
  arc_demo: (n, acc) => `<span class="tag demo" style="margin:0">EXEMPLE</span> Les vrais tournois apparaîtront ici à partir de janvier 2027. En attendant, voici à quoi ressemblera la page, avec l'Open d'Australie 2026 : ${n} matchs, notre favori a gagné ${acc}. Cet exemple ne compte pas dans le bilan en direct.`,
  arc_demo_tag: 'EXEMPLE',
  arc_stage: x => x === 'before' ? 'Avant le 1er match' : `Après les ${T.fr.round(x)}`,
  h_stage: 'Étape', h_wchances: w => `Chances de ${w}`, h_saved: 'Enregistré', h_res: 'Résultat', arc_pend: 'en attente',
  arc_win: (w, rk, p) => `Vainqueur : <b>${w}</b>` + (rk ? ` — notre favori n°${rk} avant le 1er match (${p})` : ''),
  arc_live: 'En cours', arc_leg: 'Seeded = les chances de notre favori (en gras). ✓ = notre favori a gagné, ✗ = il a perdu. Un favori sorti sur forfait ou abandon une fois le tournoi commencé n\'est pas compté ; s\'il déclare forfait avant le début du tournoi, il est remplacé.', af_all: 'Tous', af_pend: 'En attente', af_done: 'Terminés', arc_more: n => `Voir ${n} de plus`, arc_none_t: 'Aucun tournoi archivé pour l\'instant.',
 }
};
let L = 'en';
try { L = localStorage.getItem('seeded_lang') || (navigator.language || 'en').startsWith('fr') && 'fr' || 'en'; } catch (e) {}
if (/[?&]lang=fr/.test(location.search)) L = 'fr';
const CIRCUIT = '__CIRCUIT__', TL = CIRCUIT === 'wta' ? 'WTA' : 'ATP';
// point 12 (référencement bilingue, 7/12/2026) : une adresse par langue (anglais = /, français = /fr/). La langue vient de l'adresse ;
// 1re visite sur l'adresse anglaise avec un navigateur en français (ou choix FR gardé, ou ?lang=fr) → envoyé sur /fr/, même page.
// PAGE_L vide = fichier autonome (aperçu) : langue choisie dans la page, comme avant.
const PAGE_L = '__PAGEL__';
if (PAGE_L) {
  L = PAGE_L;
  if (PAGE_L === 'en') {
    let want = null; try { want = localStorage.getItem('seeded_lang'); } catch (e) {}
    if (!want) want = (navigator.language || 'en').toLowerCase().startsWith('fr') ? 'fr' : 'en';
    if (/[?&]lang=fr/.test(location.search)) want = 'fr';
    if (want === 'fr') location.replace('/fr/' + (CIRCUIT === 'wta' ? 'wta.html' : '') + location.hash);
  }
}
const langUrl = l => (l === 'fr' ? '/fr/' : '/') + (CIRCUIT === 'wta' ? 'wta.html' : '');
if (CIRCUIT === 'wta') {
  const W = {
    en: x => (typeof D !== 'undefined' && D.wx ? x.replace(/\bChallenger\b(?! ?20\d\d)(?!s)/g, 'WTA 125 / ITF') : x).replace(/10 points ≈ 70% chance/g, '10 points ≈ 67% chance').replace(/Slams &amp; Masters( 1000)?/g, 'Slams &amp; WTA 1000').replace(/Masters 1000/g, 'WTA 1000').replace(/\bATP\b/g, 'WTA')
              .replace(/\bhim\b/g, 'her').replace(/\bhis\b/g, 'her').replace(/\bhe\b/g, 'she').replace(/\bHe\b/g, 'She'),
    fr: x => (typeof D !== 'undefined' && D.wx ? x.replace(/\bChallenger\b(?! ?20\d\d)(?!s)/g, 'WTA 125 / ITF') : x).replace(/10 points d'écart ≈ 70 % de chances/g, '10 points d\'écart ≈ 67 % de chances').replace(/Grands Chelems et Masters( 1000)?/g, 'Grands Chelems et WTA 1000').replace(/Masters 1000/g, 'WTA 1000').replace(/\bATP\b/g, 'WTA').replace(/\b([Ll])'WTA\b/g, (m, l) => (l === 'L' ? 'La' : 'la') + ' WTA')
              .replace(/Le plus sous-coté/g, 'La plus sous-cotée').replace(/le plus sous-coté/g, 'la plus sous-cotée').replace(/le plus sur-coté/g, 'la plus sur-cotée').replace(/Ceux qui/g, 'Celles qui').replace(/le mieux classé\b/g, 'la mieux classée')
              .replace(/un autre joueur/g, 'une autre joueuse').replace(/le 1er joueur/g, 'la 1re joueuse').replace(/du joueur/g, 'de la joueuse')
              .replace(/\b([Tt])on joueur\b/g, (m, x) => x + 'a joueuse').replace(/\b([Ss])on favori\b/g, (m, x) => x + 'a favorite').replace(/au joueur/g, 'à la joueuse').replace(/\b([Ll])e joueur\b/g, (m, l) => (l === 'L' ? 'L' : 'l') + 'a joueuse')
              .replace(/\b([Uu])n joueur\b/g, (m, u) => u + 'ne joueuse').replace(/\bjoueurs\b/g, 'joueuses').replace(/\bmeilleurs joueuses\b/g, 'meilleures joueuses').replace(/\bmeilleur joueur\b/g, 'meilleure joueuse').replace(/désigné dès que le tableau est complet puis figé\b/g, 'désignée dès que le tableau est complet puis figée').replace(/désigné dès que le tableau est complet puis figé\./g, 'désignée dès que le tableau est complet puis figée.').replace(/\bjoueuses classés\b/g, 'joueuses classées').replace(/\bJoueurs\b/g, 'Joueuses')
              .replace(/\bjoueur\b/g, 'joueuse').replace(/\bJoueur\b/g, 'Joueuse')
              .replace(/\b([Ll])e favori\b/g, (m, l) => (l === 'L' ? 'L' : 'l') + 'a favorite').replace(/\bun favori\b/g, 'une favorite')
              .replace(/\b([Ff])avoris\b/g, '$1avorites').replace(/\b([Ff])avori\b/g, '$1avorite')
              .replace(/\bdu vainqueur\b/g, 'de la gagnante').replace(/\b([Ll])e vainqueur\b/g, (m, l) => (l === 'L' ? 'L' : 'l') + 'a gagnante')
              .replace(/\b([Vv])ainqueur\b/g, (m, v) => (v === 'V' ? 'G' : 'g') + 'agnante').replace(/\binactif\b/g, 'inactive').replace(/\bdroitier\b/g, 'droitière').replace(/\bgaucher\b/g, 'gauchère').replace(/\bBattu par\b/g, 'Battue par').replace(/Le plus titré/g, 'La plus titrée').replace(/Les plus titrés/g, 'Les plus titrées').replace(/Tenant du titre/g, 'Tenante du titre').replace(/favorite : désigné /g, 'favorite : désignée ').replace(/qualifiés placés/g, 'qualifiées placées')};
  T.en.cal_meta = T.en.cal_meta.replace('January 2026', 'October 2026'); T.fr.cal_meta = T.fr.cal_meta.replace('janvier 2026', 'octobre 2026');
  window.SEEDED_TR = W; window.SEEDED_TL = 'WTA';                   // aussi pour la page tournoi intégrée
  for (const l of ['en', 'fr']) for (const k in T[l]) { const v = T[l][k];
    T[l][k] = typeof v === 'function' ? (...a) => { const r = v(...a); return typeof r === 'string' ? W[l](r) : r; } : typeof v === 'string' ? W[l](v) : v; }
}
document.querySelectorAll('[data-circ]').forEach(a => { a.classList.toggle('on', a.dataset.circ === CIRCUIT);
  a.onclick = e => { e.preventDefault(); const h = location.hash, keep = /^#(player|predictor)\//.test(h) ? '#rating' : h; location.href = a.getAttribute('href') + keep; }; });
const t = (k, ...a) => { const v = T[L][k]; return typeof v === 'function' ? v(...a) : v; };

// formats : virgule décimale et mois en français
const MONTHS_FR = {Jan: 'janv.', Feb: 'févr.', Mar: 'mars', Apr: 'avr.', May: 'mai', Jun: 'juin', Jul: 'juil.', Aug: 'août',
                   Sep: 'sept.', Oct: 'oct.', Nov: 'nov.', Dec: 'déc.', Now: 'Auj.'};
const dt = s => L === 'fr' ? s.replace(/\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|Now)\b/g, m => MONTHS_FR[m]) : s;
const num = s => L === 'fr' ? String(s).replace(/(\d)\.(\d)/g, '$1,$2') : String(s);
const favBar = p => `<div style="width:${100 * Math.max(p, 1 - p)}%${p < .5 ? ';margin-left:auto' : ''}"></div>`;   // barre : le foncé = toujours le favori, de son côté
const fmt = (v, d = 1) => v == null ? '' : num(Number(v).toFixed(d));
const pct = (v, d = 1) => v == null ? '' : fmt(v, d) + (L === 'fr' ? ' %' : '%');
const gapCell = g => g == null ? '<td class="n z">–</td>' : Math.abs(g) < 3 ? '<td class="n z">=</td>' :
  `<td class="n ${g > 0 ? 'up' : 'down'}">${g > 0 ? '+' : ''}${g}</td>`;
const R = D.ranking;
// point 5 : rang officiel = rang au dernier match du joueur ; « ≈ » s'il date de plus de 3 semaines (peut avoir changé)
const dRk = iso => new Date(iso + 'T12:00:00').toLocaleDateString(L === 'fr' ? 'fr-FR' : 'en-GB', {day: 'numeric', month: 'short', year: 'numeric'});
const atpTxt = (r, pre = '') => r.atp ? (r.atp_old ? '≈' : '') + pre + r.atp : '–';
const atpCell = r => !r.atp ? '<td class="n"></td>' : r.atp_off ? `<td class="n" title="${t('rk_off', dRk(D.rank_off))}">${r.atp}</td>` : r.atp_old ? `<td class="n z" title="${t('rk_old', dRk(r.atp_d))}">≈${r.atp}</td>` : `<td class="n">${r.atp}</td>`;
// ---- un lien par joueur : #player/<nom-sans-accents>
const slug = x => x.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
const SLUG = {}, BYNAME = {};
R.forEach((r, i) => { let s = slug(r.name); if (SLUG[s] != null) s += '-' + (i + 1); r.slug = s; SLUG[s] = i; BYNAME[r.name] = i; });
// point 1 : drapeaux (images dans la feuille de style .fl-xx ; joueurs russes et biélorusses neutres, comme sur les sites ATP/WTA)
const flagH = iso => iso ? `<span class="fl fl-${iso}"></span>` : '';
const tKey = n => String(n || '').trim().toLowerCase().replace(/^(atp|wta)\s+(?!finals)/, '').replace(/\s+\d{4}$/, '');
const tIso = n => { const T = D.tflags || {}, k = tKey(n), k2 = k.replace(/\s+\d+$/, '').replace(/\s+#\d+$/, ''); return T[k] || T[k2] || T[k2.replace(/\s+(challenger|open)$/, '')] || null; };
const tf = (n, txt) => flagH(tIso(n)) + (txt ?? t('tour', n));
// adversaire : on vérifie que l'index pointe bien vers le même nom (sinon recherche par nom) ; drapeau même hors top 300
const NIDX = {}; R.forEach((r, k) => { NIDX[r.name] = k; });
const oppL = (i, txt, iso) => { const k = i != null && R[i] && R[i].name === txt ? i : NIDX[txt]; return k != null ? plink(k, txt) : flagH(iso) + esc(txt); };
const VQ = '?v=' + encodeURIComponent(D.built || '');      // fichiers à part : toujours ceux de la même mise à jour que la page
const evA = (k, html) => k && D.evk && D.evk[k] ? `<a class="ql" href="#event/${encodeURIComponent(k)}" title="${t('ev_link')}">${html}</a>` : html;
const plink = (i, txt) => i == null || !R[i] ? (txt ?? '') : `<a class="pl" href="#player/${R[i].slug}">${flagH(R[i].iso)}${txt ?? R[i].name}</a>`;
const nlink = name => plink(BYNAME[name], name);
window.SEEDED_PLINK = nlink;                       // page tournoi intégrée : noms du tableau des chances -> pages joueurs

// ------------------------------------------------------------ rendu
function renderStatic() {
  document.documentElement.lang = L;
  document.querySelectorAll('[data-i]').forEach(el => el.innerHTML = t(el.dataset.i));
  document.querySelectorAll('[data-i-title]').forEach(el => { el.title = t(el.dataset.iTitle); el.setAttribute('aria-label', 'Seeded — ' + t(el.dataset.iTitle)); });
  document.querySelectorAll('[data-lang]').forEach(a => a.classList.toggle('on', a.dataset.lang === L));
  let bw = '';
  try { if (D.built) bw = new Date(D.built).toLocaleString(L === 'fr' ? 'fr-FR' : 'en-GB', {day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit'}); } catch (e) {}
  let dd_ = dt(D.date); try { dd_ = new Date(D.date).toLocaleDateString(L === 'fr' ? 'fr-FR' : 'en-GB', {day: 'numeric', month: 'short'}); } catch (e) {}   // point 11 : date courte
  $('#dd').textContent = dd_ + (bw ? ' · ' + t('upd_at', bw) : '');
  try { const w_ = D.circuit === 'wta', a_ = $('#seo-idx');   // point 10 : lien vers l'index A-Z des pages joueurs (suivi par Google)
    a_.href = L === 'fr' ? (w_ ? '/fr/wta/joueuses/' : '/fr/joueurs/') : (w_ ? '/wta/players/' : '/players/');
    a_.textContent = L === 'fr' ? (w_ ? 'Toutes les joueuses de A à Z' : 'Tous les joueurs de A à Z') : 'All players from A to Z'; } catch (e) {}
  // point 12 : tournoi en cours mais aucun nouveau résultat reçu de la source depuis plus de 24 h → on prévient
  try { const h = D.fresh && D.live.length ? (Date.now() - Date.parse(D.fresh)) / 36e5 : 0;
    if (h > 24) { const w = new Date(D.fresh).toLocaleString(L === 'fr' ? 'fr-FR' : 'en-GB', {day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit'});
      $('#dd').insertAdjacentHTML('beforeend', ` <span class="lag">${t('lag', Math.round(h), w)}</span>`); } } catch (e) {}
  $('#rq').placeholder = t('search');
  $('#c2v').innerHTML = `<a class="ql" href="#method/5">${pct(F.main.seeded)}</a>`;
  renderC3();
}

// 21/12 (Cyrus) : la carte « 12 derniers Grands Chelems » ne disait pas grand-chose → carte en rotation (mode A) :
// une carte différente à chaque visite, 4 points pour passer de l'une à l'autre (ou glisser au doigt) ; une carte sans contenu est sautée ;
// pendant un Grand Chelem, la carte du Grand Chelem s'affiche en premier à la première visite du jour.
let C3I = null;
function renderC3() {
  const box = $('#c3card'); if (!box) return;
  const td = new Date().toLocaleDateString('sv-SE'), dl = d => new Date(d + 'T12:00').toLocaleDateString(L === 'fr' ? 'fr-FR' : 'en-GB', {day: 'numeric', month: 'short'});
  const lk = (h, x) => `<div style="margin-top:4px"><a class="ql" href="${h}" style="font-size:12px">${x}</a></div>`;
  const pn = (n, iso) => { const i = R.findIndex(r => r.name === n); return i >= 0 ? plink(i) : flagH(iso) + esc(n); };
  const add = d => new Date(Date.parse(d + 'T12:00') + d2 * 864e5).toISOString().slice(0, 10); let d2 = 0;
  const S = [];
  // 1. Grand Chelem : en cours (tableau sorti) ou le prochain
  try {
    const live = (D.draws || []).find(x => x.cat === 'G' && !x.champ && x.start <= td);
    if (live) S.push({k: t('r_gs_live'), gs: 1, h: `<div class="v"><a class="ql" href="#tournament/${live.slug}">${esc(t('tour', live.name.replace(/ \d{4}$/, '')))}</a></div>` +
      (live.fav ? `<div>${t('r_gs_fav', pn(live.fav[0], (live.fav[1] || '').toLowerCase()), pct(live.fav[2], 0))}</div>` : '') + lk('#tournament/' + live.slug, t('r_gs_see'))});
    else { const g = (D.cal.events || []).filter(e => e.cat === 'G' && e.d >= td).sort((a, b) => a.d < b.d ? -1 : 1)[0];
      if (g) { const j = Math.round((Date.parse(g.d) - Date.parse(td)) / 864e5); d2 = -3;
        S.push({k: t('r_gs'), h: `<div class="v"><a class="ql" href="#calendar">${j ? (L === 'fr' ? 'J-' : 'D-') + j : (L === 'fr' ? 'Aujourd\'hui' : 'Today')}</a></div>` +
          `<div><b>${esc(t('tour', g.name))}</b> · ${t('r_gs_from', dl(g.d))}</div><div class="meta" style="margin:2px 0 0">${t('r_gs_odds', dl(add(g.d)), plink(0))}</div>`}); } }
  } catch (e) {}
  // 2. En forme / en panne : plus forte hausse et plus forte baisse de la note sur 30 jours (joueurs qui ont joué ces 2 dernières semaines)
  try {
    const act = R.filter(r => !r.inactive && r.d30 != null && r.n14 > 0), u = [...act].sort((a, b) => b.d30 - a.d30)[0], d = [...act].sort((a, b) => a.d30 - b.d30)[0];
    const line = (r, up) => `<div class="uo"><span class="${up ? 'up' : 'down'}">${up ? '▲' : '▼'}</span><div><b>${plink(r.rank - 1)}</b><div class="meta" style="margin:0">${t('r_form_s', (r.d30 > 0 ? '+' : '') + fmt(r.d30), r.rank)}</div></div></div>`;
    if (u && d && u.d30 > 0 && d.d30 < 0) S.push({k: t('r_form'), h: line(u, true) + line(d, false) + lk('#rating', t('r_form_more'))});
  } catch (e) {}
  // 3. Le match du jour : le match à venir le plus serré selon Seeded
  try {
    const m = ((D.upc && D.upc.items) || []).filter(m => m.p != null && !umLate(m)).sort((a, b) => Math.abs(a.p - .5) - Math.abs(b.p - .5))[0];
    if (m) { const x = umDraw(m), p = m.p, last = n => esc(String(n).split(' ').slice(-1)[0]);
      const side = (y, al) => `<div style="display:flex;align-items:center;gap:5px;justify-content:${al}">${flagH(y[1])}<b>${last(y[0])}</b></div>`;
      S.push({k: t('r_match'), h: `<div class="meta" style="margin:0 0 4px">${x ? flagH(x.iso) + esc(x.city) + (x.cat === 'C' ? ' Challenger' : '') + ' · ' : ''}${esc(t('rd_long', m.rd))}</div>` +
        `<div style="display:flex;justify-content:space-between;font-size:15px">${side(m.a, 'flex-start')}${side(m.b, 'flex-end')}</div>` +
        `<div style="display:flex;align-items:center;gap:6px;margin:4px 0"><b style="font-size:13px">${pct(100 * p, 0)}</b><div class="c3bar">${favBar(p)}</div><b style="font-size:13px">${pct(100 * (1 - p), 0)}</b></div>` +
        `<div class="meta" style="margin:0">${t('r_match_s')}</div>` + lk('#matches', t('r_match_more'))}); }
  } catch (e) {}
  // 4. Le chiffre du jour : un type de stat différent chaque jour (parmi ceux qui ont du contenu)
  try {
    const F4 = [];
    const fm = D.form || {}; let bs = 0, bi = null, cap = false;
    Object.keys(fm).forEach(k => { const f = fm[k] || []; let n = 0; for (const m of f) { if (m[5] === 'W') n++; else break; } if (n > bs) { bs = n; bi = +k; cap = n === f.length; } });
    if (bs >= 5 && R[bi]) F4.push({v: bs + (cap ? '+' : ''), x: t('f_streak', plink(bi)), h: '#player/' + R[bi].slug});
    const wk = new Date(Date.parse(td) - 7 * 864e5).toISOString().slice(0, 10);
    const up = PAST.filter(m => m.d >= wk && !m.ret && m.p != null).map(m => ({m, pw: m.w === 'a' ? m.p : 1 - m.p})).sort((a, b) => a.pw - b.pw)[0];
    if (up && up.pw < .35) { const m = up.m, W = m.w === 'a' ? m.a : m.b, Lo = m.w === 'a' ? m.b : m.a;
      F4.push({v: pct(100 * up.pw, 0), x: t('f_upset', pn(W[0], W[1]), pn(Lo[0], Lo[1]), esc(m.x.city))}); }
    const yr = String(D.season_year), idx = (D.pdi || {})[yr] || [], cnt = {};
    idx.forEach(a => { if (a[7] && a[7][0]) cnt[a[7][0]] = (cnt[a[7][0]] || 0) + 1; });
    const tb = Object.entries(cnt).sort((a, b) => b[1] - a[1]);
    if (tb[0] && tb[0][1] >= 2 && (!tb[1] || tb[1][1] < tb[0][1])) F4.push({v: tb[0][1], x: t('f_titles', yr, pn(tb[0][0], (idx.find(a => a[7] && a[7][0] === tb[0][0]) || [])[7][1]))});
    const pl = D.players || [], yg = R.filter(r => r.rank <= 100).map(r => ({r, a: ((pl.find(q => q.id === r.id) || {}).bio || {}).age})).filter(o => o.a).sort((a, b) => a.a - b.a)[0];
    if (yg) F4.push({v: yg.a, x: t('f_young', plink(yg.r.rank - 1), yg.r.rank), h: '#player/' + yg.r.slug});
    if (F4.length) { const f = F4[Math.floor(Date.parse(td) / 864e5) % F4.length];
      S.push({k: t('r_fact'), h: `<div class="v">${f.v}</div><div>${f.x}</div>` + (f.h ? lk(f.h, t('r_more')) : '')}); }
  } catch (e) {}
  if (!S.length) { box.style.display = 'none'; return; }
  box.style.display = '';
  if (C3I == null) {
    let i = 0; try { i = (+(localStorage.getItem('seeded_c3') || -1) + 1) % S.length; localStorage.setItem('seeded_c3', i);
      if (S[0].gs && localStorage.getItem('seeded_c3gs') !== td) { localStorage.setItem('seeded_c3gs', td); i = 0; } } catch (e) {}
    C3I = i;
  }
  C3I = ((C3I % S.length) + S.length) % S.length;
  const dots = $('#c3d');
  dots.style.display = S.length > 1 ? '' : 'none';
  dots.innerHTML = S.map((s, j) => `<button type="button" aria-label="${esc(s.k)}" title="${esc(s.k)}" aria-selected="${j === C3I}" data-j="${j}"><span></span></button>`).join('');
  $('#c3k').textContent = S[C3I].k; $('#c3b').innerHTML = S[C3I].h;
  dots.onclick = e => { const b = e.target.closest('button'); if (b) { C3I = +b.dataset.j; renderC3(); } };
  if (!box.dataset.sw) { box.dataset.sw = 1; let x0 = null;
    box.addEventListener('touchstart', e => { x0 = e.touches[0].clientX; }, {passive: true});
    box.addEventListener('touchend', e => { if (x0 == null) return; const dx = e.changedTouches[0].clientX - x0; x0 = null; if (Math.abs(dx) > 40) { C3I += dx < 0 ? 1 : -1; renderC3(); } }); }
}

// ---- mini-courbe de tendance (note relevée chaque semaine sur 6 mois)
function spark(vals, w = 80, h = 20) {
  const v = (vals || []).filter(x => x != null);
  if (v.length < 2) return '';
  const lo = Math.min(...v), hi = Math.max(...v), span = Math.max(hi - lo, 6);   // échelle mini de 6 points : une petite variation reste petite à l'oeil
  const mid = (hi + lo) / 2, y = x => h - 3 - ((x - (mid - span / 2)) / span) * (h - 6);
  const step = (w - 6) / (v.length - 1);
  const pts = v.map((x, i) => `${(3 + i * step).toFixed(1)},${y(x).toFixed(1)}`).join(' ');
  const d = v[v.length - 1] - v[0], col = d > 1 ? '#2e8b2e' : d < -1 ? '#c0392b' : '#8a8a8a';
  const [lx, ly] = [3 + (v.length - 1) * step, y(v[v.length - 1])];
  return `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}"><title>${t('spark_tip', fmt(v[0]), fmt(v[v.length - 1]))}</title>` +
    `<polyline fill="none" stroke="${col}" stroke-width="1.5" points="${pts}"/><circle cx="${lx}" cy="${ly}" r="2" fill="${col}"/></svg>`;
}

function renderHome() {
  $('#h1').innerHTML = plink(0);
  // encart n°1 : note, évolution sur 30 jours, avance sur le n°2, rang officiel et tendance (au lieu d'une carte à moitié vide)
  const r0 = R[0], d30 = r0.d30, lead = R[1] ? r0.note - R[1].note : null, nr0 = L === 'fr' ? 'n°' : '#';
  $('#h1s').innerHTML = `<div style="font-size:15px"><b>${fmt(r0.note)}</b> / 100${d30 != null && Math.abs(d30) >= 0.05 ? ` <span class="${d30 >= 0 ? 'up' : 'down'}" style="font-size:12px">${d30 > 0 ? '+' : ''}${fmt(d30)} ${t('n1_30')}</span>` : ''}</div>` +
    (lead != null ? `<div class="meta" style="margin:3px 0 0">${t('n1_lead', fmt(lead), plink(1))}</div>` : '') +
    `<div class="meta" style="margin:2px 0 0">${t('n1_off', TL)} ${atpTxt(r0, nr0)}</div>`;
  // point 18 : le plus sous-coté (top 50 Seeded) et le plus sur-coté (top 50 du classement officiel), joueurs en activité seulement
  const nr = L === 'fr' ? 'n°' : '#', ok = r => r.gap != null && !r.inactive && !r.atp_old;
  const und = R.filter(r => r.rank <= 50 && ok(r)).sort((a, b) => b.gap - a.gap)[0];
  const ovr = R.filter(r => r.atp != null && r.atp <= 50 && ok(r)).sort((a, b) => a.gap - b.gap)[0];
  const line = (r, up) => !r ? '' : `<div class="uo"><span class="${up ? 'up' : 'down'}" title="${t(up ? 'uo_up' : 'uo_down')}">${up ? '▲' : '▼'}</span>
    <div><b>${plink(r.rank - 1)}</b><div class="meta" style="margin:0">${t(up ? 'uo_up' : 'uo_down')} · Seeded ${nr}${r.rank} · ${TL} ${nr}${r.atp}</div></div></div>`;
  $('#h4').innerHTML = line(und, true) + line(ovr, false) + `<div style="margin-top:4px"><a class="ql" href="#rating/gap" style="font-size:12px">${t('uo_more')}</a></div>`;
  $('#ao-mini').innerHTML = `<tr><th>${t('h_player')}</th><th>${t('h_qf')}</th><th>${t('h_sf')}</th><th>${t('h_f')}</th><th>${t('h_win')}</th></tr>` +
    D.ao.slice(0, 5).map(r => `<tr><td><b>${nlink(r.player)}</b></td><td class="n">${fmt(r.QF)}</td><td class="n">${fmt(r.SF)}</td><td class="n">${fmt(r.F)}</td><td class="n b">${pct(r.Titre)}</td></tr>`).join('');
  $('#r-mini').innerHTML = `<tr><th colspan="2">#</th><th>${t('h_player')}</th><th>${t('h_ctry')}</th><th>${t('h_rating')}</th><th>${t('h_trend')}</th><th>${TL}</th><th>${t('h_gap')}</th></tr>` +
    R.slice(0, 10).map(r => `<tr><td class="n rkn">${r.rank}</td><td class="mvc">${MV(r)}</td><td><b>${plink(r.rank - 1)}</b>${r.inactive ? `<span class="tag">${t('inactive')}</span>` : ''}</td><td>${r.ioc}</td><td class="n b">${fmt(r.note)}</td><td class="sp">${spark(r.spark)}</td>${atpCell(r)}${gapCell(r.gap)}</tr>`).join('');
  const mv = R.filter(r => r.rank <= 100 && r.d30 != null);
  const ups = [...mv].sort((a, b) => b.d30 - a.d30).slice(0, 5), downs = [...mv].sort((a, b) => a.d30 - b.d30).slice(0, 5);
  const mvT = (lst, cls, h, sg) => `<table><tr><th>${t(h)}</th><th>${t('h_rating')}</th><th>${t('h_30s')}</th></tr>` +   // point 11 : 2 tableaux, l'un sous l'autre sur téléphone
    lst.map(u => `<tr><td><b>${plink(u.rank - 1)}</b></td><td class="n">${fmt(u.note)}</td><td class="n ${cls}">${sg}${fmt(u.d30)}</td></tr>`).join('') + '</table>';
  $('#movers').innerHTML = `<div class="mvw">${mvT(ups, 'up', 'h_rising', '+')}${mvT(downs, 'down', 'h_falling', '')}</div>`;
}

let surf = 'note', rview = 'gen';
// point 6a : service et retour. R[i].sk[surface] = [service, retour, balles de break sauvées, balles de break converties]
const SKI = {sv: 0, rt: 1}, skS = s => s === 'note' ? 'all' : s;
const skv = (r, v, s) => { const a = r.sk && r.sk[skS(s)]; return a ? a[SKI[v]] : null; };
const skList = (v, s) => R.filter(r => skv(r, v, s) != null).sort((a, b) => skv(b, v, s) - skv(a, v, s));
const skRank = (r, v, s) => { const x = skv(r, v, s); return x == null ? null : R.filter(o => skv(o, v, s) > x).length + 1; };
const rHash = (v, s) => '#rating/' + (v === 'gen' ? s : v + '-' + s);
function renderRating() {
  const q = $('#rq').value.toLowerCase();
  document.querySelectorAll('[data-v]').forEach(x => x.classList.toggle('on', x.dataset.v === rview));
  $('#r-meta').innerHTML = t(rview === 'gen' ? 'rating_meta' : 'rmeta_' + rview);
  if (rview !== 'gen') {
    const sk = skS(surf), list = skList(rview, surf), miss = R.length - list.length;
    $('#r-skn').style.display = miss ? '' : 'none';
    $('#r-skn').textContent = t('sk_miss', miss);
    const A = r => r.sk[sk], th = k => `<th>${t(k)}</th>`;
    const head = rview === 'sv' ? th('h_sv') + th('h_bps') + th('h_rating') : th('h_rt') + th('h_bpc') + th('h_rating');
    const cells = r => { const a = A(r), j = rview === 'sv' ? 0 : 1;
      return `<td class="n b">${pct(a[j])}</td><td class="n">${a[j + 2] == null ? '–' : pct(a[j + 2], 0)}</td><td class="n">${fmt(r[surf])}</td>`; };
    $('#r-full').innerHTML = `<tr><th>#</th><th>${t('h_player')}</th><th>${t('h_ctry')}</th>${head}</tr>` +
      list.map((r, i) => ({r, k: i + 1})).filter(x => x.r.name.toLowerCase().includes(q)).map(({r, k}) =>
        `<tr><td class="n">${k}</td><td><b>${plink(r.rank - 1)}</b>${r.inactive ? `<span class="tag">${t('inactive')}</span>` : ''}</td><td>${r.ioc}</td>${cells(r)}</tr>`).join('') +
      (list.length ? '' : `<tr><td colspan="6" class="z" style="white-space:normal">${t('sk_empty')}</td></tr>`);
    return;
  }
  $('#r-skn').style.display = 'none';
  const byGap = surf === 'gap', SK = byGap ? 'note' : surf;      // point 18 : tri par écart Seeded / classement officiel
  const rows = [...R].sort((a, b) => byGap ? (b.gap ?? -999) - (a.gap ?? -999) : b[SK] - a[SK]).map((r, i) => ({...r, srank: byGap ? r.rank : i + 1}))
    .filter(r => r.name.toLowerCase().includes(q));
  const sh = (k, lab) => `<th><a class="ql" href="#rating/${k}">${lab}</a>${surf === k ? ' ▼' : ''}</th>`;
  // la colonne triée passe juste après le nom (sur téléphone, c'est elle qu'on voit sans faire défiler)
  const COLS = [SK, ...['note', 'hard', 'clay', 'grass', 'indoor'].filter(k => k !== SK)], lab = k => k === 'note' ? t('h_rating') : t(k);
  $('#r-full').innerHTML = `<tr><th${surf === 'note' ? ' colspan="2"' : ''}>#</th><th>${t('h_player')}</th><th>${t('h_ctry')}</th>${sh(COLS[0], lab(COLS[0]))}<th>${t('h_trend')}</th>${COLS.slice(1).map(k => sh(k, lab(k))).join('')}<th>${TL}</th>${sh('gap', t('h_gap'))}<th>${t('h_30')}</th></tr>` +
    rows.map(r => `<tr><td class="n${surf === 'note' ? ' rkn' : ''}">${r.srank}</td>${surf === 'note' ? `<td class="mvc">${MV(r)}</td>` : ''}<td><b>${plink(r.rank - 1)}</b>${r.inactive ? `<span class="tag">${t('inactive')}</span>` : ''}</td><td>${r.ioc}</td>
    <td class="n b">${fmt(r[COLS[0]])}</td><td class="sp">${spark(r.spark)}</td>${COLS.slice(1).map(k => `<td class="n">${fmt(r[k])}</td>`).join('')}
    ${atpCell(r)}${gapCell(r.gap)}<td class="n ${r.d30 > 0 ? 'up' : r.d30 < 0 ? 'down' : 'z'}">${r.d30 == null ? '–' : (r.d30 > 0 ? '+' : '') + fmt(r.d30)}</td></tr>`).join('');
}

// ------------------------------------------------------------ calendrier et pages surface
const SFKEY = {H: 'hard', IH: 'indoor', CL: 'clay', G: 'grass'}, SFCODE = {hard: 'H', clay: 'CL', grass: 'G', indoor: 'IH'}, SFS = ['hard', 'clay', 'grass', 'indoor'];
// point 26 : la page « Dur » compte aussi le dur en salle (la note dur inclut les matchs en salle) ; « Indoor » = salle seulement
const inSf = (c, sf) => sf === 'hard' ? ['H', 'IH'].includes(c) : SFKEY[c] === sf;
const sfChip = c => `<a class="sf ${c}" href="#surface/${SFKEY[c]}">${t('surf2', c)}</a>`;
const CATF = {G: 'big', M: 'big', F: 'big', '500': '500', '250': '250', C: 'C'};
const catChip = (c, lvl) => c === 'T' ? `<a class="ct T" href="#nations">${D.circuit === 'wta' ? 'BJK Cup' : (L === 'fr' ? 'Coupe Davis' : 'Davis Cup')}</a>` : catChip0(c, lvl);
// 26/12 : côté WTA, la catégorie « C » du calendrier = WTA 125
const catChip0 = (c, lvl) => c === 'C' && CIRCUIT === 'wta' ? `<a class="ct C" href="#calendar/C">WTA 125</a>` : CATF[c] ? `<a class="ct ${({'500': 'c5', '250': 'c2'})[c] || c}" href="#calendar/${CATF[c]}">${t('cat', c)}${lvl ? ' ' + lvl : ''}</a>` : `<span class="ct ${c}">${t('cat', c)}${lvl ? ' ' + lvl : ''}</span>`;
const dfmt = (iso, sure = true) => { const d = new Date(iso + 'T12:00:00');
  return sure ? d.toLocaleDateString(L === 'fr' ? 'fr-FR' : 'en-GB', {day: 'numeric', month: 'short'}) : t('tbc'); };
const monthName = iso => { const s = new Date(iso + 'T12:00:00').toLocaleDateString(L === 'fr' ? 'fr-FR' : 'en-GB', {month: 'long', year: 'numeric'}); return s[0].toUpperCase() + s.slice(1); };
const last = n => n.split(' ').slice(-1)[0];
const topOn = (sk, k) => [...R].sort((a, b) => b[sk] - a[sk]).slice(0, k);
const CALY = D.cal.events.length ? +D.cal.events[0].d.slice(0, 4) : D.season_year + 1, today = new Date().toISOString().slice(0, 10);
const nextEv = () => D.cal.events.find(e => e.d >= today && !e.team);
let calCat = 'all';
const catOk = c => calCat === 'all' ? true : calCat === 'big' ? ['G', 'M', 'F'].includes(c) : c === calCat;
function renderCalendar() {
  document.querySelectorAll('[data-cc]').forEach(b => { b.classList.toggle('on', b.dataset.cc === calCat); b.style.display = b.dataset.cc === 'C' && CIRCUIT === 'wta' && !(D.cal.ch || []).length ? 'none' : ''; b.innerHTML = /^\d+$/.test(b.dataset.cc) ? TL + ' ' + b.dataset.cc : b.dataset.cc === 'C' ? (CIRCUIT === 'wta' ? 'WTA 125' : 'Challenger') : t('cc_' + b.dataset.cc); });
  const nx = nextEv();
  {
    $('#cal-h').textContent = t('cal_h', CALY); $('#cal-meta').textContent = t('cal_meta'); $('#cal-na').textContent = t('na_btn', D.circuit);
    let mo = '', h = `<tr><th>${t('h_date')}</th><th>${t('h_tourn')}</th><th>${t('h_cat')}</th><th>${t('h_surf2')}</th></tr>`;
    const CH = D.cal.ch || [];
    const rows = calCat === 'C' ? CH : calCat === 'all' ? [...D.cal.events, ...CH].sort((a, b) => a.d.localeCompare(b.d) || (a.cat === 'C') - (b.cat === 'C')) : D.cal.events.filter(e => catOk(e.cat));
    rows.forEach(e => {
      if (e.d.slice(0, 7) !== mo) { mo = e.d.slice(0, 7); h += `<tr class="mo"><td colspan="4">${monthName(e.d)}</td></tr>`; }
      // point 36b / 8/12 : favori = « Notre favori » du tableau (désigné dès que le tableau est complet, figé, remplacé si forfait avant de jouer)
      const fv = e.fav ? `<div class="calfav">${t('cal_fav')} ${e.fav_i != null ? plink(e.fav_i, e.fav) : e.fav}` +
        (e.fav_out && e.win !== e.fav ? ` <span class="meta" style="margin:0">(${t('pick_out_' + e.fav_out)})</span>` : e.win ? (e.win === e.fav ? ' <span class="ok">✓</span>' : ' <span class="ko">✗</span>') : e.fav_ko ? ' <span class="ko">✗</span>' : '') + '</div>' : '';
      h += `<tr class="${nx && e === nx ? 'nx' : ''}"><td class="${e.sure ? '' : 'tbc'}">${e.dl ? e.dl[+(L === 'fr')] : dfmt(e.d, e.sure)}</td><td>${e.team ? `<a class="ql" href="#nations"><b>${esc(L === 'fr' && e.fr ? e.fr : e.name)}</b></a>` + (e.sub ? `<div class="meta" style="margin:1px 0 0;white-space:normal">${esc(e.sub[+(L === 'fr')])}${e.dl ? ' · ' + t('cal_tbcd') : ''}</div>` : '') : evA(e.hk, ['G', 'M', 'F'].includes(e.cat) ? '<b>' + tf(e.name) + '</b>' : e.iso ? flagH(e.iso) + t('tour', e.name) : tf(e.name))}${e.ctry && !e.iso ? ` <span class="meta" style="margin:0">${e.ctry}</span>` : ''}${dLink(e)}${fv}</td>
        <td>${catChip(e.cat, e.lvl)}</td><td>${e.surf ? sfChip(e.surf) : '–'}</td></tr>`;
    });
    const W = CIRCUIT === 'wta' ? 'W' : '';   // 26/12 : textes propres aux WTA 125
    if (calCat === 'C' && !CH.length) h += `<tr><td colspan="4" class="z">${t('cal_noC' + W)}</td></tr>`;
    if (!rows.length && calCat !== 'C') h += `<tr><td colspan="4" class="z" style="white-space:normal">${t('cal_none')}</td></tr>`;
    $('#cal-t').innerHTML = h;
    const ev = rows;
    const chNote = CH.length && ['all', 'C'].includes(calCat) ? '<br><span class="meta">' + t('cal_chNote' + W, dfmt(CH[CH.length - 1].d), D.cal.ch_asof ? dfmt(D.cal.ch_asof) : '') + '</span>' : '';
    $('#cal-sum').innerHTML = calCat === 'C' ? t('cal_sum_ch' + W, CH.length) + chNote : t('cal_sum_next', ev.filter(e => !e.team).length, ev.filter(e => ['G', 'M'].includes(e.cat)).length, nx ? `${t('tour', nx.name)} (${nx.sure ? dfmt(nx.d) : monthName(nx.d)})` : '') + chNote;
  }
}
let SF = 'hard';
function renderSurface() {
  const nm = t(SF), code = SFCODE[SF], nr = L === 'fr' ? 'n°' : '#';
  $('#sf-h').textContent = t('sf_h', nm); $('#sf-meta').textContent = t(SF === 'indoor' ? 'sf_meta_in' : 'sf_meta');
  $('#sf-tabs').innerHTML = SFS.map(k => `<a class="btn ${k === SF ? 'on' : ''}" href="#surface/${k}" style="display:inline-block">${t(k)}</a>`).join('');
  $('#sf-top-t').textContent = t('sf_top_t', nm);
  const srk = {}; topOn(SF, R.length).forEach((r, k) => srk[r.id] = k + 1);
  const gain = r => r.rank - srk[r.id];                 // places gagnées (ou perdues) sur cette surface
  const sp = r => { const d = gain(r); return `<td class="n ${d >= 3 ? 'up' : d <= -3 ? 'down' : 'z'}">${d > 0 ? '+' : ''}${d}</td>`; };
  $('#sf-top').innerHTML = `<tr><th>#</th><th>${t('h_player')}</th><th>${t('h_ctry')}</th><th>${t('h_srt')}</th><th>${t('h_all')}</th><th>${t('h_allrk')}</th><th>${t('h_spec')}</th><th>${TL}</th></tr>` +
    topOn(SF, 50).map((r, k) => `<tr><td class="n">${k + 1}</td><td><b>${plink(r.rank - 1)}</b>${r.inactive ? `<span class="tag">${t('inactive')}</span>` : ''}</td><td>${r.ioc}</td>
      <td class="n b">${fmt(r[SF])}</td><td class="n">${fmt(r.note)}</td><td class="n"><a class="ql" href="#rating">${r.rank}</a></td>${sp(r)}${atpCell(r)}</tr>`).join('');
  $('#sf-spec').innerHTML = [...R.slice(0, 100)].sort((a, b) => gain(b) - gain(a)).slice(0, 8)
    .map(r => `<tr><td><b>${plink(r.rank - 1)}</b></td><td class="n">${nr}${r.rank} → ${nr}${srk[r.id]}</td>${sp(r)}</tr>`).join('');
  const up = D.cal.events.filter(e => inSf(e.surf, SF) && e.d >= today).slice(0, 6);
  $('#sf-next').innerHTML = up.length ? up.map(e => `<tr><td class="${e.sure ? '' : 'tbc'}">${e.sure ? dfmt(e.d) : monthName(e.d)}</td><td><a class="ql" href="${e.hk && D.evk && D.evk[e.hk] ? '#event/' + encodeURIComponent(e.hk) : '#calendar'}">${tf(e.name)}</a></td><td>${catChip(e.cat)}</td></tr>`).join('') : `<tr><td>${t('sf_none')}</td></tr>`;
  $('#sf-titles-t').textContent = t('sf_titles_t', D.season_year);
  const cnt = {}; D.season.filter(e => e.win && e.cat !== 'C' && inSf(e.surf, SF)).forEach(e => { (cnt[e.win] = cnt[e.win] || {n: 0, i: e.win_i, big: 0}).n++; if (['G', 'M', 'F'].includes(e.cat)) cnt[e.win].big++; });
  const tl = Object.entries(cnt).sort((a, b) => b[1].n - a[1].n || b[1].big - a[1].big).slice(0, 8);
  $('#sf-titles').innerHTML = tl.length ? tl.map(([n, v]) => `<tr><td><b>${plink(v.i, n)}</b></td><td class="n b">${v.n}</td></tr>`).join('') : `<tr><td>${t('sf_none')}</td></tr>`;
}
function renderHomeNext() {
  $('#home-next').innerHTML = (D.cal.events.length ? '' : `<tr><td class="z" style="white-space:normal">${t('cal_none')}</td></tr>`) + D.cal.events.filter(e => e.d >= today && !e.team).slice(0, 5).map(e =>
    `<tr><td class="${e.sure ? '' : 'tbc'}">${e.sure ? dfmt(e.d) : monthName(e.d)}</td><td><a class="ql" href="${e.hk && D.evk && D.evk[e.hk] ? '#event/' + encodeURIComponent(e.hk) : '#calendar'}">${tf(e.name)}</a></td><td>${sfChip(e.surf)}</td></tr>`).join('');
  $('#r-sflinks').innerHTML = t('sf_links') + ' ' + SFS.map(k => `<a href="#surface/${k}">${t(k)}</a>`).join(' · ');
}
document.querySelectorAll('[data-cc]').forEach(b => b.onclick = () => { location.hash = '#calendar/' + b.dataset.cc; });

function wrapTables() {
  document.querySelectorAll('table').forEach(tb => {
    if (tb.closest('.card') || tb.closest('.st-wrap') || tb.parentElement.classList.contains('tw')) return;
    const w = document.createElement('div'); w.className = 'tw'; tb.parentNode.insertBefore(w, tb); w.appendChild(tb); });
}
wrapTables();

// ------------------------------------------------------------ Seeded contre les bookmakers (affichage seulement)
const OD = (D.odds && D.odds.events) || [];
const oName = (i, n) => i == null ? n : plink(i, n);
const oTour = x => { const n = /^(ATP|WTA) Finals/i.test(x) ? x.slice(0, 3).toUpperCase() + ' Finals' : x.replace(/^(ATP|WTA)\s+/, '').replace(/\s+-\s+.*$/, ''); return tf(n); };
const oWhen = iso => new Date(iso).toLocaleString(L === 'fr' ? 'fr-FR' : 'en-GB', {day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit'});
const oGap = e => e.ps == null ? null : Math.round(100 * (e.ps - e.pm));
function oddsRows(list, withTour) {
  return `<tr><th>${t('h_date')}</th>${withTour ? `<th>${t('h_tourn')}</th>` : ''}<th>${t('h_match')}</th><th>${t('h_seeded')}</th><th>${t('h_book')}</th><th>${t('h_gap')}</th></tr>` +
    list.map(e => { const g = oGap(e), k = OD.indexOf(e);
      return `<tr class="${e.ai != null && e.bi != null ? 'click' : ''}" data-od="${k}"><td>${oWhen(e.time)}</td>${withTour ? `<td>${oTour(e.t)}</td>` : ''}
        <td><b>${oName(e.ai, e.a)}</b> – ${oName(e.bi, e.b)}</td><td class="n b">${e.ps == null ? '–' : pct(100 * e.ps, 0)}</td><td class="n">${pct(100 * e.pm, 0)}</td>
        <td class="n">${g == null ? '–' : t('pts', g)}${g != null && Math.abs(g) >= 10 ? ` <span class="tag dis">${t('odds_dis')}</span>` : ''}</td></tr>`; }).join('');
}
function renderOdds() {
  const demo = D.odds && D.odds.demo ? `<span class="tag demo">${t('odds_demo')}</span><br>` : '';
  const upd = D.odds && D.odds.updated ? oWhen(D.odds.updated) : '';
  if (!OD.length) {
    $('#odds-t').innerHTML = `<tr><td>${t('odds_none')}</td></tr>`; $('#odds-note').innerHTML = '';
    return;
  }
  $('#odds-t').innerHTML = oddsRows(OD.slice(0, 40), true);
  $('#odds-note').innerHTML = demo + `<i>${t('odds_first')}</i>. ` + t('odds_note', upd) + '<br>' + t('odds_resp');
}
document.addEventListener('click', ev => {                 // clic sur un match coté -> comparateur
  const tr = ev.target.closest('tr[data-od]'); if (!tr || ev.target.closest('a')) return;
  const e = OD[+tr.dataset.od]; if (!e || e.ai == null || e.bi == null) return;
  $('#pa').value = e.ai; $('#pb').value = e.bi; $('#ps').value = e.surf; $('#pbo').value = String(e.bo);
  if (location.hash !== '#predictor') location.hash = '#predictor'; renderPredictor(); window.scrollTo(0, 0);
});
function marketLine(ia, ib, pSeeded) {
  const e = OD.find(x => (x.ai === ia && x.bi === ib) || (x.ai === ib && x.bi === ia));
  if (!e) return '';
  const pm = e.ai === ia ? e.pm : 1 - e.pm, d = Math.round(100 * (pSeeded - pm));
  return t('pred_mkt', R[ia].name, pct(100 * pm, 0), e.n, t('pts', d), `${oTour(e.t)}, ${oWhen(e.time)}`) + `<br><span class="meta">${t('odds_resp')}</span>`;
}

let PL = 0;                                         // joueur affiché (index dans le classement)
const PCACHE = {};
function playerData(i, cb) {                       // site publié : un petit fichier par joueur, chargé à la demande
  if (D.players) return cb(D.players[i]);
  if (PCACHE[i]) return cb(PCACHE[i]);
  fetch(`data/${CIRCUIT === 'wta' ? 'w' : 'p'}/${R[i].id}.json` + VQ).then(r => r.json()).then(j => { PCACHE[i] = j; if (PL === i) cb(j); }).catch(() => {});
}
function renderPlayer() {
  const i = PL, I = R[i], nr = L === 'fr' ? 'n°' : '#';
  $('#pq').placeholder = t('pl_search');
  if (!$('#pl-list').children.length) $('#pl-list').innerHTML = R.map(r => `<option value="${r.name}">`).join('');
  $('#pl-prev').innerHTML = i > 0 ? `◀ ${nr}${i} ${plink(i - 1)}` : '';
  $('#pl-next').innerHTML = i < R.length - 1 ? `${plink(i + 1)} ${nr}${i + 2} ▶` : '';
  $('#pl-name').innerHTML = flagH(I.iso) + esc(I.name);
  $('#pl-note').textContent = fmt(I.note);
  const d30 = I.d30 == null ? '' : `<br><span class="meta">${t('pl_d30', `<b class="${I.d30 > 0 ? 'up' : I.d30 < 0 ? 'down' : ''}">${(I.d30 > 0 ? '+' : '') + fmt(I.d30)}</b>`)}</span>`;
  $('#pl-rank').innerHTML = `<a class="ql" href="#rating/note/${I.slug}">Seeded <b>${nr}${I.rank}</b></a>${MV(I)}` + (I.inactive ? `<span class="tag">${t('inactive')}</span>` : '') + d30;
  $('#pl-atp').textContent = atpTxt(I, nr);
  $('#pl-gap').innerHTML = (I.atp_off ? `<span class="meta" style="margin:0">${t('rk_off_pl', dRk(D.rank_off))}</span><br>` : '') + (I.atp_old ? `<span class="meta" style="margin:0">${t('rk_old_pl', dRk(I.atp_d))}</span>` : I.gap == null ? '' : I.gap >= 3 ? `<span class="up">${t('under', I.gap)}</span>` : I.gap <= -3 ? `<span class="down">${t('over', -I.gap)}</span>` : t('inline'));
  $('#pl-surf').innerHTML = SFS.map(s => { const rk = R.filter(r => r[s] > I[s]).length + 1;
    return `<tr><td><a class="ql" href="#rating/${s}/${I.slug}">${t(s)}</a></td><td class="n b">${fmt(I[s])}</td><td class="n meta" style="margin:0"><a class="ql" href="#rating/${s}/${I.slug}">${nr}${rk}</a></td></tr>`; }).join('');
  // point 6a : service et retour sur 12 mois, toutes surfaces (rang parmi le classement)
  $('#pl-sk').innerHTML = !I.sk || !I.sk.all ? '' : ['sv', 'rt'].map(v =>
    `<tr><td><a class="ql" href="${rHash(v, 'note')}/${I.slug}">${t('v_' + v)}</a></td><td class="n b">${pct(skv(I, v, 'note'))}</td><td class="n meta" style="margin:0"><a class="ql" href="${rHash(v, 'note')}/${I.slug}">${nr}${skRank(I, v, 'note')}</a></td></tr>`).join('');
  $('#pl-skn').innerHTML = !I.sk || !I.sk.all ? t('sk_none') : t('sk_pl_note');
  $('#pl-cmp').textContent = t('pl_cmp'); $('#pl-cmp').href = `#predictor/${I.slug}`;
  ['#pl-wl', '#pl-wls', '#pl-recent', '#pl-rec', '#pl-dur', '#pl-best', '#pl-chart', '#pl-pal-sum', '#pl-pal-tabs', '#pl-pal', '#pl-pal-more', '#pl-pal-note', '#pl-fiche', '#pl-fiche-src'].forEach(s => $(s).innerHTML = '');
  $('#pl-meta').textContent = I.ioc;
  playerData(i, P => fillPlayer(I, P));
}
// point 20 : fiche complète du joueur
const dLong = iso => new Date(iso + 'T12:00:00').toLocaleDateString(L === 'fr' ? 'fr-FR' : 'en-GB', {day: 'numeric', month: 'long', year: 'numeric'});
function renderFiche(I, P) {
  const f = P.fiche || {}, b = P.bio || {}, rows = [], today = new Date().toISOString().slice(5, 10);
  if (f.birthday) { const age = Math.floor((Date.now() - new Date(f.birthday + 'T12:00:00')) / 31557600000);
    rows.push([t('fi_born'), `${dLong(f.birthday)} (${t('fi_age', age)})${f.birthplace ? ', ' + esc(f.birthplace) : ''}` + (f.birthday.slice(5) === today ? ` <b>${t('fi_bday')}</b>` : '')]); }
  else if (b.age) rows.push([t('fi_born'), t('fi_age', b.age)]);
  rows.push([t('fi_ctry'), `${flagH(I.iso)}${I.iso ? ctryName(I.iso) : I.ioc}`]);
  if (f.residence) rows.push([t('fi_res'), esc(f.residence)]);
  const ht = f.height || b.ht; if (ht || f.weight) rows.push([t('fi_body'), [ht && num((ht / 100).toFixed(2)) + ' m', f.weight && f.weight + ' kg'].filter(Boolean).join(' · ')]);
  if (f.plays) { const pv = t('fi_plays_v', f.plays); rows.push([t('fi_plays'), esc(pv[0].toUpperCase() + pv.slice(1))]); } else if (b.hand) rows.push([t('fi_plays'), t(b.hand === 'L' ? 'fi_l' : 'fi_r')]);
  if (f.coach) rows.push([t('fi_coach'), esc(f.coach)]);
  if (f.turned_pro) rows.push([t('fi_pro'), esc(f.turned_pro)]);
  if (f.best) rows.push([t('fi_best'), t('fi_best_v', f.best, new Date(f.best_d + 'T12:00:00').toLocaleDateString(L === 'fr' ? 'fr-FR' : 'en-GB', {month: 'long', year: 'numeric'}))]);
  const nt = (P.pal || []).filter(x => x[7] && x[2] !== 'C').length; rows.push([t('fi_titles'), `<a class="ql" href="javascript:void 0" onclick="document.getElementById('pl-pal-box').scrollIntoView({behavior:'smooth'})">${nt}</a>`]);
  if (f.car) rows.push([t('fi_car'), t('fi_car_v', f.car[0], f.car[1])]);
  $('#pl-fiche').innerHTML = rows.map(([k, v]) => `<tr><td>${k}</td><td>${v}</td></tr>`).join('');
  $('#pl-fiche-src').textContent = t('fi_src', !!f.birthday || !!f.plays);
}
// point 10 : palmarès (finales depuis 1990 : [date, tournoi, catégorie, surface, adversaire, index adversaire, score, gagnée])
const CIRC = D.circuit === 'wta' ? 'WTA' : 'ATP';
const catLbl = (c, n, k) => c === 'F' ? (/Zhuhai|Elite/i.test(n || '') ? 'Elite Trophy' : /Tournament of Champions/i.test(n || '') ? 'Tournament of Champions' : CIRC + ' Finals')
  : ['1000', '500', '250'].includes(c) ? `${CIRC} ${c}` : (t('pcat', c, n, k) || c);
const PCLS = {G: 'G', F: 'F', O: 'O', M: 'M', '1000': 'M', PM: 'M', P5: 'M', T1: 'M', '500': 'c5', P: 'c5', T2: 'c5', '250': 'c2', I: 'c2', T3: 'c2', T4: 'c2', T5: 'c2', W: 'c2', C: 'C'};
const PAL_ORD = ['G', 'F', 'O', 'M', '1000', 'PM', 'P5', 'T1', '500', 'P', 'T2', '250', 'I', 'T3', 'T4', 'T5'];
let palTab = 'w', palAll = false, palRows = [];
function renderPal(pal) {
  palRows = pal; palTab = 'w'; palAll = false;
  const W = pal.filter(x => x[7] && x[2] !== 'C'), Lf = pal.filter(x => !x[7] && x[2] !== 'C'), C = pal.filter(x => x[7] && x[2] === 'C');
  const cnt = {}; W.forEach(x => cnt[x[2]] = (cnt[x[2]] || 0) + 1);
  const parts = PAL_ORD.filter(c => cnt[c]).map(c => `<span class="ct ${PCLS[c] || ''}" style="font-size:12px">${cnt[c]}&nbsp;${catLbl(c, W.find(x => x[2] === c)[1], cnt[c]).replace(/ /g, '&nbsp;')}</span>`);
  $('#pl-pal-sum').innerHTML = t('pal_sum', W.length, Lf.length) + (parts.length ? '<div style="display:flex;flex-wrap:wrap;gap:4px;margin-top:5px">' + parts.join('') + '</div>' : '');
  $('#pl-pal-note').textContent = t('pal_note', D.circuit === 'wta') + ' ' + t('pd_hint');
  $('#pl-pal-tabs').innerHTML = [['w', t('pal_tab_w', W.length)], ['l', t('pal_tab_l', Lf.length)], ...(C.length ? [['c', t('pal_tab_c', C.length)]] : [])]
    .map(([k, txt]) => `<button data-pt="${k}">${txt}</button>`).join('');
  $('#pl-pal-tabs').querySelectorAll('button').forEach(b => b.onclick = () => { palTab = b.dataset.pt; palAll = false; drawPal(); });
  drawPal();
}
function drawPal() {
  const rows = palRows.filter(x => palTab === 'w' ? x[7] && x[2] !== 'C' : palTab === 'l' ? !x[7] && x[2] !== 'C' : x[7] && x[2] === 'C'), N = 10;
  $('#pl-pal-tabs').querySelectorAll('button').forEach(b => b.classList.toggle('on', b.dataset.pt === palTab));
  const srf = s => s ? (t(SURF_KEY[s] === 'hard' && s === 'Carpet' ? 'carpet' : (SURF_KEY[s] || s.toLowerCase())) || s) : '–';
  $('#pl-pal').innerHTML = !rows.length ? `<tr><td>${t(palTab === 'l' ? 'pal_none_l' : 'pal_none')}</td></tr>` :
    `<tr><th>${t('h_year')}</th><th>${t('h_tourn')}</th><th>${t('h_cat')}</th><th>${t(palTab === 'l' ? 'h_fin_l' : 'h_fin_w')}</th><th>${t('h_score')}</th><th>${t('h_surf')}</th></tr>` +
    (palAll ? rows : rows.slice(0, N)).map(x => `<tr><td>${pdA(x[11], x[0].slice(0, 4))}</td><td>${evA(x[10], flagH(x[8] || tIso(x[1])) + (x[2] === 'O' ? (L === 'fr' ? 'Jeux olympiques' : 'Olympics') : t('tour', x[1])))}</td><td><span class="ct ${PCLS[x[2]] || ''}">${catLbl(x[2], x[1], 0)}</span></td>
      <td>${oppL(x[5], x[4], x[9])}</td><td style="white-space:nowrap">${pdA(x[11], esc(x[6]))}</td><td>${srf(x[3])}</td></tr>`).join('');
  $('#pl-pal-more').innerHTML = rows.length > N ? `<a class="ql" href="javascript:void 0" id="pl-pal-mb">${palAll ? t('pal_less') : t('pal_more', rows.length)}</a>` : '';
  const mb = $('#pl-pal-mb'); if (mb) mb.onclick = () => { palAll = !palAll; drawPal(); };
}
// point 18 : Coupe Davis / BJK Cup — classement des nations, simulateur de rencontre, rencontres récentes
function MV(r) {                                  // point 12 : places gagnées / perdues en 7 jours (fonction : utilisable partout)
  if (r.mv === undefined) return '';
  if (r.mv === null) return `<span class="mv nw" title="${t('mv_new_t')}">${t('mv_new')}</span>`;
  return `<span class="mv ${r.mv > 0 ? 'up' : r.mv < 0 ? 'down' : 'z'}" title="${t('mv_t', r.mv)}">${r.mv > 0 ? '▲' + r.mv : r.mv < 0 ? '▼' + (-r.mv) : '='}</span>`;
}
const PS = D.pslope || 1;                        // point 16f : calibration des % (WTA 0,81, 0,943 avec 8b ; ATP 1)
const US = (a, b) => 1 / Math.sqrt(1 + ((a && a.u) || 0) + ((b && b.u) || 0));   // point 8b : incertitude des deux notes
const UE = D.ueff || 1;                         // point 8b : facteur typique (courbes générales, nations)
const NA_BAN = ['ru', 'by'];                       // suspendues des compétitions par équipes
let naSf = 'hard', naRs = 'hard', naSel = {};
const naP = (x, y) => 1 / (1 + Math.pow(10, -((x - y) * 15 * PS * UE) / 400));
function naCountries(sf) {
  const by = {};
  R.forEach((r, i) => { if (r.iso && !NA_BAN.includes(r.iso) && r[sf] != null) (by[r.iso] = by[r.iso] || []).push(i); });
  Object.values(by).forEach(l => l.sort((a, b) => R[b][sf] - R[a][sf]));
  return by;
}
function naAtLeastK(ps, k) {                       // probabilité de gagner au moins k matchs sur des matchs indépendants
  let dp = [1]; ps.forEach(p => { const n = new Array(dp.length + 1).fill(0); dp.forEach((v, j) => { n[j] += v * (1 - p); n[j + 1] += v * p; }); dp = n; });
  return dp.slice(k).reduce((a, b) => a + b, 0);
}
function renderNations() {
  const C = D.circuit;
  $('#na-h').textContent = t('na_h', C); $('#na-meta').textContent = t('na_meta', C); $('#na-rnote').textContent = t('na_rank_note', R.length);
  // classement des nations
  $('#na-rs').innerHTML = SFS.map(k => `<button data-nrs="${k}" class="${k === naRs ? 'on' : ''}">${t(k)}</button>`).join('');
  $('#na-rs').querySelectorAll('button').forEach(b => b.onclick = () => { naRs = b.dataset.nrs; renderNations(); });
  const byR = naCountries(naRs), nr = L === 'fr' ? 'n°' : '#';
  const rk = Object.entries(byR).filter(([, l]) => l.length >= 2).map(([c, l]) => [c, l, (R[l[0]][naRs] + R[l[1]][naRs]) / 2]).sort((a, b) => b[2] - a[2]);
  $('#na-rank').innerHTML = `<tr><th>#</th><th>${t('h_ctry')}</th><th>${t('na_team')}</th></tr>` +
    rk.slice(0, 20).map(([c, l, v], k) => `<tr><td class="n">${k + 1}</td><td style="white-space:normal">${flagH(c)}<b>${ctryName(c)}</b>
      <div class="meta" style="margin:1px 0 0;font-size:11.5px">${[0, 1].map(j => `<a class="ql" href="#player/${R[l[j]].slug}">${R[l[j]].name}</a> ${fmt(R[l[j]][naRs])}`).join(' · ')}</div></td><td class="n b">${fmt(v)}</td></tr>`).join('');
  // simulateur
  naSf = $('#na-s').value || naSf; $('#na-s').value = naSf;
  const by = naCountries(naSf), list = Object.keys(by).filter(c => by[c].length >= 2).sort((a, b) => ctryName(a).localeCompare(ctryName(b)));
  if (!naSel.a || !by[naSel.a]) naSel.a = rk[0] ? rk[0][0] : list[0];
  if (!naSel.b || !by[naSel.b] || naSel.b === naSel.a) naSel.b = (rk[1] ? rk[1][0] : list[1]);
  const copt = sel => list.map(c => `<option value="${c}"${c === sel ? ' selected' : ''}>${ctryName(c)}</option>`).join('');
  $('#na-a').innerHTML = copt(naSel.a); $('#na-b').innerHTML = copt(naSel.b);
  const team = side => {                           // sélection : simple 1, simple 2, double (2 joueurs) ; par défaut les 2 meilleurs
    const c = naSel[side], l = by[c], cur = naSel[side + 'p'] && naSel[side + 'p'].c === c && naSel[side + 'p'].sf === naSf ? naSel[side + 'p'] : null;
    const pick = cur ? cur.p : [l[0], l[1], l[0], l[1]];
    if (pick[3] === pick[2]) pick[3] = l.find(i => i !== pick[2]);      // un double se joue à deux joueurs différents
    naSel[side + 'p'] = {c, sf: naSf, p: pick};
    const opt = v => l.map(i => `<option value="${i}"${i === v ? ' selected' : ''}>${R[i].name} (${fmt(R[i][naSf])})</option>`).join('');
    $('#na-t' + side).innerHTML = `${flagH(c)}<b>${ctryName(c)}</b>` + [['na_s1', 0], ['na_s2', 1], ['na_dbl', 2], ['', 3]].map(([lb, k]) =>
      `${lb ? `<div class="meta" style="margin:4px 0 0">${t(lb)}</div>` : ''}<select data-ns="${side}" data-k="${k}">${k === 3 ? l.filter(i => i !== pick[2]).map(i => `<option value="${i}"${i === pick[3] ? ' selected' : ''}>${R[i].name} (${fmt(R[i][naSf])})</option>`).join('') : opt(pick[k])}</select>`).join('');
  };
  team('a'); team('b');
  document.querySelectorAll('[data-ns]').forEach(sl => sl.onchange = () => { naSel[sl.dataset.ns + 'p'].p[+sl.dataset.k] = +sl.value; renderNations(); });
  const A = naSel.ap.p, B = naSel.bp.p, v = i => R[i][naSf];
  const dA = (v(A[2]) + v(A[3])) / 2, dB = (v(B[2]) + v(B[3])) / 2;
  const fin = $('#na-f').value !== 'qual';
  const rub = fin ? [[A[1], B[1]], [A[0], B[0]], 'D'] : [[A[0], B[1]], [A[1], B[0]], 'D', [A[0], B[0]], [A[1], B[1]]];
  const ps = rub.map(x => x === 'D' ? naP(dA, dB) : naP(v(x[0]), v(x[1])));
  const pt = naAtLeastK(ps, fin ? 2 : 3), na = ctryName(naSel.a), nb = ctryName(naSel.b);
  $('#na-ba').style.width = (100 * pt) + '%'; $('#na-bb').style.width = (100 * (1 - pt)) + '%';
  $('#na-ba').style.background = pt >= .5 ? '#1d3557' : '#7a8ea8'; $('#na-bb').style.background = pt >= .5 ? '#7a8ea8' : '#1d3557';
  $('#na-ba').textContent = `${na} ${pct(100 * pt, 0)}`; $('#na-bb').textContent = `${pct(100 * (1 - pt), 0)} ${nb}`;
  // chaque match : les % des deux côtés, le favori en gras, et une petite barre
  const side = (html, p, right) => { const f = p > 0.5; return right
    ? `<td class="n${f ? ' b' : ''}" style="${f ? '' : 'color:#888'}">${pct(100 * p, 0)}</td><td${f ? ' style="font-weight:bold"' : ''}>${html}</td>`
    : `<td${f ? ' style="font-weight:bold"' : ''}>${html}</td><td class="n${f ? ' b' : ''}" style="${f ? '' : 'color:#888'}">${pct(100 * p, 0)}</td>`; };
  const mob = window.innerWidth < 760, sn = i => mob ? R[i].name.split(' ').slice(1).join(' ') || R[i].name : R[i].name;   // téléphone : noms de famille
  const mini = p => mob ? '' : `<td style="width:70px;padding:0 4px"><div style="display:flex;height:8px;border-radius:4px;overflow:hidden;background:#c9d3df">${favBar(p).replace('"></div>', ';background:#1d3557"></div>')}</div></td>`;
  $('#na-rub').innerHTML = `<tr><th>${t('na_rub_t')}</th><th colspan="2">${flagH(naSel.a)}${na}</th>${mob ? '' : '<th></th>'}<th colspan="2">${flagH(naSel.b)}${nb}</th></tr>` + rub.map((x, k) => {
    const pa = ps[k], la = x === 'D' ? `${sn(A[2])} / ${sn(A[3])}` : plink(x[0], sn(x[0])), lb = x === 'D' ? `${sn(B[2])} / ${sn(B[3])}` : plink(x[1], sn(x[1]));
    return `<tr><td>${x === 'D' ? t('na_dbl_lbl') : k + 1}</td>${side(la, pa, false)}${mini(pa)}${side(lb, 1 - pa, true)}</tr>`; }).join('');
  // point 16 : Coupe Davis 2027, 1er tour des qualifications (tirage officiel ; chances sur dur avec les 2 meilleurs de chaque pays)
  const TN = D.tnext; $('#na-next-b').style.display = TN ? '' : 'none';
  if (TN) {
    $('#na-next-m').textContent = TN.m ? TN.m[+(L === 'fr')] : t('na_next_m');
    if (TN.t) $('#na-next-b h2').textContent = TN.t[+(L === 'fr')];   // 23/12 : titre propre à la BJK Cup côté WTA
    const tsf = i => (TN.s && TN.s[i]) || 'hard', by_ = {};      // 27/12 : surface choisie par le pays qui reçoit (dur tant qu'elle n'est pas annoncée)
    const pp = x => x >= .995 ? '>' + pct(99, 0) : x <= .005 ? '<' + pct(1, 0) : pct(100 * x, 0);   // jamais « 100 % » : rien n'est joué d'avance
    const tieP = (a, b, sf) => { const bh = by_[sf] = by_[sf] || naCountries(sf), vh = i => R[i][sf], A = bh[a], B = bh[b]; if (!A || !B || A.length < 2 || B.length < 2) return null;
      const r = [[A[0], B[1]], [A[1], B[0]], 'D', [A[0], B[0]], [A[1], B[1]]], dA = (vh(A[0]) + vh(A[1])) / 2, dB = (vh(B[0]) + vh(B[1])) / 2;
      return naAtLeastK(r.map(x => x === 'D' ? naP(dA, dB) : naP(vh(x[0]), vh(x[1]))), 3); };
    const tieRes = (a, b) => { const x = (D.ties || []).find(y => y.d >= TN.d1 && y.d <= TN.d2.slice(0, 8) + '20' && y.c.includes(a) && y.c.includes(b));
      if (!x || x.w[0] === x.w[1] || Math.max(...x.w) < 3) return null; const k = x.w[0] > x.w[1] ? 0 : 1; return {win: x.c[k], s: `${x.w[k]}–${x.w[1 - k]}`}; };
    const side = v => { if (typeof v === 'string') return `${flagH(v)}<b>${ctryName(v)}</b>`;
      const [a, b] = TN.ties[v], r = tieRes(a, b); return r ? `${flagH(r.win)}<b>${ctryName(r.win)}</b>` : `${flagH(a)}${ctryName(a)} / ${flagH(b)}${ctryName(b)}`; };
    const vn = i => TN.v && TN.v[i] ? `<div class="meta" style="margin:2px 0 0">${esc(TN.v[i][+(L === 'fr')])}</div>` : '';   // 23/12 : lieu, quand il est officiel
    $('#na-next').innerHTML = TN.ties.map(([a, b], i) => { const r = tieRes(a, b);
      if (r) return `<div class="na-tie na-nx off"><div class="na-nxr"><span>${r.win === a ? '<b>' : ''}${flagH(a)}${ctryName(a)}${r.win === a ? '</b>' : ''} – ${r.win === b ? '<b>' : ''}${flagH(b)}${ctryName(b)}${r.win === b ? '</b>' : ''}</span><span class="p"><b>${r.s}</b></span></div>${vn(i)}</div>`;
      const p = tieP(a, b, tsf(i)), fa = p != null && p >= .5;
      return `<div class="na-tie na-nx${p == null ? ' off' : ''}" data-ta="${a}" data-tb="${b}" data-ts="${tsf(i)}"><div class="na-nxr"><span>${fa ? '<b>' : ''}${flagH(a)}${ctryName(a)}${fa ? '</b>' : ''} – ${p != null && !fa ? '<b>' : ''}${flagH(b)}${ctryName(b)}${p != null && !fa ? '</b>' : ''}</span>
        <span class="p">${p == null ? t('na_next_na') : `${pp(p)} – ${pp(1 - p)}`}</span></div>${p == null ? '' : `<div class="na-nxb">${favBar(p)}</div>`}${vn(i)}</div>`; }).join('');
    $('#na-next-x').innerHTML = (TN.r2 ? `<div class="na-r2h">${t('na_r2_t', TN.r2d[+(L === 'fr')])}</div><div class="meta" style="margin:0 0 4px">${t('na_r2_m', ctryName(TN.bye))}</div>` +
      TN.r2.map(([u, v]) => `<div class="na-tie na-r2">${side(u)} <span class="meta" style="margin:0">–</span> ${side(v)}</div>`).join('') : '') + `<div class="na-nxx" style="margin-top:8px">${flagH(TN.wc)}${t('na_next_wc', '<b>' + ctryName(TN.wc) + '</b>')}</div>`;
    document.querySelectorAll('.na-nx:not(.off)').forEach(el => el.onclick = () => {
      naSel.a = el.dataset.ta; naSel.b = el.dataset.tb; $('#na-s').value = naSf = el.dataset.ts; $('#na-f').value = 'qual';
      renderNations(); $('#na-sim-b').scrollIntoView({behavior: 'smooth', block: 'start'}); });
  }
  // rencontres récentes
  const T = D.ties || [];
  $('#na-ties').innerHTML = !T.length ? t('na_none') : T.slice(0, 15).map(x => `<div class="na-tie"><div><b>${flagH(x.c[0])}${ctryName(x.c[0])} ${x.w[0]}–${x.w[1]} ${flagH(x.c[1])}${ctryName(x.c[1])}</b>
      <span class="meta" style="margin:0"> · ${esc(x.n)} · ${dt(x.d.slice(8, 10) + ' ' + ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][+x.d.slice(5, 7) - 1] + ' ' + x.d.slice(2, 4))}</span></div>
      <div class="meta" style="margin:2px 0 0">${x.r.map(m => `${oppL(m[1], m[0], m[2])} ${t('na_bt')} ${oppL(m[4], m[3], m[5])} ${esc(m[6])}`).join('<br>')}</div></div>`).join('');
}
document.addEventListener('change', e => { if (['na-a', 'na-b'].includes(e.target.id)) { naSel[e.target.id === 'na-a' ? 'a' : 'b'] = e.target.value; renderNations(); }
  if (['na-s', 'na-f'].includes(e.target.id)) renderNations(); });

// point 10 bis : historique d'un tournoi (finales depuis 1990) ; D.evh chargé à part dans la version publiée
let EVK = null;
const CTRY_FIX = {tw: ['Chinese Taipei', 'Taipei chinois'], gb: ['Great Britain', 'Grande-Bretagne']};   // noms utilisés par l'ATP et la Coupe Davis
const ctryName = c => { if (CTRY_FIX[c]) return CTRY_FIX[c][+(L === 'fr')]; try { return new Intl.DisplayNames([L], {type: 'region'}).of(c.toUpperCase()); } catch (e) { return c.toUpperCase(); } };
function evData(cb) {
  if (D.evh) return cb();
  $('#ev-list').innerHTML = '<tr><td>…</td></tr>';
  fetch((CIRCUIT === 'wta' ? 'data/events_wta.json' : 'data/events.json') + VQ).then(r => r.json()).then(j => { D.evh = j; cb(); }).catch(() => {});
}
function renderEvent() { evData(drawEvent); }
// ---- point 9 : tableau complet d'un tournoi passé (#draw/<id>), à partir de nos données de matchs, chargé à la demande
let PDID = '', PDR = null;
const PD_SF = {Hard: 'H', Clay: 'CL', Grass: 'G', Indoor: 'IH', Carpet: 'IH'};
const PDC = {};
const pdA = (id, html) => id ? `<a class="ql" href="#draw/${encodeURIComponent(id)}" title="${t('pd_link')}">${html}</a>` : html;
function pdData(id) {
  if (D.pdd && D.pdd[id]) return Promise.resolve(D.pdd[id]);
  if (!PDC[id]) PDC[id] = fetch(`data/${CIRCUIT === 'wta' ? 'pdw' : 'pd'}/${encodeURIComponent(id)}.json` + VQ).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); });
  return PDC[id];
}
function pdRound(rd, n) {                                   // n = nombre de matchs du tour
  const left = 2 * n;
  if (rd === 'F') return t('pd_f'); if (rd === 'SF') return t('pd_sf'); if (rd === 'QF') return t('pd_qf'); if (left === 16) return t('pd_r16');
  return t('pd_rn', null);
}
function renderPD() {
  const el = $('#pd-app'); if (!el) return;
  el.innerHTML = `<div class="meta" style="padding:20px 0">${t('dr_load')}</div>`;
  const want = PDID;
  pdData(want).then(d => { if (PDID === want) drawPD(d); }).catch(() => { if (PDID === want) el.innerHTML = `<div class="meta" style="padding:20px 0">${t(D.pdd ? 'pd_alone' : 'pd_err')}</div>`; });
}
// Masters de fin d'année : les deux poules, retrouvées d'après qui a joué contre qui, avec le classement de chaque poule
function pdGroups(d, who, ln, R) {
  const adj = {}; d.rr.forEach(([a, b]) => { (adj[a] = adj[a] || new Set()).add(b); (adj[b] = adj[b] || new Set()).add(a); });
  const seen = new Set(), groups = [];
  Object.keys(adj).map(Number).forEach(s => { if (seen.has(s)) return; const g = [], st = [s]; seen.add(s);
    while (st.length) { const x = st.pop(); g.push(x); adj[x].forEach(y => { if (!seen.has(y)) { seen.add(y); st.push(y); } }); } groups.push(g); });
  const sd = i => +(d.p[i][3] || 99);
  groups.sort((a, b) => Math.min(...a.map(sd)) - Math.min(...b.map(sd)));
  const semis = new Set(); (R.find(r => r[0] === 'SF') || [null, []])[1].forEach(m => { semis.add(m[0]); semis.add(m[1]); });
  const setsOf = sc => String(sc || '').split(/\s+/).map(x => x.match(/^(\d+)-(\d+)/)).filter(Boolean).map(m => [+m[1], +m[2]]);
  const done = (x, y) => (x >= 6 && x - y >= 2) || x === 7;           // set terminé (pas le set interrompu d'un abandon)
  return groups.map((g, gi) => {
    const S = {}; g.forEach(i => S[i] = {i, w: 0, l: 0, sw: 0, sl: 0, gw: 0, gl: 0});
    const ms = d.rr.filter(m => g.includes(m[0]));
    ms.forEach(([w, l, , sc]) => { S[w].w++; S[l].l++;
      setsOf(sc).forEach(([a, b]) => { S[w].gw += a; S[w].gl += b; S[l].gw += b; S[l].gl += a;
        if (done(a, b)) { S[w].sw++; S[l].sl++; } else if (done(b, a)) { S[l].sw++; S[w].sl++; } }); });
    const h2h = (a, b) => ms.some(m => m[0] === a && m[1] === b) ? -1 : ms.some(m => m[0] === b && m[1] === a) ? 1 : 0;
    const pr = (x, y) => (x + y) ? x / (x + y) : 0;
    const rows = Object.values(S).sort((a, b) => b.w - a.w || (Object.values(S).filter(o => o.w === a.w).length === 2 ? h2h(a.i, b.i) : 0)
      || pr(b.sw, b.sl) - pr(a.sw, a.sl) || pr(b.gw, b.gl) - pr(a.gw, a.gl));
    return `<div class="box" style="margin-bottom:10px"><h2>${t('pd_group', String.fromCharCode(65 + gi))}</h2><div class="boxin">
      <table><tr><th>#</th><th>${t('h_player')}</th><th>${t('pd_wl')}</th><th>${t('pd_sets')}</th><th>${t('pd_games')}</th></tr>` +
      rows.map((r, k) => `<tr${semis.has(r.i) ? ' class="pdq"' : ''}><td class="n">${k + 1}</td><td>${semis.has(r.i) ? '<b>' : ''}${who(r.i)}${semis.has(r.i) ? '</b>' : ''}</td><td class="n"><b>${r.w}-${r.l}</b></td><td class="n">${r.sw}-${r.sl}</td><td class="n">${r.gw}-${r.gl}</td></tr>`).join('') +
      `</table><div class="meta" style="margin:4px 0 8px">${t('pd_q')}</div><div class="pd-g">${ms.map(m => `<div class="st-m">${ln(m[0], esc(m[3]), 'win')}${ln(m[1], '', 'lose')}</div>`).join('')}</div></div></div>`;
  }).join('');
}
function drawPD(d) {
  const P = d.p, R = d.r, y = d.d.slice(0, 4), NR = R.length, SIZE = NR ? 2 * R[0][1].length : 0;
  const tag = p => p[3] ? ` <small class="st-sd">[${p[3]}]</small>` : p[4] ? ` <small class="st-sd">(${esc(p[4])})</small>` : '';
  const who = i => i < 0 ? `<span class="z">${t('pd_bye')}</span>` : oppL(P[i][2], P[i][0], P[i][1]) + tag(P[i]);
  const nmT = d.lv === 'O' ? (L === 'fr' ? 'Jeux olympiques' : 'Olympics') : t('tour', d.n);
  const fin = NR && R[NR - 1][0] === 'F' ? R[NR - 1][1][0] : null;
  const champ = fin ? fin[fin[2]] : -1, runner = fin ? fin[1 - fin[2]] : -1;
  const labels = R.map(([rd, ms], k) => rd === 'F' || rd === 'SF' || rd === 'QF' || 2 * ms.length === 16 ? pdRound(rd, ms.length) : (L === 'fr' ? (k === 0 ? '1er tour' : `${k + 1}e tour`) : `R${k + 1}`));
  // ---- vrai tableau (même présentation que le tableau « Et si ? » des tournois en cours) : une colonne par tour
  const ln = (i, right, cls) => `<div class="st-l ${cls}"><span>${who(i)}</span><b>${right}</b></div>`;
  const box = m => { if (!m) return '<div class="st-m"></div>'; const [a, b, w, sc] = m, wi = w ? b : a, li = w ? a : b;
    return `<div class="st-m">${ln(wi, esc(sc), 'win')}${ln(li, '', 'lose')}</div>`; };
  const column = (k, j0, j1) => { let s = ''; for (let j = j0; j < j1; j++) s += box(R[k][1][j]);
    return `<div class="st-rd"><div class="st-rh">${labels[k]}</div><div class="st-rb">${s}</div></div>`; };
  const V = [];
  if (d.rr.length) V.push([t('pd_rr'), null]);                     // Masters de fin d'année : les poules d'abord
  if (SIZE < 16) V.push([t(d.rr.length ? 'pd_ko' : 'pd_all'), () => R.map((r, k) => column(k, 0, r[1].length)).join('')]);
  else {
    const quarter = SIZE / 4, lastK = NR - 3;
    V.push([t('pd_qff'), () => { let s = ''; for (let k = lastK; k < NR; k++) s += column(k, 0, R[k][1].length); return s; }]);
    for (let q = 0; q < 4; q++) V.push([t('pd_part', q + 1), () => { let s = '';
      for (let k = 0; k <= lastK; k++) s += column(k, q * (quarter >> (k + 1)), (q + 1) * (quarter >> (k + 1))); return s; }]);
  }
  if (PDR == null || +PDR >= V.length) PDR = '0';
  const cur = V[+PDR];
  const body = cur[1] ? `<div class="st-bwrap"><div class="st-bv">${cur[1]()}</div></div>` : pdGroups(d, who, ln, R);
  // parcours du vainqueur
  // 8/12 (Cyrus) : aux Finals (poules), chaque match porte « Victoire » / « Défaite » en vert / rouge (le vainqueur peut perdre en poule)
  const res = won => d.rr.length ? `<td><span class="pd-res ${won ? 'v' : 'd'}">${t(won ? 'pd_win' : 'pd_loss')}</span></td>` : '';
  const rrPath = champ < 0 ? [] : d.rr.filter(m => m[0] === champ || m[1] === champ).map(m => `<tr><td class="meta" style="margin:0">${t('pd_rr')}</td>${res(m[0] === champ)}<td>${who(m[0] === champ ? m[1] : m[0])}</td><td style="white-space:nowrap">${esc(m[3])}</td></tr>`);
  const path = champ < 0 ? [] : rrPath.concat(R.map(([rd, ms_], k) => { const m = ms_.find(x => x[0] === champ || x[1] === champ); if (!m) return null;
    const o = m[0] === champ ? m[1] : m[0]; return o < 0 ? null : `<tr><td class="meta" style="margin:0">${labels[k]}</td>${res(m[m[2] ? 1 : 0] === champ)}<td>${who(o)}</td><td style="white-space:nowrap">${esc(m[3])}</td></tr>`; }).filter(Boolean));
  $('#pd-app').innerHTML = `<div class="pd-h">${flagH(d.iso || tIso(d.n))}<h1>${esc(nmT)} ${y}</h1>${d.lv ? `<span class="ct ${PCLS[d.lv] || ''}">${catLbl(d.lv, d.n, 0)}</span>` : ''}${d.s && PD_SF[d.s] ? sfChip(PD_SF[d.s]) : ''}</div>
    <div class="meta">${t('pd_meta', dfmt(d.d), d.rr.length ? P.length : SIZE, d.rr.length > 0)}</div>
    ${fin ? `<div class="pd-ch">🏆 ${t('pd_champ')} <b>${who(champ)}</b> ${t('pd_beat')} ${who(runner)} <span style="white-space:nowrap">${esc(fin[3])}</span></div>` : ''}
    <div class="st-vbar">${V.map((v, i) => `<button class="st-vb${String(i) === PDR ? ' on' : ''}" data-pr="${i}">${v[0]}</button>`).join('')}</div>
    ${body}
    ${path.length ? `<div class="box" style="margin-top:14px"><h2>${t('pd_path', P[champ][0])}</h2><div class="boxin"><table class="pd-path">${path.join('')}</table></div></div>` : ''}
    <div class="meta" style="margin-top:10px">${t('pd_note')}</div>`;
  $('#pd-app').querySelectorAll('[data-pr]').forEach(b => b.onclick = () => { PDR = b.dataset.pr; drawPD(d); });
}
function drawEvent() {
  const k = EVK, rows = (D.evh && D.evh[k]) || [], ce = [...D.cal.events, ...(D.cal.ch || [])].find(e => e.hk === k);
  const nr = rows[0], nm = ce ? ce.name : nr ? nr[0] && (k.startsWith('C|') ? k.slice(2) : k) : k;
  const iso = ce ? (ce.iso || tIso(ce.name)) : nr && nr[10];
  $('#ev-h').innerHTML = flagH(iso) + (ce ? t('tour', ce.name) : esc(nm));
  $('#ev-meta').innerHTML = ce ? [catChip(ce.cat, ce.lvl), sfChip(ce.surf), t('ev_meta', dfmt(ce.d, ce.sure))].join(' ') : '';
  const who = (n, i, is) => oppL(i, n, is);
  if (!rows.length) { ['#ev-holder', '#ev-holder2', '#ev-most', '#ev-most2', '#ev-n', '#ev-n2', '#ev-most-t', '#ev-ctry'].forEach(s => $(s).innerHTML = ''); $('#ev-list').innerHTML = `<tr><td>${t('ev_none')}</td></tr>`; return; }
  $('#ev-holder').innerHTML = who(nr[1], nr[2], nr[3]); $('#ev-holder2').innerHTML = t('ev_last', nr[0], esc(nr[7]));
  const cnt = {}; rows.forEach(x => { const c = cnt[x[1]] || (cnt[x[1]] = {n: 0, i: x[2], iso: x[3], y: []}); c.n++; c.y.push(x[0]); });
  const top = Object.entries(cnt).sort((a, b) => b[1].n - a[1].n || Math.max(...b[1].y) - Math.max(...a[1].y));
  const best = top.filter(x => x[1].n === top[0][1].n);
  $('#ev-most').innerHTML = top[0][1].n < 2 ? '–' : best.length > 2 ? t('ev_tie', best.length) : best.map(([n, c]) => who(n, c.i, c.iso)).join(' / ');
  $('#ev-most2').innerHTML = top[0][1].n < 2 ? t('ev_none2') : t('pl_titles', top[0][1].n);
  const first = Math.min(...rows.map(x => x[0]));
  $('#ev-n').textContent = rows.length; $('#ev-n2').textContent = t('ev_since', first);
  const two = top.filter(x => x[1].n >= 2);
  $('#ev-most-t').innerHTML = two.length ? `<tr><th>${t('h_player')}</th><th>${t('h_titles')}</th><th>${t('h_year')}</th></tr>` + two.slice(0, 10).map(([n, c]) =>
    `<tr><td>${who(n, c.i, c.iso)}</td><td class="n b">${c.n}</td><td style="white-space:normal">${c.y.slice().sort().join(', ')}</td></tr>`).join('') : `<tr><td>${t('ev_none2')}</td></tr>`;
  const cc = {}; rows.forEach(x => { if (x[3]) cc[x[3]] = (cc[x[3]] || 0) + 1; });
  $('#ev-ctry').innerHTML = Object.entries(cc).sort((a, b) => b[1] - a[1]).slice(0, 8).map(([c, n]) => `<tr><td>${flagH(c)}${ctryName(c)}</td><td class="n b">${n}</td></tr>`).join('');
  const srf = s => s ? (t(s === 'Carpet' ? 'carpet' : (SURF_KEY[s] || s.toLowerCase())) || s) : '–';
  $('#ev-list').innerHTML = `<tr><th>${t('h_year')}</th><th>${t('h_champ')}</th><th>${t('h_finalist')}</th><th>${t('h_score')}</th><th>${t('h_surf')}</th></tr>` +
    rows.map(x => `<tr><td>${pdA(x[11], x[0])}</td><td><b>${who(x[1], x[2], x[3])}</b></td><td>${who(x[4], x[5], x[6])}</td><td style="white-space:nowrap">${pdA(x[11], esc(x[7]))}</td><td>${srf(x[8])}</td></tr>`).join('');
}
// point 16 : « ≈ » devant une date estimée d'après le tour (la source ne donne parfois que le début du tournoi)
const edt = (d, e) => e ? `<span title="${t('d_est')}" style="cursor:help">≈&nbsp;${dt(d)}</span>` : dt(d);
const scT = sc => L === 'fr' ? String(sc || '').replace(/\s*\bRET\b/, ' ab.') : sc;   // point 14e : abandon (RET → ab. en français)
function fillPlayer(I, P) {
  window._curP = P;                                        // pour le visuel à partager (point 15)
  const nr = L === 'fr' ? 'n°' : '#', b = P.bio || {}, sep = ' · ';
  $('#pl-meta').innerHTML = [I.ioc, b.age && t('pl_age', b.age), b.ht && num((b.ht / 100).toFixed(2)) + ' m', b.hand && t('pl_hand', b.hand),
    P.last_day && `${t('last_match')} ${edt(P.last_day, P.last_e)}`, I.rb ? `<a class="ql" href="#method/4">${t('pl_rb')}</a>` : '', I.n14 ? `<a class="ql" href="#method/2">${t('pl_rhythm', I.n14)}</a>` : ''].filter(Boolean).join(sep);
  const rc = P.record, wl = x => `${x[0]}${L === 'fr' ? '-' : '–'}${x[1]}`;
  $('#pl-wl').textContent = wl(rc.all);
  $('#pl-wls').innerHTML = [t('pl_titles', P.titles), t('pl_vs10', ...rc.top10)].join(sep);
  const wp = x => x[0] + x[1] ? pct(100 * x[0] / (x[0] + x[1]), 0) : '–';
  $('#pl-rec').innerHTML = `<tr><th></th><th>${t('h_wl')}</th><th>${t('h_wpct')}</th></tr>` +
    [['pl_all', rc.all], ['hard', rc.hard], ['clay', rc.clay], ['grass', rc.grass], ['indoor', rc.indoor || [0, 0]], ['pl_main', rc.main], ['pl_top10', rc.top10]]
      .map(([k, x], j) => `<tr><td style="white-space:normal">${j === 0 ? '<b>' + t(k) + '</b>' : SFS.includes(k) ? `<a class="ql" href="#surface/${k}">${t(k)}</a>` : t(k)}</td><td class="n">${wl(x)}</td><td class="n${j === 0 ? ' b' : ''}">${wp(x)}</td></tr>`).join('');
  const bw = P.best;
  $('#pl-best').innerHTML = bw ? t('pl_best_txt', `<b>${oppL(bw.opp_i, bw.opp, bw.opp_iso)}</b>`, fmt(bw.opp_note), tf(bw.t), t('round', bw.rd), edt(bw.date, bw.e)) + ` · <b>${scT(bw.score)}</b>` : t('pl_nobest');
  $('#pl-recent').innerHTML = `<tr><th>${t('h_date')}</th><th>${t('h_tourn')}</th><th>${t('h_rd')}</th><th>${t('h_opp')}</th><th>${t('h_opprt')}</th><th></th><th>${t('h_score')}</th><th>${t('h_dur')}</th><th>${t('h_pts')}</th></tr>` +
    P.recent.map(m => `<tr><td style="white-space:nowrap">${edt(m.date, m.e)}</td><td>${pdA(m.tid, tf(m.t))}</td><td>${t('round', m.rd)}</td><td>${oppL(m.opp_i, m.opp, m.opp_iso)}</td><td class="n">${fmt(m.opp_note)}</td>
    <td class="${m.res === 'W' ? 'up' : 'down'}">${m.res === 'W' ? t('win') : t('loss')}</td><td>${scT(m.score)}</td><td class="n">${dur(m.min) || '–'}</td><td class="n">${pct(m.dom)}</td></tr>`).join('');
  $('#pl-dur').innerHTML = (I.m3 || I.m5) ? t('pl_dur', dur(I.m3), I.n3, dur(I.m5), I.n5) : '';
  renderPal(P.pal || []);
  renderFiche(I, P);
  // courbe 24 mois (les mois sans note fiable sont laissés vides)
  const mob = window.innerWidth < 760, h = P.history, W = mob ? 400 : 820, H = mob ? 210 : 190, Lm = 34, B = 25, Tm = 14;
  $('#pl-chart').setAttribute('viewBox', `0 0 ${W} ${H}`);
  const vals = h.map(x => x[1]).filter(v => v != null);
  if (vals.length < 2) return;
  const lo = Math.floor(Math.min(...vals) - 2), hi = Math.min(100, Math.ceil(Math.max(...vals) + 2));
  const x = k => Lm + k * (W - Lm - 10) / (h.length - 1), y = v => Tm + (hi - v) * (H - Tm - B) / (hi - lo);
  let s = '';
  for (let g = lo; g <= hi; g += Math.max(1, Math.round((hi - lo) / 4))) s += `<line x1="${Lm}" x2="${W - 10}" y1="${y(g)}" y2="${y(g)}" stroke="#eee"/><text x="${Lm - 6}" y="${y(g) + 4}" font-size="11" text-anchor="end" fill="#888">${g}</text>`;
  h.forEach((p, k) => { if (k % (mob ? 6 : 3) === 0 || k === h.length - 1) s += `<text x="${x(k)}" y="${H - 6}" font-size="11" text-anchor="middle" fill="#888">${dt(p[0])}</text>`; });
  let seg = [];
  const flush = () => { if (seg.length > 1) s += `<polyline fill="none" stroke="#1d3557" stroke-width="2" points="${seg.join(' ')}"/>`;
                        else if (seg.length === 1) s += `<circle cx="${seg[0].split(',')[0]}" cy="${seg[0].split(',')[1]}" r="2" fill="#1d3557"/>`; seg = []; };
  h.forEach((p, k) => { if (p[1] == null) flush(); else seg.push(x(k) + ',' + y(p[1])); }); flush();
  const lv = h.at(-1)[1];
  s += `<circle cx="${x(h.length - 1)}" cy="${y(lv)}" r="4" fill="#1d3557"/><text x="${x(h.length - 1) - 6}" y="${y(lv) - 8}" font-size="12" font-weight="bold" text-anchor="end">${fmt(lv)}</text>`;
  $('#pl-chart').innerHTML = s;
}
$('#pq').onchange = () => { const k = BYNAME[$('#pq').value] ?? R.findIndex(r => r.name.toLowerCase().includes($('#pq').value.toLowerCase()));
  if (k != null && k >= 0) { $('#pq').value = ''; location.hash = '#player/' + R[k].slug; } };

function bo5(p) { let lo = 0, hi = 1, s; for (let k = 0; k < 40; k++) { s = (lo + hi) / 2; if (s * s * (3 - 2 * s) > p) hi = s; else lo = s; }
  s = (lo + hi) / 2; const q = 1 - s; return s ** 3 * (1 + 3 * q + 6 * q * q); }
function renderPredictor() {
  const keep = [$('#pa').value, $('#pb').value];
  const opts = R.map((r, i) => `<option value="${i}">${r.name} (${fmt(r.note)})</option>`).join('');
  $('#pa').innerHTML = opts; $('#pb').innerHTML = opts;
  $('#pa').value = keep[0] || 0; $('#pb').value = keep[1] || 1;
  const a = R[$('#pa').value], b = R[$('#pb').value], sf = $('#ps').value;
  const RH = 6.25;                                                   // bonus de rythme (Elo par match sur 14 jours)
  const RB = D.retback || 0;                                         // point 14e : malus au 1er match après un abandon
  const YB = x => x.yb || 0;                                          // point 8c : prime jeunesse / tendance (Elo)
  const rdiff = RH * ((a.n14 || 0) - (b.n14 || 0)) - RB * ((a.rb || 0) - (b.rb || 0)) + YB(a) - YB(b);
  const ua = US(a, b);                                                // point 8b
  let p = 1 / (1 + Math.pow(10, -(((a[sf] - b[sf]) * 15 + rdiff) * PS * ua) / 400));   // note /100 -> échelle Elo, + rythme
  if ($('#pbo').value === '5') p = bo5(p);
  $('#ba').style.width = (100 * p) + '%'; $('#bb').style.width = (100 * (1 - p)) + '%';
  $('#ba').style.background = p >= .5 ? '#1d3557' : '#7a8ea8'; $('#bb').style.background = p >= .5 ? '#7a8ea8' : '#1d3557';
  $('#ba').textContent = `${a.name} ${pct(100 * p, 0)}`; $('#bb').textContent = `${pct(100 * (1 - p), 0)} ${b.name}`;
  const p0 = 1 / (1 + Math.pow(10, -(((a[sf] - b[sf]) * 15 - RB * ((a.rb || 0) - (b.rb || 0)) + YB(a) - YB(b)) * PS * ua) / 400)), dr = 100 * (p - (($('#pbo').value === '5') ? bo5(p0) : p0));
  const p1 = 1 / (1 + Math.pow(10, -(((a[sf] - b[sf]) * 15 - RB * ((a.rb || 0) - (b.rb || 0)) + RH * ((a.n14 || 0) - (b.n14 || 0))) * PS * ua) / 400)), dy = 100 * (p - (($('#pbo').value === '5') ? bo5(p1) : p1));
  const rbl = [a, b].filter(x => x.rb).map(x => t('rb_line', x.name)).join('<br>');
  const young = Math.abs(dy) < 0.5 ? '' : '<br>' + t('young_line', dy > 0 ? a.name : b.name, pct(Math.abs(dy), 1));
  const pu = 1 / (1 + Math.pow(10, -(((a[sf] - b[sf]) * 15 + rdiff) * PS) / 400)), du = 100 * (p - (($('#pbo').value === '5') ? bo5(pu) : pu));   // point 8b
  const uncl = Math.abs(du) < 0.5 ? '' : '<br>' + t('unc_line', p >= .5 ? a.name : b.name, pct(Math.abs(du), 1), ((a.u || 0) >= (b.u || 0) ? a : b).name);
  const rhythm = (rbl ? '<br>' + rbl : '') + young + uncl + ((a.n14 || 0) === (b.n14 || 0) ? '' : '<br>' + t('rhythm_line', Math.abs(dr) < 0.5 ? null : (dr > 0 ? a.name : b.name), pct(Math.abs(dr), 1), a.name, a.n14 || 0, b.name, b.n14 || 0));
  $('#pexp').innerHTML = t('pred_exp', t(sf), a.name, fmt(a[sf]), b.name, fmt(b[sf]), fmt(Math.abs(a[sf] - b[sf]))) + rhythm +
    `<br><span style="color:#888">ⓘ ${t('pred_lock')}</span>`;
  $('#pmkt').innerHTML = marketLine(+$('#pa').value, +$('#pb').value, p);
  window._pred = {a: +$('#pa').value, b: +$('#pb').value, sf, bo: $('#pbo').value, p};   // pour le visuel à partager (point 15)
  renderCompare(+$('#pa').value, +$('#pb').value, sf);
  const T8 = R.slice(0, 8);
  $('#grid-t').textContent = t('grid_t', t(sf).toLowerCase());
  $('#grid').innerHTML = '<tr><th></th>' + T8.map(r => `<th>${r.name.split(' ').slice(-1)[0]}</th>`).join('') + '</tr>' +
    T8.map(ra => `<tr><td><b>${plink(ra.rank - 1)}</b></td>` + T8.map(rb => {
      if (ra === rb) return '<td class="z" style="text-align:center">–</td>';
      const q = 100 / (1 + Math.pow(10, -(ra[sf] - rb[sf]) * 15 * PS * US(ra, rb) / 400));
      return `<td class="n" style="background:rgba(70,140,40,${(Math.max(q - 50, 0) / 50 * 0.6).toFixed(2)})">${pct(q, 0)}</td>`;
    }).join('') + '</tr>').join('');
}

const dur = m => m ? Math.floor(m / 60) + 'h' + String(m % 60).padStart(2, '0') : '';
const SURF_KEY = {Hard: 'hard', Clay: 'clay', Grass: 'grass', Carpet: 'hard', Indoor: 'indoor'};
const monthYear = iso => { const d = new Date(iso + 'T12:00:00'); return d.toLocaleDateString(L === 'fr' ? 'fr-FR' : 'en-GB', {month: 'short', year: 'numeric'}); };
function card(i, sf) {
  const r = R[i], f = D.form[i] || [], w = f.filter(x => x[5] === 'W').length;
  const nr = L === 'fr' ? 'n°' : '#';
  const sq = f.slice().reverse().map(x => `<span class="sq ${x[5]}" title="${monthYear(x[0])} · ${t('tour', x[1])} ${t('round', x[2])} · ${x[4]} · ${x[6]}">${x[5] === 'W' ? t('win') : t('loss')}</span>`).join('');
  return `<div style="display:flex;align-items:flex-end;gap:12px"><div><div class="big">${fmt(r.note)}</div><div class="meta"><a class="ql" href="#method/2">Seeded Rating</a> /100</div></div>
    <div style="margin-bottom:10px">${spark(r.spark, 150, 38)}<div class="meta" style="margin:0;text-align:center">${t('h_trend')}</div></div></div>
    <div class="kv"><span>${t('srank')}</span><b><a class="ql" href="#rating">${nr}${r.rank}</a></b></div>
    <div class="kv"><span>${t('atprank')}</span><b${r.atp_old ? ` title="${t('rk_old', dRk(r.atp_d))}"` : ''}>${atpTxt(r, nr)}</b></div>
    <div class="kv"><span><a class="ql" href="#rating/${sf}">${t('surf_rt', t(sf))}</a></span><b>${fmt(r[sf])}</b></div>
    ${['sv', 'rt'].map(v => { const val = skv(r, v, sf);
      return `<div class="kv"><span><a class="ql" href="${rHash(v, sf)}">${t('v_' + v)}</a> <span class="meta" style="margin:0">(${t(sf).toLowerCase()})</span></span><b>${val == null ? '–' : pct(val) + ` <span class="meta" style="margin:0;font-weight:normal">${nr}${skRank(r, v, sf)}</span>`}</b></div>`; }).join('')}
    <div class="kv"><span>${t('cmp_dur', $('#pbo').value)}</span><b>${dur(r['m' + $('#pbo').value]) || '–'}</b></div>
    <div class="kv"><span>${t('trend')}</span><b class="${r.d30 > 0 ? 'up' : r.d30 < 0 ? 'down' : ''}">${r.d30 == null ? '–' : (r.d30 > 0 ? '+' : '') + fmt(r.d30)}</b></div>
    <div style="margin-top:8px"><b>${t('form_t')}</b> <span class="meta">(${t('rec', w, f.length - w)})</span></div><div style="margin-top:4px">${sq}</div>`;
}
function renderCompare(a, b, sf) {
  $('#ca-h').innerHTML = plink(a); $('#cb-h').innerHTML = plink(b);
  $('#ca').innerHTML = card(a, sf); $('#cb').innerHTML = card(b, sf);
  if (a === b) { $('#ch').innerHTML = ''; return; }
  if (!D.h2h) {                                   // face-à-face chargé à la demande (fichier séparé)
    $('#ch').innerHTML = '<div class="h2hsub" style="margin:30px 0">…</div>';
    if (!window._h2hLoading) { window._h2hLoading = fetch((CIRCUIT === 'wta' ? 'data/h2h_wta.json' : 'data/h2h.json') + VQ).then(r => r.json()).then(j => { D.h2h = j; renderPredictor(); }).catch(() => {}); }
    return;
  }
  const key = Math.min(a, b) + '-' + Math.max(a, b), list = (D.h2h[key] || []).slice().reverse();
  if (!list.length) { $('#ch').innerHTML = `<div class="h2hsub" style="margin:30px 0">${t('never')}</div>`; return; }
  const winnerIdx = m => m[4] === 0 ? Math.min(a, b) : Math.max(a, b);
  const wa = list.filter(m => winnerIdx(m) === a).length, wb = list.length - wa;
  const onS = list.filter(m => sf === 'hard' ? ['hard', 'indoor'].includes(SURF_KEY[m[3]]) : SURF_KEY[m[3]] === sf), sa = onS.filter(m => winnerIdx(m) === a).length;
  const last = list[0], lw = winnerIdx(last);
  const ln = s => s.split(' ').slice(-1)[0];
  let h = `<div class="h2hbig">${ln(R[a].name)}<b>${wa} – ${wb}</b>${ln(R[b].name)}</div>
    <div class="h2hsub">${t('on_surf', t(sf))}${L === 'fr' ? ' :' : ':'} <b>${sa} – ${onS.length - sa}</b> · ${t('last_meet')}${L === 'fr' ? ' :' : ':'} ${tf(last[1])} ${last[0].slice(0, 4)} (${t('round', last[2])}), ${t('won', R[lw].name)} ${last[5]}</div>
    <table><tr><th>${t('h_date2')}</th><th>${t('h_tourn')}</th><th>${t('h_rd')}</th><th>${t('h_surf')}</th><th>${t('h_winner')}</th><th>${t('h_score')}</th></tr>` +
    list.slice(0, 12).map(m => { const w = winnerIdx(m);
      return `<tr><td>${monthYear(m[0])}</td><td>${tf(m[1])}</td><td>${t('round', m[2])}</td><td><a class="ql" href="#surface/${SURF_KEY[m[3]] || 'hard'}">${t(SURF_KEY[m[3]] || 'hard')}</a></td>
      <td class="${w === a ? 'wa' : ''}">${ln(R[w].name)}</td><td>${m[5]}</td></tr>`; }).join('') + '</table>' +
    (list.length > 12 ? `<div class="meta" style="margin-top:4px">${t('more', list.length - 12)}</div>` : '');
  $('#ch').innerHTML = h;
}

function renderMethod() {
  document.querySelectorAll('[data-mlang]').forEach(b => b.style.display = b.dataset.mlang === L ? '' : 'none');
  // wta.html : encadré WTA en tête de la Méthodologie (le détail qui suit porte sur le circuit masculin)
  let wn = document.getElementById('m-wta');
  if (CIRCUIT === 'wta') {
    if (!wn) { wn = document.createElement('div'); wn.id = 'm-wta'; wn.className = 'wnote'; $('#p-method').prepend(wn); }
    wn.innerHTML = L === 'fr'    // point 16 : tout le détail ci-dessous est désormais avec les chiffres WTA
      ? `<b>Circuit WTA.</b> Cette page détaille la méthode avec les chiffres de la WTA. Même modèle que pour l'ATP, vérifié sur les seules données WTA.`
      : `<b>WTA tour.</b> This page explains the method with the WTA's own figures. Same model as for the ATP, checked on WTA data only.`;
  } 
  const blk = document.querySelector(`[data-mlang="${L}"]`);
  // courbe : écart de note -> chance de gagner
  const W = 620, H = 230, x0 = 50, y0 = 195, xs = (W - x0 - 20) / 30, ys = (y0 - 15) / 50;
  const p = g => 100 / (1 + Math.pow(10, -g * 15 * PS * UE / 400));
  let sv = '';
  for (let v = 50; v <= 100; v += 10) sv += `<line x1="${x0}" x2="${W - 20}" y1="${y0 - (v - 50) * ys}" y2="${y0 - (v - 50) * ys}" stroke="#eee"/><text x="${x0 - 6}" y="${y0 - (v - 50) * ys + 4}" font-size="11" text-anchor="end" fill="#888">${v}${L === 'fr' ? ' %' : '%'}</text>`;
  for (let g = 0; g <= 30; g += 5) sv += `<text x="${x0 + g * xs}" y="${y0 + 16}" font-size="11" text-anchor="middle" fill="#888">${g}</text>`;
  sv += `<text x="${(x0 + W - 20) / 2}" y="${H - 2}" font-size="11" text-anchor="middle" fill="#555">${L === 'fr' ? "Écart de Seeded Rating (points)" : 'Seeded Rating gap (points)'}</text>`;
  let pts = []; for (let g = 0; g <= 30; g += .5) pts.push(`${x0 + g * xs},${y0 - (p(g) - 50) * ys}`);
  sv += `<polyline fill="none" stroke="#1d3557" stroke-width="2.5" points="${pts.join(' ')}"/>`;
  [10, 20].forEach(g => { const X = x0 + g * xs, Y = y0 - (p(g) - 50) * ys;
    sv += `<line x1="${X}" x2="${X}" y1="${y0}" y2="${Y}" stroke="#9fd36b" stroke-dasharray="4 3"/><circle cx="${X}" cy="${Y}" r="4" fill="#1d3557"/>
    <text x="${X + 6}" y="${Y + 16}" font-size="12" font-weight="bold" fill="#1d3557">${g} pts → ${pct(p(g), 0)}</text>`; });
  blk.querySelector('.curve').innerHTML = sv;
  const lab = {'moins de 5 %': '< 5', '5-15 %': '5–15', '15-30 %': '15–30', '30-50 %': '30–50', '50 % et +': '50+'};
  blk.querySelector('.calib-tbl').innerHTML = `<tr><th>${t('h_said')}</th><th>${t('h_exp')}</th><th>${t('h_act')}</th></tr>` +
    D.calib.map(r => `<tr><td>${lab[r.tranche] === '50+' ? (L === 'fr' ? '50 % et +' : '50%+') : (lab[r.tranche] || r.tranche) + (L === 'fr' ? ' %' : '%')}</td><td class="n">${fmt(r.titres_attendus)}</td><td class="n b">${r.titres_reels}</td></tr>`).join('');
  // ---- bilan maison contre les bookmakers (21b)
  const O = D.odds_record || {n: 0}, dd = iso => iso ? new Date(iso).toLocaleDateString(L === 'fr' ? 'fr-FR' : 'en-GB', {day: 'numeric', month: 'long', year: 'numeric'}) : '';
  $('#orec-h').textContent = t('orec_h', dd(O.since));
  if (!O.n) { $('#orec').innerHTML = `<p class="meta" style="margin:0">${t('orec_none', O.pending || 0)}</p>`; return; }
  const ll = v => v == null ? '–' : (L === 'fr' ? v.toFixed(4).replace('.', ',') : v.toFixed(4));
  let h = (O.n < 100 ? `<div class="note" style="margin-top:0">${t('orec_small', O.n)}</div>` : '') +
    `<table style="max-width:520px"><tr><th></th><th>Seeded</th><th>${t('h_book')}</th></tr>
     <tr><td>${t('orec_fav')}</td><td class="n b">${pct(100 * O.acc_s, 1)}</td><td class="n">${pct(100 * O.acc_m, 1)}</td></tr>
     <tr><td>${t('orec_ll')}</td><td class="n b">${ll(O.ll_s)}</td><td class="n">${ll(O.ll_m)}</td></tr></table>
     <p style="margin:8px 0">${t('orec_dis', O.n_dis, O.dis_s)}</p><h4 style="margin:10px 0 4px">${t('orec_last')}</h4>
     <table><tr><th>${t('h_date')}</th><th>${t('h_tourn')}</th><th>${t('h_match')}</th><th>Seeded</th><th>${t('h_book')}</th><th>${t('h_winner2')}</th><th>${t('h_closer')}</th></tr>` +
    O.recent.map(r => { const wa = r.w === 'a', es = Math.abs((wa ? 1 : 0) - r.ps), em = Math.abs((wa ? 1 : 0) - r.pm);
      return `<tr><td>${new Date(r.time).toLocaleDateString(L === 'fr' ? 'fr-FR' : 'en-GB', {day: 'numeric', month: 'short'})}</td><td>${oTour(r.t)}</td>
        <td>${oName(r.ai, r.a)} – ${oName(r.bi, r.b)}</td><td class="n">${pct(100 * r.ps, 0)}</td><td class="n">${pct(100 * r.pm, 0)}</td>
        <td><b>${wa ? oName(r.ai, r.a) : oName(r.bi, r.b)}</b></td><td>${Math.abs(es - em) < 0.005 ? '=' : es < em ? '<b class="up">Seeded</b>' : t('h_book')}</td></tr>`; }).join('') + '</table>';
  $('#orec').innerHTML = h + `<div class="meta" style="margin-top:6px">${t('orec_note')}<br>${t('odds_resp')}</div>`;
}

function renderRecord() {
  const fav = s => s.replace(/(.*) \(([\d.]+) %\)/, (m, n, v) => `${n} (${pct(parseFloat(v))})`);
  $('#bilan').innerHTML = `<tr><th>${t('h_tourn')}</th><th>${t('h_champ')}</th><th>${t('h_odds')}</th><th>${t('h_ourrk')}</th><th>${t('h_fav')}</th></tr>` +
    D.bilan.map(r => { const [tn, yr] = [r.Tournoi.replace(/ \d{4}$/, ''), r.Tournoi.slice(-4)];
      return `<tr><td>${tf(tn)} ${yr}</td><td><b>${r.Vainqueur}</b></td><td class="n">${pct(parseFloat(r['Proba du vainqueur']))}</td>
      <td>${r['Rang chez Seeded'].replace('favori n°', L === 'fr' ? 'n°' : '#')}</td><td>${fav(r['Favori n°1 de Seeded'])}</td></tr>`; }).join('');
  const lab = {'moins de 5 %': '< 5', '5-15 %': '5–15', '15-30 %': '15–30', '30-50 %': '30–50', '50 % et +': '50+'};
  $('#calib').innerHTML = `<tr><th>${t('h_said')}</th><th>${t('h_exp')}</th><th>${t('h_act')}</th></tr>` +
    D.calib.map(r => `<tr><td>${lab[r.tranche] === '50+' ? (L === 'fr' ? '50 % et +' : '50%+') : (lab[r.tranche] || r.tranche) + (L === 'fr' ? ' %' : '%')}</td><td class="n">${fmt(r.titres_attendus)}</td><td class="n b">${r.titres_reels}</td></tr>`).join('');
  // ---- bilan maison contre les bookmakers (21b)
  const O = D.odds_record || {n: 0}, dd = iso => iso ? new Date(iso).toLocaleDateString(L === 'fr' ? 'fr-FR' : 'en-GB', {day: 'numeric', month: 'long', year: 'numeric'}) : '';
  $('#orec-h').textContent = t('orec_h', dd(O.since));
  if (!O.n) { $('#orec').innerHTML = `<p class="meta" style="margin:0">${t('orec_none', O.pending || 0)}</p>`; return; }
  const ll = v => v == null ? '–' : (L === 'fr' ? v.toFixed(4).replace('.', ',') : v.toFixed(4));
  let h = (O.n < 100 ? `<div class="note" style="margin-top:0">${t('orec_small', O.n)}</div>` : '') +
    `<table style="max-width:520px"><tr><th></th><th>Seeded</th><th>${t('h_book')}</th></tr>
     <tr><td>${t('orec_fav')}</td><td class="n b">${pct(100 * O.acc_s, 1)}</td><td class="n">${pct(100 * O.acc_m, 1)}</td></tr>
     <tr><td>${t('orec_ll')}</td><td class="n b">${ll(O.ll_s)}</td><td class="n">${ll(O.ll_m)}</td></tr></table>
     <p style="margin:8px 0">${t('orec_dis', O.n_dis, O.dis_s)}</p><h4 style="margin:10px 0 4px">${t('orec_last')}</h4>
     <table><tr><th>${t('h_date')}</th><th>${t('h_tourn')}</th><th>${t('h_match')}</th><th>Seeded</th><th>${t('h_book')}</th><th>${t('h_winner2')}</th><th>${t('h_closer')}</th></tr>` +
    O.recent.map(r => { const wa = r.w === 'a', es = Math.abs((wa ? 1 : 0) - r.ps), em = Math.abs((wa ? 1 : 0) - r.pm);
      return `<tr><td>${new Date(r.time).toLocaleDateString(L === 'fr' ? 'fr-FR' : 'en-GB', {day: 'numeric', month: 'short'})}</td><td>${oTour(r.t)}</td>
        <td>${oName(r.ai, r.a)} – ${oName(r.bi, r.b)}</td><td class="n">${pct(100 * r.ps, 0)}</td><td class="n">${pct(100 * r.pm, 0)}</td>
        <td><b>${wa ? oName(r.ai, r.a) : oName(r.bi, r.b)}</b></td><td>${Math.abs(es - em) < 0.005 ? '=' : es < em ? '<b class="up">Seeded</b>' : t('h_book')}</td></tr>`; }).join('') + '</table>';
  $('#orec').innerHTML = h + `<div class="meta" style="margin-top:6px">${t('orec_note')}<br>${t('odds_resp')}</div>`;
}

let TOUR = null;
// ---- point 17 : tableaux disponibles automatiquement (relevés chaque nuit chez Matchstat, chances recalculées à chaque mise à jour)
const DRAWS = D.draws || [], DCACHE = {};
let DSL = null;                                              // tableau affiché (null = démo, quand aucun tableau n'est sorti)
const dState = x => x.final ? 'done' : x.n_played ? 'live' : 'next';
const dName = x => { const n = x.cat === 'C' && (String(x.name).match(/ (\d+) Challenger/) || [])[1];      // « Hersonissos 5 » : le numéro distingue deux semaines de suite
  return flagH(x.iso) + esc(t('tour', x.city).replace(/ De /g, ' de ')) + (n ? ' ' + n : '') + (x.cat === 'C' ? ' Challenger' : '') + ' ' + x.start.slice(0, 4); };
const dCat = c => `<span class="ct ${({'500': 'c5', '250': 'c2'})[c] || c}">${t('cat', c)}</span>`;
const dDef = () => (DRAWS.find(x => !x.final) || DRAWS[0] || {}).slug || null;
const dNorm = s => slug(String(s || '')).replace(/-(challenger|open)$/, '');
function dFind(e) {                                          // tableau d'un tournoi du Calendrier : même semaine, même ville
  return DRAWS.find(x => (x.cat === 'C') === (e.cat === 'C') && Math.abs(new Date(x.start) - new Date(e.d)) <= 3 * 864e5 &&
    (dNorm(x.city) === dNorm(e.name) || dNorm(e.name).includes(dNorm(x.city)) || dNorm(x.city).includes(dNorm(e.name))));
}
const dLive = n => { const x = DRAWS.find(y => !y.final && (dNorm(y.city) === dNorm(n) || dNorm(n).includes(dNorm(y.city))));   // bandeau « En cours »
  return x ? `<a class="ql" href="#tournament/${x.slug}">${tf(n, n)}</a>` : tf(n, n); };
const dLink = e => { const x = !e.team && dFind(e); return x ? `<a class="dlk" href="#tournament/${x.slug}">${t('cal_draw')}</a>` : ''; };
function drawData(sl) {
  if (D.drawd && D.drawd[sl]) return Promise.resolve(D.drawd[sl]);
  if (!DCACHE[sl]) DCACHE[sl] = fetch(`data/draws/${sl}.json` + VQ).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); });
  return DCACHE[sl];
}
function dSub(x) {
  const st = dState(x), fav = x.fav ? t('dr_fav', esc(x.fav[0]), pct(x.fav[2], 0)) : '';
  const pk = x.pick ? `<span class="dpk">⭐ ${t('dr_pick', esc(x.pick[0]))}${x.pick[4] && !(x.champ && x.champ[0] === x.pick[0]) ? ` <span class="meta" style="margin:0">(${t('pick_outs_' + x.pick[4])})</span>` : st === 'done' && x.champ ? (x.champ[0] === x.pick[0] ? ' <span class="okm">✓</span>' : ' <span class="kom">✗</span>') : x.pick_ko ? ' <span class="kom">✗</span>' : ''}</span>` : '';
  // 3/12 (Cyrus) : sur la carte, seulement « Notre favori », figé ; pas de « en tête » qui changerait après chaque match
  // (les chances de titre qui évoluent restent dans le tableau en dessous)
  if (st === 'done') return pk + (x.champ ? t('dr_champ', esc(x.champ[0])) : '');
  if (st === 'next') return (pk || `<span class="dpk">⭐ ${t('dr_pick_wait')}</span>`) + (x.start > today ? t('dr_start', dfmt(x.start)) : '');
  return pk || fav;
}
function dPickBar(x) {                    // bandeau « Notre favori » au-dessus du tableau (figé)
  if (x && !x.pick && dState(x) === 'next') return `<div class="dpkb">⭐ ${t('dr_pick_wait_l')}</div>`;      // 8/12 : désigné quand le tableau est complet
  if (!x || !x.pick) return '';
  const p = x.pick, i = BYNAME[p[0]];
  return `<div class="dpkb">⭐ <b>${t('dr_pick', '')}</b>${i != null ? plink(i) : flagH(p[1]) + esc(p[0])}` +
    `${p[4] && !(x.champ && x.champ[0] === p[0]) ? ` <span class="meta" style="margin:0">(${t('pick_out_' + p[4])})</span>` : x.champ ? (x.champ[0] === p[0] ? ' <span class="okm">✓</span>' : ' <span class="kom">✗</span>') : x.pick_ko ? ' <span class="kom">✗</span>' : ''}` +
    `<span class="meta" style="margin:0 0 0 6px">${t(p[3] ? 'dr_pick_pre' : 'dr_pick_late', dfmt(p[2].slice(0, 10)))}</span></div>`;
}
// 18/12 (point 12, maquette) : les tournois en pastilles sur une ligne (drapeau + nom court) ; « Terminés » replié ;
// catégorie, surface et « Notre favori » seulement dans l'encadré gris du tournoi choisi
const dShort = x => { const n = x.cat === 'C' && (String(x.name).match(/ (\d+) Challenger/) || [])[1];
  return flagH(x.iso) + esc(t('tour', x.city).replace(/ De /g, ' de ')) + (n ? ' ' + n : ''); };
function renderDrawSel() {
  const el = $('#dsel'); if (!el) return;
  if (!DRAWS.length) { el.innerHTML = `<div class="wnote" style="max-width:none">${t('dr_demo')}</div>`; return; }
  const G = {live: [], next: [], done: []}; DRAWS.forEach(x => G[dState(x)].push(x));
  // 18/12 (Cyrus) : plus de « Terminés » dans la ligne : un seul lien « Tournois passés → » (page #past) ;
  // un tournoi terminé ouvert depuis cette page apparaît seul, sélectionné, sous « Terminé »
  G.done = G.done.filter(x => x.slug === DSL);
  const chip = x => `<a class="dp ${dState(x)}${x.slug === DSL ? ' on' : ''}" href="#tournament/${x.slug}">${dShort(x)}</a>`;
  const grp = k => G[k].length ? `<span class="dpk-l">${t('dr_' + k)}</span>` + G[k].map(chip).join('') : '';
  el.innerHTML = `<div class="dpr">${grp('live')}${grp('next')}${grp('done')}<a class="dpf" href="#past">${t('ps_link')}</a></div>`;
  const on = el.querySelector('.dp.on'); if (on) on.scrollIntoView({block: 'nearest', inline: 'nearest'});
}
// ---- 18/12 (point 12b, demande de Cyrus) : page « Tournois passés » (#past) : filtres saison / catégorie / surface / recherche,
// liste groupée par semaine, du plus récent au plus ancien ; clic = tableau Seeded (si encore là) sinon tableau complet (#draw/<id>)
let PSY = null, PSC = 'all', PSS = 'all', PSQ = '', PSN = 30;
const PSD = {};
function psData(y) {
  if (D.pdi && D.pdi[y]) return Promise.resolve(D.pdi[y]);
  if (!PSD[y]) PSD[y] = fetch(`data/${CIRCUIT === 'wta' ? 'pdw' : 'pd'}/idx-${y}.json` + VQ).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); });
  return PSD[y];
}
// 27/12 : un tournoi qui commence le dimanche compte dans la semaine du lendemain
const psMon = d => { const x = new Date(d + 'T12:00:00'); x.setDate(x.getDate() + (x.getDay() === 0 ? 1 : 1 - x.getDay())); return x.toLocaleDateString('sv-SE'); };
const psSf = s => { s = String(s || '').toLowerCase(); return /clay/.test(s) ? 'CL' : /grass/.test(s) ? 'G' : /indoor|carpet/.test(s) ? 'IH' : /hard/.test(s) ? 'H' : ''; };
const psCat = lv => ({G: 'G', M: 'M', c5: '500', c2: '250', C: 'C'})[PCLS[lv]] || 'x';
const psSame = (a, b) => { const x = dNorm(a), y = dNorm(b); return !!x && !!y && (x === y || x.includes(y) || y.includes(x)); };
function psFav(r) {                                          // « Notre favori » (fichier public des favoris du Calendrier)
  return ((D.archive && D.archive.cal_favs) || []).find(f => Math.abs(new Date(f.d) - new Date(r.d)) <= 3 * 864e5 && psSame(f.name, r.n)) || null; }
function psFavH(f, r) {
  if (!f || !f.fav) return '';
  // 21/12 : vainqueur absent du journal des matchs (finale non relevée) → celui de l'historique du tournoi (r.ch)
  const win = f.win || (r && r.ch && r.ch[0]) || null;
  const res = f.fav_out && win !== f.fav ? ` <span class="meta" style="margin:0">(${t('pick_outs_' + f.fav_out)})</span>`
    : win ? (win === f.fav ? ' <span class="okm">✓</span>' : ' <span class="kom">✗</span>') : f.fav_ko ? ' <span class="kom">✗</span>' : '';
  return (f.fav_i != null ? plink(f.fav_i, f.fav) : esc(f.fav)) + res; }
const psWho = p => p ? (p[2] != null && R[p[2]] ? plink(p[2], p[0]) : flagH(p[1]) + esc(p[0])) : '–';
function psRows(list) {                                      // index de la saison + tournois Seeded terminés pas encore dans l'historique
  const rows = list.map(a => ({id: a[0], n: a[1], lv: a[2], iso: a[3], d: a[4], s: a[5], size: a[6], ch: a[7], ru: a[8], sc: a[9]}));
  rows.forEach(r => { const x = DRAWS.find(x => dState(x) === 'done' && (x.cat === 'C') === (r.lv === 'C') && Math.abs(new Date(x.start) - new Date(r.d)) <= 3 * 864e5 && psSame(x.city, r.n)); if (x) r.slug = x.slug; });
  DRAWS.filter(x => dState(x) === 'done' && x.start.slice(0, 4) === PSY && !rows.some(r => r.slug === x.slug)).forEach(x =>
    rows.push({id: null, slug: x.slug, n: x.city, num: (String(x.name).match(/ (\d+) Challenger/) || [])[1], lv: x.cat, iso: x.iso, d: x.start, s: x.surface, size: x.size,
      ch: x.champ ? [x.champ[0], x.champ[1], BYNAME[x.champ[0]]] : null, ru: null, sc: '', fresh: true}));
  return rows.sort((a, b) => b.d.localeCompare(a.d) || a.n.localeCompare(b.n));
}
function renderPast() {
  const el = $('#past-app'); if (!el) return;
  const Ys = D.pdy && D.pdy.length ? D.pdy : [String(new Date().getFullYear())];
  if (PSY == null || !Ys.includes(PSY)) PSY = Ys[0];
  const chips = (k, cur, o) => o.map(([v, lb]) => `<button class="dp${v === cur ? ' on' : ''}" data-ps${k}="${v}">${lb}</button>`).join('');
  el.innerHTML = `<div class="ps-f"><select id="ps-y">${Ys.map(y => `<option${y === PSY ? ' selected' : ''}>${y}</option>`).join('')}</select>` +
    `<input id="ps-q" type="search" placeholder="${t('ps_q')}" value="${esc(PSQ)}"></div>` +
    `<div class="dpr">${chips('c', PSC, [['all', t('ps_all')], ['G', t('pcat', 'G', '', 2)], ['M', CIRC === 'WTA' ? 'WTA 1000' : 'Masters 1000'], ['500', CIRC + ' 500'], ['250', CIRC + ' 250'], ['C', t('pcat', 'C', '', 0)]])}</div>` +
    `<div class="dpr">${chips('s', PSS, [['all', t('ps_alls')], ['H', t('surf2', 'H')], ['CL', t('surf2', 'CL')], ['G', t('surf2', 'G')]])}</div>` +
    `<div id="ps-list"><div class="meta" style="padding:14px 0">${t('ps_load')}</div></div>`;
  $('#ps-y').onchange = e => { PSY = e.target.value; PSN = 30; renderPast(); };
  $('#ps-q').oninput = e => { PSQ = e.target.value; PSN = 30; psList(); };
  el.querySelectorAll('[data-psc]').forEach(b => b.onclick = () => { PSC = b.dataset.psc; PSN = 30; renderPast(); });
  el.querySelectorAll('[data-pss]').forEach(b => b.onclick = () => { PSS = b.dataset.pss; PSN = 30; renderPast(); });
  psList();
}
function psList() {
  const want = PSY;
  psData(want).then(list => {
    if (PSY !== want || !$('#ps-list')) return;
    const q = dNorm(PSQ);
    const rows = psRows(list).filter(r => (PSC === 'all' || psCat(r.lv) === PSC) && (PSS === 'all' || psSf(r.s) === PSS || (PSS === 'H' && psSf(r.s) === 'IH')) &&
      (!q || [t('tour', r.n), r.n, r.ch && r.ch[0], r.ru && r.ru[0]].some(x => x && dNorm(x).includes(q))));
    if (!rows.length) { $('#ps-list').innerHTML = `<div class="meta" style="padding:14px 0">${t('ps_none')}</div>`; return; }
    const show = rows.slice(0, PSN), W = {};
    show.forEach(r => (W[psMon(r.d)] = W[psMon(r.d)] || []).push(r));
    const anyFav = show.some(r => psFav(r));
    const head = `<thead><tr><th>${t('h_tourn')}</th><th>${t('h_surf2')}</th><th>${t('ps_win')}</th><th>${t('ps_run')}</th><th>${t('ps_fin')}</th>${anyFav ? `<th>${t('ps_fav')}</th>` : ''}</tr></thead>`;
    const row = r => { const f = anyFav ? psFav(r) : null, sf = psSf(r.s), href = r.slug ? `#tournament/${r.slug}` : `#draw/${encodeURIComponent(r.id)}`;
      const nm = t('tour', r.n).replace(/ De /g, ' de ') + (r.num ? ' ' + r.num : '');
      return `<tr><td class="ps-nm"><a href="${href}">${flagH(r.iso || tIso(r.n))}${esc(nm)}</a><span class="ct ${PCLS[r.lv] || ''}">${catLbl(r.lv, r.n, 0)}</span>${r.fresh ? `<span class="ps-new">${t('ps_new')}</span>` : ''}</td>` +
        `<td>${sf ? sfChip(sf) : ''}</td><td data-k="${t('ps_win')}"><b>${psWho(r.ch)}</b></td><td data-k="${t('ps_run')}">${psWho(r.ru)}</td>` +
        `<td data-k="${t('ps_fin')}" class="ps-sc">${r.sc ? esc(L === 'fr' ? scT(r.sc) : r.sc) : '–'}</td>${anyFav ? `<td class="ps-fv" data-k="${t('ps_fav')}">${psFavH(f, r) || '–'}</td>` : ''}</tr>`; };
    const dl = d => new Date(d + 'T12:00:00').toLocaleDateString(L === 'fr' ? 'fr-FR' : 'en-GB', {day: 'numeric', month: 'short'});
    $('#ps-list').innerHTML = `<div class="meta" style="margin:6px 0 0">${t('ps_n', rows.length)}</div>` +
      Object.keys(W).map(w => `<div class="ps-wk">${t('ps_week', dl(w), W[w].length)}</div><table class="ps-t">${head}<tbody>${W[w].map(row).join('')}</tbody></table>`).join('') +
      (anyFav ? `<div class="meta" style="margin:8px 0 0">${t('ps_fav_note')}</div>` : '') +
      (rows.length > PSN ? `<button class="btn" id="ps-more" style="margin-top:8px">${t('ps_more', Math.min(30, rows.length - PSN))}</button>` : '');
    if (rows.length > PSN) $('#ps-more').onclick = () => { PSN += 30; psList(); };
  }).catch(() => { if (PSY === want && $('#ps-list')) $('#ps-list').innerHTML = `<div class="meta" style="padding:14px 0">${t('ps_err')}</div>`; });
}
// 8/12 (page Tableaux plus claire) : l'en-tête du tournoi devient un encadré gris (nom, catégorie, surface, avancement,
// mise à jour, Notre favori) affiché par le composant (window.SEEDED_HEAD) ; drapeau pour chaque joueur (window.SEEDED_FLAG)
window.SEEDED_FLAG = flagH;
function dAgo(iso) {
  const h = (Date.now() - Date.parse(iso + (iso.length <= 16 ? ':00Z' : ''))) / 36e5;
  return h < 1 ? t('dr_now') : h < 24 ? t('dr_ago', Math.round(h)) : t('dr_on', dfmt(iso.slice(0, 10)));
}
function dHead(x, st) {
  const pk = dPickBar(x).replace(/^<div class="dpkb">/, '').replace(/<\/div>$/, '');
  return `<div class="box"><h2>${dName(x)}</h2><div class="boxin">` +
    `<div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin-bottom:${pk ? 6 : 0}px">${catChip(x.cat)} ${sfChip(SFCODE[String(x.surface).toLowerCase()] || 'H')} ` +
    `<span class="meta" style="margin:0">${t('dr_size', x.size)} · ${st} · ${dAgo(x.updated)}</span></div>${pk ? `<div>${pk}</div>` : ''}</div></div>`;
}
function showDraw(sl) {
  DSL = sl && DRAWS.some(x => x.slug === sl) ? sl : null; renderDrawSel();
  $('#dpk').innerHTML = '';
  const xd = DSL ? DRAWS.find(x => x.slug === DSL) : null;
  window.SEEDED_HEAD = xd ? (d, st) => dHead(xd, st) : null;
  if (!DSL) { TOUR = SeededTournament($('#tour-app'), DT, L); return; }
  const want = DSL; TOUR = null;
  $('#tour-app').innerHTML = `<div class="meta" style="padding:20px 10px">${t('dr_load')}</div>`;
  drawData(want).then(d => { if (DSL === want) TOUR = SeededTournament($('#tour-app'), d, L); })
    .catch(() => { if (DSL === want) $('#tour-app').innerHTML = `<div class="meta" style="padding:20px 10px">${t('dr_err')}</div>`; });
}
// ---- matchs à venir (point 9) : page « Matchs » + encadré de l'accueil (seulement NOTRE pourcentage, choix de Cyrus)
const UP = (D.upc && D.upc.items) || [];
let UMF = 'all', UMD = null;
const PAST = (D.past && D.past.items) || [];   // point 14 : matchs passés
const umDraw = m => m.s ? DRAWS.find(x => x.slug === m.s) : null;
// 21/12 (Cyrus : finale de Guanzate jouée la veille, encore « à jouer ») : quand le tournoi est censé être fini
// (Challenger : 6 jours après le début ; Grand Chelem : 14 ; Masters à 96 places et plus : 12 ; autres : 7) et que
// Matchstat n'a pas encore envoyé le résultat, le match n'est plus « à jouer » mais « résultat en attente ».
const umLate = m => { const x = umDraw(m); if (!x || !x.start) return false;
  const n = x.cat === 'C' ? 6 : x.cat === 'G' ? 14 : x.cat === 'M' && x.size >= 96 ? 12 : 7;
  return new Date(Date.parse(x.start + 'T12:00') + n * 864e5).toISOString().slice(0, 10) < new Date().toLocaleDateString('sv-SE'); };
const umName = sd => sd[5] != null ? plink(sd[5]) : flagH(sd[1]) + (/^Qualifier \d+$/.test(sd[0]) ? `<i>${t('um_q')}</i>` : esc(sd[0]));
const umTag = sd => sd[2] ? ` <span class="st-sd">[${sd[2]}]</span>` : sd[3] ? ` <span class="st-sd">(${esc(sd[3])})</span>` : '';
const umWhen = m => m.time ? oWhen(m.time) : t('um_tbd');
function umRow(m) {
  const fa = m.p >= .5, cmp = m.a[5] != null && m.b[5] != null;
  const nm = (sd, f) => `<span class="um-nm${f ? ' fav' : ''}">${umName(sd)}${umTag(sd)}</span>`;
  const x = [m.time ? oWhen(m.time) : '', m.pm != null ? t('um_mkt', pct(100 * m.pm, 0) + ' – ' + pct(100 * (1 - m.pm), 0)) : '',
    cmp ? `<a href="#predictor" data-um="${UP.indexOf(m)}">${t('um_full')}</a>` : '', m.time ? `<a href="#contest">${t('um_pick')}</a>` : ''].filter(Boolean).join(' · ');
  return `<div class="um"><span class="um-rd">${m.rd ? t('round', m.rd) : ''}</span>${nm(m.a, fa)}<span class="um-pa${fa ? ' fav' : ''}">${pct(100 * m.p, 0)}</span>` +
    `<span class="um-b">${favBar(m.p)}</span><span class="um-pb${fa ? '' : ' fav'}">${pct(100 * (1 - m.p), 0)}</span>${nm(m.b, !fa).replace('um-nm', 'um-nm um-nb')}` +
    (x ? `<span class="um-x">${x}</span>` : '') + '</div>';
}
// point 14 : jours disponibles (les 7 plus récents qui ont des matchs terminés) et libellé d'un jour
const umDays = () => [...new Set(PAST.map(m => m.d))].sort();          // du plus ancien au plus récent
const umDayLbl = d => { const td = new Date(), iso = x => x.toLocaleDateString('sv-SE');
  const y1 = new Date(td - 864e5), y2 = new Date(td - 2 * 864e5);
  return d === iso(td) ? t('um_today') : d === iso(y1) ? t('um_yday') : d === iso(y2) ? t('um_yday2')
    : new Date(d + 'T12:00:00').toLocaleDateString(L === 'fr' ? 'fr-FR' : 'en-GB', {weekday: 'short', day: 'numeric', month: 'short'}); };
const UMI = {ok: '<svg viewBox="0 0 16 16" width="12" height="12"><path d="M3 8.5l3.2 3L13 4.5" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  ko: '<svg viewBox="0 0 16 16" width="12" height="12"><path d="M4 4l8 8M12 4l-8 8" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round"/></svg>',
  na: '<svg viewBox="0 0 16 16" width="12" height="12"><path d="M4 8h8" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round"/></svg>'};
const umIc = c => `<i class="um-r ${c}">${UMI[c]}</i>`;
const umPName = sd => BYNAME[sd[0]] != null ? nlink(sd[0]) : flagH(sd[1]) + esc(sd[0]);
function umRowPast(m) {
  const fa = m.p >= .5, fav = fa ? 'a' : 'b', ok = m.w === fav, cls = m.ret ? 'na' : ok ? 'ok' : 'ko';
  const nm = (k) => `<span class="um-nm${m.w === k ? ' win' : ''}${k === 'b' ? ' um-nb' : ''}">${umPName(m[k])}</span>`;
  const win = m[m.w][0];
  return `<div class="um um-past${m.ret ? ' ret' : ''}"><span class="um-rd">${umIc(cls)}${t('round', m.rd)}</span>${nm('a')}` +
    `<span class="um-pa${fa ? ' fav' : ''}">${pct(100 * m.p, 0)}</span><span class="um-b">${favBar(m.p)}</span><span class="um-pb${fa ? '' : ' fav'}">${pct(100 * (1 - m.p), 0)}</span>${nm('b')}` +
    `<span class="um-x">${t('um_won', esc(win))}${m.sc ? ' · ' + esc(L === 'fr' ? scT(m.sc) : m.sc) : ''}</span></div>`;
}
// 9/12 (Cyrus) : « Aujourd'hui » et « À venir » faisaient deux pages pour le même jour → une seule page par jour ;
// aujourd'hui = matchs à jouer + matchs terminés, avec des onglets Tout / Terminés / À jouer ; les jours d'avant = résultats.
let UMT = 'all';
const umToday = () => new Date().toLocaleDateString('sv-SE');
const umCATO = {G: 0, F: 1, M: 2, '500': 3, '250': 4, C: 6}, umRO = ['F', 'SF', 'QF', 'R16', 'R32', 'R64', 'R128'];
const umSec = (txt, sub) => `<div class="um-sec">${txt}${sub ? ` <span>${sub}</span>` : ''}</div>`;
function umUpHtml(L_) {                                       // matchs à jouer, groupés par tournoi
  if (!L_.length) return `<p>${t('um_none')}</p>`;
  const groups = {};
  L_.forEach(m => { const k = m.s || ('o:' + (m.t || '')); (groups[k] = groups[k] || []).push(m); });
  const keys = Object.keys(groups).sort((a, b) => { const A = umDraw(groups[a][0]), B = umDraw(groups[b][0]);
    return ((A ? umCATO[A.cat] ?? 5 : 5) - (B ? umCATO[B.cat] ?? 5 : 5)) || ((A && A.city || a) < (B && B.city || b) ? -1 : 1); });
  return keys.map(k => { const g = groups[k], x = umDraw(g[0]);
    const head = x ? `<b>${dName(x)}</b> ${dCat(x.cat)} <span class="um-gm">${t(x.surface.toLowerCase()) || x.surface} · ${t('um_n', g.length)}</span><a class="um-gl" href="#tournament/${x.slug}">${t('um_draw')}</a>` : `<b>${oTour(g[0].t)}</b>`;
    return `<div class="um-box"><div class="um-g">${head}</div>${g.map(umRow).join('')}</div>`; }).join('');
}
function umPastHtml(L_, day) {                                // matchs terminés d'un jour, avec ✓ / ✗ et le bilan
  const demo = D.past && D.past.demo ? `<div class="wnote" style="max-width:900px"><b>APERÇU UNIQUEMENT</b> — ${L === 'fr' ? 'exemple fabriqué avec le tableau de l\'Open d\'Australie 2026 (dates inventées) ; jamais affiché sur le vrai site.' : 'example built from the 2026 Australian Open draw (made-up dates); never shown on the real site.'}</div>` : '';
  if (!L_.length) return demo + `<p>${t('um_pnone')}</p>`;
  const cnt = L_.filter(m => !m.ret), ok = cnt.filter(m => m.w === (m.p >= .5 ? 'a' : 'b')).length, groups = {};
  L_.forEach(m => (groups[m.x.slug] = groups[m.x.slug] || []).push(m));
  const keys = Object.keys(groups).sort((a, b) => ((umCATO[groups[a][0].x.cat] ?? 5) - (umCATO[groups[b][0].x.cat] ?? 5)) || (groups[a][0].x.city < groups[b][0].x.city ? -1 : 1));
  return demo + `<div class="um-sum">${t('um_sum', umDayLbl(day), ok, cnt.length, L_.length - cnt.length)}</div>` + keys.map(k => {
    const g = groups[k].sort((a, b) => umRO.indexOf(a.rd) - umRO.indexOf(b.rd)), x = g[0].x, live = DRAWS.some(y => y.slug === x.slug);
    const head = `<b>${dName(x)}</b> ${dCat(x.cat)} <span class="um-gm">${t((x.surface || '').toLowerCase()) || x.surface || ''} · ${t('um_n', g.length)}</span>` + (live ? `<a class="um-gl" href="#tournament/${x.slug}">${t('um_draw')}</a>` : '');
    return `<div class="um-box"><div class="um-g">${head}</div>${g.map(umRowPast).join('')}</div>`; }).join('');
}
function renderMatches() {
  const TD = umToday(), days = [...new Set(PAST.map(m => m.d).concat(UP.length ? [TD] : []))].filter(d => d <= TD).sort();
  if (UMD === null || !days.includes(UMD)) UMD = days.includes(TD) ? TD : days[days.length - 1] || TD;
  const i = days.indexOf(UMD), prv = days[i - 1], nxt = days[i + 1];
  const full = d => new Date(d + 'T12:00:00').toLocaleDateString(L === 'fr' ? 'fr-FR' : 'en-GB', {weekday: 'long', day: 'numeric', month: 'long'});
  const rel = umDayLbl(UMD), lbl = ['um_today', 'um_yday', 'um_yday2'].map(k => t(k)).includes(rel) ? `${rel}<small>${full(UMD)}</small>` : full(UMD).replace(/^./, c => c.toUpperCase());
  $('#um-d').innerHTML = days.length ? `<div class="um-nav"><button class="um-arr" ${prv ? `data-umd="${prv}" aria-label="${t('um_prev')}"` : 'disabled'}>‹</button>` +
    `<span class="um-day">${lbl}</span><button class="um-arr" ${nxt ? `data-umd="${nxt}" aria-label="${t('um_next')}"` : 'disabled'}>›</button></div>` : '';
  const since = D.past && D.past.since;
  $('#um-meta').innerHTML = PAST.length || !UP.length ? t('um_pmeta', since ? new Date(since + 'T12:00:00').toLocaleDateString(L === 'fr' ? 'fr-FR' : 'en-GB', {day: 'numeric', month: 'long'}) : '') : t('um_meta');
  const isCh = m => { const x = umDraw(m); return x ? x.cat === 'C' : false; };
  const up0 = UMD === TD ? UP.filter(m => UMF === 'all' || (UMF === 'C') === isCh(m)) : [];
  const up = up0.filter(m => !umLate(m)), late = up0.filter(umLate);
  const past = PAST.filter(m => m.d === UMD && (UMF === 'all' || (UMF === 'C') === (m.x.cat === 'C')));
  const isTd = UMD === TD && UP.length > 0;
  if (!isTd) UMT = 'all';
  const tabs = isTd ? `<div class="ct-tabs um-tabs">${[['all', t('um_t_all')], ['res', t('um_t_res', past.length)], ['up', t('um_t_up', up.length)]]
    .map(([k, n]) => `<button class="${UMT === k ? 'on' : ''}" data-umt="${k}">${n}</button>`).join('')}</div>` : '';
  $('#um-f').innerHTML = tabs + ['all', 'main', 'C'].map(k => `<button class="btn${UMF === k ? ' on' : ''}" data-umf="${k}">${t(k === 'all' ? 'um_all' : k === 'C' ? 'um_ch' : 'um_main')}</button>`).join(' ');
  $('#um-sum').innerHTML = '';
  if (!isTd) { $('#um-list').innerHTML = umPastHtml(past, UMD); return; }
  const secUp = (up.length || !late.length ? umSec(t('um_t_up', up.length), t('um_upnote')) + umUpHtml(up) : '') +
    (late.length ? umSec(t('um_late', late.length), t('um_latenote')) + umUpHtml(late) : '');
  const secRes = umSec(t('um_h_res', past.length)) + (past.length ? umPastHtml(past, UMD) : `<p>${t('um_rnone')}</p>`);
  $('#um-list').innerHTML = UMT === 'up' ? secUp : UMT === 'res' ? secRes : secUp + secRes;
}
document.addEventListener('click', ev => {
  const f = ev.target.closest('[data-umf]'); if (f) { UMF = f.dataset.umf; renderMatches(); return; }
  const ud = ev.target.closest('[data-umd]'); if (ud) { UMD = ud.dataset.umd; renderMatches(); return; }
  const ut = ev.target.closest('[data-umt]'); if (ut) { UMT = ut.dataset.umt; renderMatches(); return; }
  const a = ev.target.closest('a[data-um]'); if (!a) return;
  const m = UP[+a.dataset.um], x = umDraw(m); if (!m) return;
  $('#pa').value = m.a[5]; $('#pb').value = m.b[5];
  if (x) { const sf = x.surface.toLowerCase(); $('#ps').value = x.surface === 'Indoor' ? 'indoor' : sf === 'carpet' ? 'hard' : sf; }
  const dd = m.s && D.drawd && D.drawd[m.s]; if ($('#pbo')) $('#pbo').value = String((dd && dd.bo) || (x && x.cat === 'G' ? 5 : 3));
  renderPredictor();
});

function renderHomeDraw() {                                  // encadré de l'accueil : le tableau en cours le plus important
  const x = DRAWS.find(y => !y.final) || DRAWS[0]; if (!x) return;
  $('#ao-t').innerHTML = `${dName(x)} — ${t('ao_s_' + dState(x))}`; $('#ao-t').href = $('#ao-more').href = '#tournament/' + x.slug;
  drawData(x.slug).then(d => {
    const P = d.players, NR = Math.round(Math.log2(d.bracket.length)), lost = new Set(d.played.map(m => m[1]));
    const key = i => P[i].reach.slice().reverse(), cmp = (a, b) => { const A = key(a), B = key(b); for (let k = 0; k < A.length; k++) if (A[k] !== B[k]) return B[k] - A[k]; return 0; };
    const ids = P.map((p, i) => i), alive = ids.filter(i => !lost.has(i)), top = (x.final ? ids : alive).sort(cmp).slice(0, 5);
    $('#ao-mini').innerHTML = `<tr><th>${t('h_player')}</th><th>${t('h_qf')}</th><th>${t('h_sf')}</th><th>${t('h_f')}</th><th>${t('h_win')}</th></tr>` +
      top.map(i => `<tr><td><b>${(nl => (/class="fl/.test(nl) ? '' : flagH(P[i].iso || '')) + nl)(nlink(P[i].name))}</b></td><td class="n">${fmt(P[i].reach[NR - 3])}</td><td class="n">${fmt(P[i].reach[NR - 2])}</td><td class="n">${fmt(P[i].reach[NR - 1])}</td><td class="n b">${pct(P[i].reach[NR])}</td></tr>`).join('');
  }).catch(() => {});
}

// ---- archives publiques des prédictions (point 16)
let AF = 'all', AN = 60;
function renderArchives() {
  const A = D.archive || {tours: [], matches: [], rec: {n: 0}}, R = A.rec || {n: 0};
  const dd = iso => iso ? new Date(iso).toLocaleDateString(L === 'fr' ? 'fr-FR' : 'en-GB', {day: 'numeric', month: 'long', year: 'numeric'}) : '';
  const dshort = iso => iso ? new Date(iso).toLocaleString(L === 'fr' ? 'fr-FR' : 'en-GB', {day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit'}) : '';
  $('#arc-meta').innerHTML = t('arc_meta') + t('arc_proof', 'https://github.com/cyrusalborzi-rgb/seeded/commits/main/state');
  let h = R.n ? t('arc_rec', R.n, pct(100 * R.acc, 1), R.pending, dd(R.since)) + (R.n < 100 ? `<div class="meta">${t('arc_small')}</div>` : '')
              : `<p style="margin:0">${t('arc_rec_none', R.pending || 0, dd(R.since))}</p>`;
  if (A.demo && A.rec_demo) h += `<div class="note">${t('arc_demo', A.rec_demo.n, pct(100 * A.rec_demo.acc, 1))}</div>`;
  $('#arc-rec').innerHTML = h;
  const pn = (i, n) => i == null ? n : plink(i, n), CF = A.cal_favs || [];
  $('#arc-cf').innerHTML = CF.length ? `<table><tr><th>${t('h_tourn')}</th><th>${t('h_ourfav')}</th><th>${t('h_saved')}</th><th>${t('h_winner')}</th><th>${t('h_res')}</th></tr>` +
    CF.map(f => `<tr><td>${tf(f.name)} ${f.d.slice(0, 4)}</td><td><b>${pn(f.fav_i, f.fav)}</b></td><td>${dshort(f.fav_at)}</td><td>${f.win ? pn(f.win_i, f.win) : '–'}</td>` +
      `<td style="text-align:center">${f.fav_out && f.win !== f.fav ? `<span class="meta" style="margin:0">${t('pick_out_' + f.fav_out)}</span>` : !f.win && f.fav_ko ? '<span class="ko">✗</span>' : !f.win ? `<span class="meta" style="margin:0">${t('arc_pend')}</span>` : f.win === f.fav ? '<span class="ok">✓</span>' : '<span class="ko">✗</span>'}</td></tr>`).join('') + '</table>'
    : `<p class="meta" style="margin:0">${t('arc_cf_none')}</p>`;
  $('#arc-t').innerHTML = A.tours.length ? A.tours.map(x => {
    const nm = (L === 'fr' ? x.name_fr : x.name), b0 = x.snaps[0];
    const wp = x.winner ? x.snaps.find(s => s.stage === 'before') : null;
    return `<div class="arc-t"><h3>${tf(x.name, nm)}${x.demo ? ` <span class="tag demo">${t('arc_demo_tag')}</span>` : ''} ${sfChip({h: 'H', c: 'CL', g: 'G', i: 'IH'}[x.surf[0]] || 'H')}</h3>
      <p>${x.winner ? t('arc_win', pn(x.wi, x.winner), x.w_rank, wp && wp.wp != null ? pct(wp.wp, 1) : '') : t('arc_live')}</p>
      <table><tr><th>${t('h_stage')}</th>${x.winner ? `<th>${t('h_wchances', last(x.winner))}</th>` : ''}<th>${t('h_ourfav')}</th>${x.demo ? '' : `<th>${t('h_saved')}</th>`}</tr>` +
      x.snaps.map(s => `<tr><td>${t('arc_stage', s.stage)}</td>` + (x.winner ? `<td class="n b">${s.wp == null ? '–' : pct(s.wp, 1)}</td>` : '') +
        `<td>${pn(s.fi, s.fav[0])} <span class="meta" style="margin:0">${pct(s.fav[1], 1)}</span></td>${x.demo ? '' : `<td>${dshort(s.at)}</td>`}</tr>`).join('') + '</table></div>';
  }).join('') : `<p class="meta" style="margin:0">${t('arc_none_t')}</p>`;
  document.querySelectorAll('[data-af]').forEach(b => { b.classList.toggle('on', b.dataset.af === AF); b.textContent = t('af_' + b.dataset.af); });
  const M = A.matches.filter(m => AF === 'all' || (AF === 'pend' ? !m.w : !!m.w));
  $('#arc-m').innerHTML = `<tr><th>${t('h_match')}</th><th>Seeded</th><th>${t('h_res')}</th><th>${t('h_rd')}</th><th>${t('h_tourn')}</th><th>${t('h_saved')}</th></tr>` +
    M.slice(0, AN).map(m => { const fa = m.pa >= .5, pf = fa ? m.pa : 1 - m.pa, fn = fa ? pn(m.ai, m.a) : pn(m.bi, m.b), on = fa ? pn(m.bi, m.b) : pn(m.ai, m.a);
      const res = !m.w ? `<span class="meta" style="margin:0">${t('arc_pend')}</span>` : ((m.w === 'a') === fa ? '<span class="ok">✓</span>' : '<span class="ko">✗</span>');
      return `<tr><td><b>${fn}</b> – ${on}</td><td class="n">${pct(100 * pf, 0)}</td><td style="text-align:center">${res}</td><td>${m.rd ? t('round', m.rd) : '–'}</td>
        <td>${tf(m.t.replace(/ \d{4}$/, ''))}${/\d{4}$/.test(m.t) ? ' ' + m.t.slice(-4) : ''}</td><td>${m.demo ? '–' : dshort(m.at)}</td></tr>`; }).join('');
  $('#arc-more').innerHTML = `<div class="meta" style="margin:0 0 6px">${t('arc_leg')}</div>` + (M.length > AN ? `<button class="btn" id="arc-more-b">${t('arc_more', Math.min(60, M.length - AN))}</button>` : '');
  if (M.length > AN) $('#arc-more-b').onclick = () => { AN += 60; renderArchives(); };
}
document.querySelectorAll('[data-af]').forEach(b => b.onclick = () => { AF = b.dataset.af; AN = 60; renderArchives(); });

// ---- point 15 : « Partager ce visuel » — image 1080×1350 (format Instagram / X) dessinée dans un canvas
const LOGO_SVG = __LOGO_SVG__, SITE_URL = 'seeded-tennis.com';
const SH = {img: null, blob: null, url: '', name: ''};
const shFont = (w, px) => `${w} ${px}px Verdana, Arial, sans-serif`;
function shFit(c, txt, w, px, max) { do { c.font = shFont(w, px); px -= 2; } while (c.measureText(txt).width > max && px > 20); }
function shLogo() { return new Promise(res => { const im = new Image(); im.onload = () => res(im); im.onerror = () => res(null);
  im.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(LOGO_SVG); }); }
async function shDraw(kind) {
  const W = 1080, H = 1350, cv = document.createElement('canvas'); cv.width = W; cv.height = H;
  const c = cv.getContext('2d'), NAVY = '#1d3557', ACC = '#9fd36b', SOFT = '#eef2f7', LINE = '#d9e4f1', GREY = '#6f86a3';
  c.fillStyle = '#fff'; c.fillRect(0, 0, W, H);
  // en-tête : logo + SEEDED + circuit
  c.fillStyle = NAVY; c.fillRect(0, 0, W, 150);
  const lg = await shLogo(); if (lg) c.drawImage(lg, 60, 33, 84, 84);
  c.font = shFont('bold', 60); c.fillStyle = '#fff'; c.textBaseline = 'middle'; c.fillText('SEED', 166, 77);
  const sw = c.measureText('SEED').width; c.fillStyle = ACC; c.fillText('ED', 166 + sw, 77);
  c.font = shFont('bold', 34); c.textAlign = 'right'; c.fillStyle = '#fff'; c.fillText(CIRCUIT === 'wta' ? 'WTA' : 'ATP', W - 60, 77); c.textAlign = 'left';
  // pied : adresse + date
  c.fillStyle = NAVY; c.fillRect(0, H - 110, W, 110);
  c.font = shFont('bold', 34); c.fillStyle = '#fff'; c.fillText(SITE_URL, 60, H - 55);
  c.font = shFont('normal', 26); c.textAlign = 'right'; c.fillStyle = '#d9e4f1';
  c.fillText(new Date().toLocaleDateString(L === 'fr' ? 'fr-FR' : 'en-GB', {day: 'numeric', month: 'long', year: 'numeric'}), W - 60, H - 55); c.textAlign = 'left';
  const bar = (x, y, w, h, frac, col) => { c.fillStyle = SOFT; c.fillRect(x, y, w, h); c.fillStyle = col; c.fillRect(x, y, Math.max(0, Math.min(1, frac)) * w, h); };
  const nr = L === 'fr' ? 'n°' : '#';
  if (kind === 'player') {
    const I = R[PL], P = window._curP || {};
    SH.name = I.slug; SH.url = `#player/${I.slug}`;
    c.fillStyle = NAVY; shFit(c, I.name, 'bold', 76, W - 120); c.fillText(I.name, 60, 235);
    c.font = shFont('normal', 30); c.fillStyle = GREY;
    c.fillText([I.ioc, P.bio && P.bio.age ? t('pl_age', P.bio.age) : ''].filter(Boolean).join('  ·  '), 60, 300);
    c.fillStyle = NAVY; c.font = shFont('bold', 210); c.fillText(fmt(I.note), 52, 450);
    const nw = c.measureText(fmt(I.note)).width;
    c.font = shFont('bold', 34); c.fillText('Seeded Rating', 80 + nw, 410); c.font = shFont('normal', 30); c.fillStyle = GREY; c.fillText('/100', 80 + nw, 460);
    c.fillStyle = NAVY; c.font = shFont('bold', 36); c.fillText(t('sh_rank', I.rank, I.atp && (I.atp_old ? '≈' : '') + I.atp).replace('ATP', TL), 60, 590);
    c.font = shFont('bold', 32); c.fillText(t('sh_by'), 60, 690);
    SFS.forEach((k, j) => { const y = 745 + j * 78, rk = R.filter(r => r[k] > I[k]).length + 1;
      c.font = shFont('normal', 30); c.fillStyle = NAVY; c.fillText(t(k), 60, y);
      bar(250, y - 22, 560, 42, (I[k] - 40) / 60, NAVY);
      c.font = shFont('bold', 32); c.fillText(fmt(I[k]), 835, y); c.font = shFont('normal', 26); c.fillStyle = GREY; c.fillText(nr + rk, 935, y); });
    const rc = P.record && P.record.all;
    c.fillStyle = SOFT; c.fillRect(60, 1060, W - 120, 130);
    c.fillStyle = NAVY; c.font = shFont('bold', 52);
    c.fillText(rc ? `${rc[0]}-${rc[1]}` : '–', 100, 1125);
    const rw = c.measureText(rc ? `${rc[0]}-${rc[1]}` : '–').width;
    c.font = shFont('normal', 28); c.fillStyle = GREY; c.fillText(t('sh_12m'), 120 + rw, 1125);
    if (P.titles != null) { c.textAlign = 'right'; c.font = shFont('bold', 40); c.fillStyle = NAVY; c.fillText(t('sh_titles', P.titles), W - 100, 1125); c.textAlign = 'left'; }
  } else if (kind === 'match') {
    const M = window._pred, A = R[M.a], B = R[M.b], pa = M.p;
    SH.name = A.slug + '-vs-' + B.slug; SH.url = `#predictor/${A.slug}`;
    c.font = shFont('normal', 30); c.fillStyle = GREY;
    c.fillText(`${t('sh_surf', t(M.sf))}  ·  ${t('bo' + M.bo)}`, 60, 225);
    const col = (P_, x, al, pr) => { c.textAlign = al;
      c.fillStyle = NAVY; shFit(c, P_.name, 'bold', 58, 440); c.fillText(P_.name, x, 330);
      c.font = shFont('normal', 28); c.fillStyle = GREY; c.fillText(`Seeded Rating ${fmt(P_[M.sf])}  ·  ${nr}${P_.rank}`, x, 385);
      c.font = shFont('bold', 150); c.fillStyle = pr >= .5 ? NAVY : GREY; c.fillText(pct(100 * pr, 0), x, 560); c.textAlign = 'left'; };
    col(A, 60, 'left', pa); col(B, W - 60, 'right', 1 - pa);
    c.font = shFont('bold', 34); c.fillStyle = GREY; c.textAlign = 'center'; c.fillText(t('sh_win'), W / 2, 655); c.textAlign = 'left';
    c.fillStyle = '#9fb3cc'; c.fillRect(60, 700, W - 120, 70); c.fillStyle = NAVY;
    if (pa >= .5) c.fillRect(60, 700, (W - 120) * pa, 70); else c.fillRect(60 + (W - 120) * pa, 700, (W - 120) * (1 - pa), 70);   // foncé = favori
    let y = 880;
    if (D.h2h && M.a !== M.b) { const key = Math.min(M.a, M.b) + '-' + Math.max(M.a, M.b), list = D.h2h[key] || [];
      const wa = list.filter(m => (m[4] === 0 ? Math.min(M.a, M.b) : Math.max(M.a, M.b)) === M.a).length;
      c.font = shFont('bold', 32); c.fillStyle = NAVY; c.fillText(t('sh_h2h'), 60, y);
      c.textAlign = 'right'; c.font = shFont('bold', 44); c.fillText(`${last(A.name)} ${wa} – ${list.length - wa} ${last(B.name)}`, W - 60, y); c.textAlign = 'left'; y += 110; }
    const fm = i => (D.form[i] || []).slice(0, 10).map(x => x[5]);
    c.font = shFont('bold', 32); c.fillStyle = NAVY; c.fillText(t('form_t'), 60, y); y += 70;
    [[A, M.a], [B, M.b]].forEach(([P_, i]) => { const f = fm(i);
      c.font = shFont('normal', 28); c.fillStyle = NAVY; c.fillText(last(P_.name), 60, y);
      f.reverse().forEach((r, k) => { c.fillStyle = r === 'W' ? NAVY : LINE; c.fillRect(330 + k * 66, y - 26, 56, 40);
        c.fillStyle = r === 'W' ? '#fff' : NAVY; c.font = shFont('bold', 24); c.textAlign = 'center'; c.fillText(r === 'W' ? t('win') : t('loss'), 358 + k * 66, y - 5); c.textAlign = 'left'; });
      y += 70; });
    c.font = shFont('normal', 24); c.fillStyle = GREY; c.fillText(t('sh_est'), 60, H - 150);
  } else if (kind === 'tour') {
    const T_ = window._tshare; SH.name = T_.slug; SH.url = '#tournament';
    c.fillStyle = NAVY; shFit(c, T_.name, 'bold', 64, W - 120); c.fillText(T_.name, 60, 230);
    c.font = shFont('normal', 30); c.fillStyle = GREY; c.fillText(T_.state, 60, 290);
    c.font = shFont('bold', 34); c.fillStyle = NAVY; c.fillText(T_.scen ? '🔮 ' + t('sh_scen') : t('sh_title_odds'), 60, 380);
    const mx = Math.max(...T_.rows.map(r => r[1]), 1);
    T_.rows.forEach(([n, v], j) => { const y = 460 + j * 90;
      c.font = shFont('bold', 30); c.fillStyle = GREY; c.fillText(String(j + 1), 60, y);
      c.fillStyle = NAVY; shFit(c, n, 'bold', 32, 330); c.fillText(n, 110, y);
      bar(470, y - 24, 400, 46, v / mx, j === 0 ? NAVY : '#9fb3cc');
      c.font = shFont('bold', 34); c.fillStyle = NAVY; c.textAlign = 'right'; c.fillText(pct(v, 1), W - 60, y); c.textAlign = 'left'; });
    c.font = shFont('normal', 24); c.fillStyle = GREY; c.fillText(t('sh_est'), 60, H - 150);
  }
  return new Promise(res => cv.toBlob(b => res(b), 'image/png'));
}
async function shOpen(kind) {
  $('#sh-ov').classList.add('on'); $('#sh-msg').textContent = t('sh_hint'); $('#sh-img').removeAttribute('src');
  ['go', 'dl', 'cp'].forEach(k => $('#sh-' + k).textContent = t('sh_' + k));
  SH.blob = await shDraw(kind);
  if (SH.img) URL.revokeObjectURL(SH.img); SH.img = URL.createObjectURL(SH.blob); $('#sh-img').src = SH.img;
  const file = new File([SH.blob], `seeded-${SH.name}.png`, {type: 'image/png'});
  const can = navigator.canShare && navigator.canShare({files: [file]});
  $('#sh-go').style.display = can ? '' : 'none';
  $('#sh-go').onclick = () => navigator.share({files: [file], title: 'Seeded', text: SH.link()}).catch(() => {});
  $('#sh-dl').onclick = () => { const a = document.createElement('a'); a.href = SH.img; a.download = file.name; document.body.appendChild(a); a.click(); a.remove(); };
  $('#sh-cp').onclick = () => { (navigator.clipboard ? navigator.clipboard.writeText(SH.link()) : Promise.reject()).then(() => $('#sh-msg').textContent = t('sh_cpd'), () => $('#sh-msg').textContent = SH.link()); };
}
SH.link = () => `https://${SITE_URL}${langUrl(L)}${SH.url}`;          // point 12 : lien dans la langue affichée
function shClose() { $('#sh-ov').classList.remove('on'); }
document.addEventListener('click', e => { const b = e.target.closest('[data-share]'); if (b && !b.closest('#tour-app')) shOpen(b.dataset.share); });
window.SEEDED_SHARE = data => { window._tshare = data; shOpen('tour'); };
window.SEEDED_SHL = () => t('sh_btn');

// ---- point 15a : concours « Battez le modèle » (duel des pourcentages) — données dans Supabase
// Le navigateur n'utilise que la clé publique (publishable) et des fonctions qui vérifient tout côté serveur :
// pronostic refusé après l'heure du match, pronostics des autres visibles seulement une fois le match commencé.
const SB = __SUPABASE__;
const CT = {loaded: false, loading: false, err: false, matches: [], mine: {}, lead: [], open: {}, leagues: [], board: 'all', boards: {}, invite: null, inviteInfo: null};
const ctStore = (k, v) => { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return CT['_' + k] = v ?? CT['_' + k]; } };
const ctPid = () => { let id = ctStore('seeded_pid'); if (!id) { id = (crypto.randomUUID ? crypto.randomUUID() : 'xxxxxxxx-xxxx-4xxx-8xxx-xxxxxxxxxxxx'.replace(/x/g, () => (Math.random() * 16 | 0).toString(16))); ctStore('seeded_pid', id); } return id; };
// règle « bonus outsider » : bon choix = 10 ÷ chance Seeded du joueur choisi (arrondi, 100 max) ; mauvais choix = 0 (même calcul que Supabase)
const ctWin = (side, sp) => Math.min(100, Math.round(10 / Math.max(0.1, +((side === 'a' ? (sp ?? .5) : 1 - (sp ?? .5))).toFixed(4))));
const ctPts = (pick, w, sp) => pick === w ? ctWin(pick, sp) : 0;
const ctSide = pa => pa >= .5 ? 'a' : 'b';
async function sb(path, body) {
  const r = await fetch(SB.url + '/rest/v1/' + path, body === undefined ? {headers: {apikey: SB.key}} :
    {method: 'POST', headers: {apikey: SB.key, 'Content-Type': 'application/json'}, body: JSON.stringify(body)});
  const txt = await r.text(), j = txt ? JSON.parse(txt) : null;
  if (!r.ok) throw new Error((j && j.message) || r.status);
  return j;
}
async function ctLoad() {
  if (!SB || CT.loading) return; CT.loading = true;
  try {
    const since = new Date(Date.now() - 4 * 864e5).toISOString();
    CT.matches = await sb(`contest_matches?circuit=eq.${CIRCUIT}&starts_at=gte.${since}&order=starts_at.asc`);
    CT.mine = {}; (await sb('rpc/my_picks', {p_player: ctPid()}) || []).forEach(p => CT.mine[p.match_id] = p);
    CT.lead = await sb('rpc/leaderboard', {p_circuit: CIRCUIT}) || [];
    try { CT.leagues = await sb('rpc/my_leagues', {p_player: ctPid()}) || []; } catch (e) { CT.leagues = []; }   // point 3d (jamais bloquant)
    if (CT.board !== 'all' && !CT.leagues.some(l => l.code === CT.board)) CT.board = 'all';
    CT.boards = {}; if (CT.board !== 'all') await lgBoard(CT.board, true);
    if (CT.invite && !CT.inviteInfo) try { CT.inviteInfo = (await sb('rpc/league_info', {p_code: CT.invite}) || [])[0] || {none: 1}; } catch (e) {}
    CT.loaded = true; CT.err = false;
  } catch (e) { CT.err = true; }
  CT.loading = false; renderContest();
}
function renderContest() {
  const pg = $('#p-contest'); if (!pg) return;
  const fr = L === 'fr', P = v => pct(100 * v, 0);
  if (!SB) { $('#ct-open').innerHTML = `<p class="meta" style="margin:0">${t('ct_off')}</p>`; $('#ct-done').innerHTML = ''; $('#ct-lead').innerHTML = ''; $('#ct-me').innerHTML = ''; return; }
  if (!CT.loaded) { $('#ct-open').innerHTML = CT.err ? `<p class="ct-err" style="margin:0">${t('ct_err')}</p>` : '…'; if (!CT.err) ctLoad(); }
  const me = ctStore('seeded_pseudo');
  // pseudo + score
  const L_ = CT.lead, myRow = L_.find(r => !r.is_model && r.pseudo === me), bot = L_.find(r => r.is_model);
  $('#ct-me').innerHTML = (me ? `<p style="margin:0 0 8px">${t('ct_you', me)} · <a class="ql" href="javascript:ctRename()">${t('ct_change')}</a></p>` :
    `<div class="box"><div class="boxin"><p style="margin:0 0 6px">${t('ct_pseudo')}</p><input id="ct-ps" maxlength="20" style="font:inherit;padding:4px 6px;width:180px">
      <button class="btn shb" onclick="ctSetPseudo()">${t('ct_go')}</button> <span id="ct-ps-msg" class="ct-err"></span></div></div>`) +
    (me && myRow ? `<div class="ct-sc"><div class="me">${t('ct_avg')}<b>${num(Math.round(myRow.total))}</b></div><div>${t('ct_model')}<b>${bot ? num(Math.round(bot.total)) : '–'}</b></div>
      <div>${t('ct_n')}<b>${myRow.n}</b></div><div>${t('ct_rank')}<b>${L_.filter(r => r.total > myRow.total).length + 1}</b></div></div>` : '');
  if (!CT.loaded) return;
  const now = Date.now(), open = CT.matches.filter(m => new Date(m.starts_at) > now && !m.void), done = CT.matches.filter(m => new Date(m.starts_at) <= now).reverse();
  const when = iso => new Date(iso).toLocaleString(fr ? 'fr-FR' : 'en-GB', {weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit'});
  $('#ct-open').innerHTML = open.length ? open.map(m => { const my = CT.mine[m.id] ? ctSide(CT.mine[m.id].pa) : null, sp = m.seeded_pa;
    const btn = side => `<button class="${my === side ? 'on' : ''}" onclick="ctSave('${m.id}', '${side}', this)">${side === 'a' ? m.a : m.b}<small>+${ctWin(side, sp)} pts · Seeded ${pct(100 * (side === 'a' ? (sp ?? .5) : 1 - (sp ?? .5)), 0)}</small></button>`;
    return `<div class="ct-m" data-ct="${m.id}"><div class="ct-pk">${btn('a')}${btn('b')}</div>
      <div class="ct-f"><span>${oTour(m.tourney)} · ${t('ct_closes', when(m.starts_at))}</span><span data-msg class="ct-ok">${my ? t('ct_saved') : t('ct_tap')}</span></div></div>`; }).join('')
    : `<p class="meta" style="margin:0">${t('ct_none_open')}</p>`;
  $('#ct-done').innerHTML = done.length ? done.map(m => { const my = CT.mine[m.id] ? ctSide(CT.mine[m.id].pa) : null, sp = m.seeded_pa, w = m.winner, sd = sp == null ? null : ctSide(sp);
    const nm = side => side === 'a' ? m.a : m.b, mark = side => !w || m.void ? '' : side === w ? ' <span class="ct-ok">✓</span>' : ' <span class="ct-err">✗</span>';
    const res = m.void ? t('ct_void') : w ? t('ct_res', nm(w)) : t('ct_live');
    return `<div class="ct-m"><div class="ct-n"><span>${nlink(m.a)}</span><span>${nlink(m.b)}</span></div>
      <div class="ct-f" style="margin-top:4px"><span>${oTour(m.tourney)} · ${my ? t('ct_mine', nm(my) + mark(my), sd ? nm(sd) + mark(sd) : null) : t('ct_nopick') + (sd ? ' · Seeded : ' + nm(sd) + mark(sd) : '')}</span>
      <span>${res}${w && !m.void ? ' · ' + t('ct_pts', my ? ctPts(my, w, sp) + ' pts' : '–', sd ? ctPts(sd, w, sp) + ' pts' : '–') : ''}</span></div>
      <div class="ct-f"><a class="ql" href="javascript:ctAll('${m.id}')">${t('ct_all')}</a></div><div data-all="${m.id}"></div></div>`; }).join('')
    : `<p class="meta" style="margin:0">${t('ct_none_done')}</p>`;
  // point 3d : onglets « Général » + mes ligues ; le classement affiché est celui de l'onglet choisi
  $('#ct-tabs').innerHTML = CT.leagues.length ? [['all', t('lg_all')], ...CT.leagues.map(l => [l.code, l.name])].map(([c, n]) =>
    `<button class="${CT.board === c ? 'on' : ''}" onclick="lgShow('${c}')">${esc(n)}</button>`).join('') : '';
  const LB = CT.board === 'all' ? L_ : (CT.boards[CT.board] || null);
  if (!LB) { $('#ct-lead').innerHTML = '…'; } else
  $('#ct-lead').innerHTML = LB.length ? `<table class="ct-lead"><tr><th>#</th><th>Pseudo</th><th>${t('ct_n')}</th><th>Pts</th></tr>` +
    LB.map((r, i) => `<tr class="${r.is_model ? 'bot' : r.pseudo === me ? 'me' : ''}"><td>${i + 1}</td><td>${r.is_model ? t('ct_model') : `<a class="ql" onclick="ctPlayer(this.textContent)">${r.pseudo}</a>`}</td><td class="n">${r.n}</td><td class="n b">${num(Math.round(r.total))}</td></tr>`).join('') +
    `</table><div class="meta" style="margin:6px 0 0">${t(CT.board === 'all' ? 'ct_lead_note' : 'lg_note')}</div>` : `<p class="meta" style="margin:0">${t('ct_lead_none')}</p>`;
  renderLeagues(me);
}
// ---- point 3d : ligues privées (façon Mon Petit Prono) — tout passe par des fonctions Supabase (tools/contest_leagues.sql)
const esc = x => String(x ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'})[c]);
const lgLink = c => location.origin + location.pathname + '#contest/join/' + c;
async function lgBoard(code, quiet) {
  try { CT.boards[code] = await sb('rpc/league_board', {p_code: code, p_circuit: CIRCUIT}) || []; } catch (e) { CT.boards[code] = []; }
  if (!quiet) renderContest();
}
function lgShow(code) { CT.board = code; if (code !== 'all' && !CT.boards[code]) { renderContest(); lgBoard(code); } else renderContest(); }
function renderLeagues(me) {
  const I = CT.inviteInfo, mine = CT.invite && CT.leagues.some(l => l.code === CT.invite);
  $('#ct-inv').innerHTML = !CT.invite || mine ? '' : !I ? '' : I.none ? `<div class="lg-inv ct-err">${t('lg_unknown', esc(CT.invite))}</div>` :
    `<div class="lg-inv"><b>${t('lg_invited', esc(I.name), esc(I.owner_pseudo), I.members)}</b><div class="lg-f">${me ? `<button class="btn shb" onclick="lgJoin('${esc(I.code)}')">${t('lg_join_btn')}</button>` : `<span class="meta" style="margin:0">${t('lg_need')}</span>`}<span id="lg-inv-msg" class="ct-err"></span></div></div>`;
  if (!me) { $('#ct-lg').innerHTML = `<p class="meta" style="margin:0">${t('lg_need')}</p>`; return; }
  $('#ct-lg').innerHTML = `<p class="meta" style="margin:0 0 6px">${t('lg_intro')}</p>` +
    CT.leagues.map(l => `<div class="lg-row"><span><a class="ql" href="javascript:lgShow('${l.code}')"><b>${esc(l.name)}</b></a> · ${t('lg_members', l.members)}${l.is_owner ? ' · ' + t('lg_owner') : ''}</span>
      <span><span class="lg-code">${l.code}</span> <button class="btn" onclick="lgShare('${l.code}', this)">${t('lg_invite')}</button>
      <a class="ql" style="font-size:12px" href="javascript:lgLeave('${l.code}', ${l.is_owner})">${t(l.is_owner ? 'lg_delete' : 'lg_leave')}</a></span></div>`).join('') +
    `<div class="lg-f"><input type="text" id="lg-name" maxlength="30" placeholder="${t('lg_name_ph')}"><label style="font-size:13px"><input type="checkbox" id="lg-bot" checked> ${t('lg_bot')}</label>
      <button class="btn shb" onclick="lgCreate()">${t('lg_create')}</button></div>
     <div class="lg-f"><input type="text" id="lg-code" maxlength="6" placeholder="${t('lg_code_ph')}" style="text-transform:uppercase;width:110px"><button class="btn" onclick="lgJoin()">${t('lg_join_btn')}</button>
      <span id="lg-msg"></span></div>`;
}
const lgErr = e => { const m = e.message || ''; return t(/code_inconnu/.test(m) ? 'lg_e_code' : /ligue_pleine/.test(m) ? 'lg_e_full' : /trop_de_ligues/.test(m) ? 'lg_e_many' : /nom_invalide/.test(m) ? 'lg_e_name' : /pas_de_pseudo/.test(m) ? 'lg_need' : 'ct_err'); };
const lgMsg = (txt, ok) => { const m = $('#lg-msg'); if (m) { m.className = ok ? 'ct-ok' : 'ct-err'; m.innerHTML = txt; } };
async function lgCreate() {
  const n = ($('#lg-name').value || '').trim();
  if (n.length < 3) { lgMsg(t('lg_e_name')); return; }
  try { const code = await sb('rpc/create_league', {p_player: ctPid(), p_name: n, p_with_model: $('#lg-bot').checked});
    CT.board = code; CT.loaded = false; await ctLoad(); lgMsg(t('lg_created', esc(n), code), true); }
  catch (e) { lgMsg(lgErr(e)); }
}
async function lgJoin(code) {
  code = (code || $('#lg-code').value || '').trim().toUpperCase();
  if (!/^[A-Z2-9]{6}$/.test(code)) { lgMsg(t('lg_e_code')); return; }
  try { await sb('rpc/join_league', {p_player: ctPid(), p_code: code}); CT.board = code; CT.invite = null; CT.inviteInfo = null;
    if (location.hash.includes('/join/')) history.replaceState(null, '', '#contest');
    CT.loaded = false; await ctLoad(); }
  catch (e) { const m = $('#lg-inv-msg'); if (m && code === CT.invite) m.textContent = lgErr(e); else lgMsg(lgErr(e)); }
}
async function lgLeave(code, owner) {
  if (!confirm(t(owner ? 'lg_conf_del' : 'lg_conf_leave'))) return;
  try { await sb('rpc/leave_league', {p_player: ctPid(), p_code: code}); if (CT.board === code) CT.board = 'all'; CT.loaded = false; await ctLoad(); }
  catch (e) { lgMsg(lgErr(e)); }
}
async function lgShare(code, btn) {
  const l = CT.leagues.find(x => x.code === code) || {}, url = lgLink(code), txt = t('lg_share_txt', l.name, code);
  try { if (navigator.share) { await navigator.share({title: 'Seeded', text: txt, url}); return; } } catch (e) { if (e.name === 'AbortError') return; }
  try { await navigator.clipboard.writeText(txt + ' ' + url); btn.textContent = t('lg_copied'); setTimeout(() => btn.textContent = t('lg_invite'), 2000); }
  catch (e) { prompt(t('lg_copy_hint'), url); }
}
async function ctSave(id, side, btn) {
  const b = btn.closest('[data-ct]'), msg = b.querySelector('[data-msg]'), v = side === 'a' ? 1 : 0;
  if (!ctStore('seeded_pseudo')) { msg.className = 'ct-err'; msg.textContent = t('ct_need'); return; }
  try { await sb('rpc/submit_pick', {p_player: ctPid(), p_match: id, p_pa: v}); CT.mine[id] = {match_id: id, pa: v}; b.querySelectorAll('.ct-pk button').forEach((x, k) => x.classList.toggle('on', k === (v ? 0 : 1))); msg.className = 'ct-ok'; msg.textContent = t('ct_saved'); }
  catch (e) { msg.className = 'ct-err'; msg.textContent = /match_ferme/.test(e.message) ? t('ct_closed') : t('ct_err'); }
}
async function ctSetPseudo() {
  const v = ($('#ct-ps').value || '').trim(), m = $('#ct-ps-msg');
  if (!/^[A-Za-z0-9_.-]{3,20}$/.test(v)) { m.textContent = t('ct_badpseudo'); return; }
  try { await sb('rpc/set_pseudo', {p_player: ctPid(), p_pseudo: v}); ctStore('seeded_pseudo', v); renderContest(); }
  catch (e) { m.textContent = /pseudo_pris/.test(e.message) ? t('ct_taken') : /pseudo_reserve/.test(e.message) ? t('ct_reserved') : t('ct_err'); }
}
function ctRename() { try { localStorage.removeItem('seeded_pseudo'); } catch (e) { CT._seeded_pseudo = null; } renderContest(); }
async function ctAll(id) {
  const box = document.querySelector(`[data-all="${id}"]`); if (box.innerHTML) { box.innerHTML = ''; return; }
  const m = CT.matches.find(x => x.id === id) || {};
  try { const rows = await sb('rpc/match_picks', {p_match: id}) || [];
    box.innerHTML = rows.length ? '<table class="ct-lead" style="margin-top:6px">' + rows.map(r => `<tr><td><a class="ql" onclick="ctPlayer(this.textContent)">${r.pseudo}</a></td><td>${r.pa >= .5 ? m.a : m.b}</td><td class="n">${r.points == null ? '' : Math.round(r.points) + ' pts'}</td></tr>`).join('') + '</table>'
      : `<div class="meta" style="margin:4px 0 0">${t('ct_nobody')}</div>`; }
  catch (e) { box.innerHTML = `<div class="ct-err">${t('ct_err')}</div>`; }
}
async function ctPlayer(name) {
  $('#ct-pl-box').style.display = ''; $('#ct-pl-h').textContent = t('ct_pl_h', name); $('#ct-pl').innerHTML = '…';
  try { const rows = await sb('rpc/player_picks', {p_pseudo: name}) || [];
    $('#ct-pl').innerHTML = rows.length ? '<table class="ct-lead">' + rows.map(r => `<tr><td>${nlink(r.a)} – ${nlink(r.b)}</td><td><b>${r.pa >= .5 ? r.a : r.b}</b></td><td class="n">${r.points == null ? '' : Math.round(r.points) + ' pts'}</td></tr>`).join('') + '</table>'
      : `<p class="meta" style="margin:0">${t('ct_pl_none')}</p>`; }
  catch (e) { $('#ct-pl').innerHTML = `<div class="ct-err">${t('ct_err')}</div>`; }
  $('#ct-pl-box').scrollIntoView({block: 'nearest'});
}
     // appelé par la page tournoi intégrée
// ---- encadré d'avis (formulaire Tally ; la page et la langue sont transmises en champs cachés)
const FB = '__FB__';
function fbUrl(kind) {
  const page = (CIRCUIT === 'wta' ? 'wta/' : '') + (location.hash || '#home').slice(1);   // avis venus de la WTA repérables
  return `https://tally.so/${kind}/${FB}?page=${encodeURIComponent(page)}&lang=${L}` + (kind === 'embed' ? '&hideTitle=1&transparentBackground=1' : '');
}
function fbToggle(force) {
  const p = $('#fb-panel'), open = force === undefined ? !p.classList.contains('on') : force;
  p.classList.toggle('on', open);
  if (open) { $('#fb-frame').src = fbUrl('embed'); $('#fb-alt').innerHTML = t('fb_alt', fbUrl('r')); }
}
setTimeout(() => { try { if (!localStorage.getItem('seeded_fb_seen')) { $('#fb-btn').classList.add('hey'); localStorage.setItem('seeded_fb_seen', '1'); } } catch (e) {} }, 4000);
function renderFeedback() { $('#fb-btn').textContent = t('fb_btn'); $('#fb-title').textContent = t('fb_title'); $('#fb-idea').innerHTML = t('id_fb'); }

// point 18 (ancien 50) : adresse de contact, assemblée dans le navigateur (jamais en clair dans la page, contre les robots de spam)
const MAIL = ['contact', ['seeded-tennis', 'com'].join('.')].join('@');
function fillMail() { document.querySelectorAll('.mailto').forEach(a => { a.href = 'mailto:' + MAIL + (a.dataset.s ? '?subject=' + encodeURIComponent(a.dataset.s) : ''); if (!a.dataset.keep) a.textContent = MAIL; }); }
function renderAll() { renderFeedback(); renderStatic(); renderHome(); renderHomeNext(); renderMatches(); renderOdds(); renderRating(); renderCalendar(); renderSurface(); renderPlayer(); renderPredictor(); renderRecord(); renderArchives(); renderContest(); renderMethod(); fillMail(); if (EVK) renderEvent(); if (location.hash.startsWith('#nations')) renderNations();
  renderDrawSel(); renderHomeDraw(); if (TOUR) TOUR.setLang(L); }

// ------------------------------------------------------------ interactions
document.querySelectorAll('[data-lang]').forEach(a => a.onclick = () => {
  L = a.dataset.lang; try { localStorage.setItem('seeded_lang', L); } catch (e) {}
  if (PAGE_L && L !== PAGE_L) { location.href = langUrl(L) + location.hash; return; }      // point 12 : l'autre langue = l'autre adresse
  renderAll(); });
document.querySelectorAll('[data-s]').forEach(b => b.onclick = () => { location.hash = rHash(rview, b.dataset.s); });
document.querySelectorAll('[data-v]').forEach(b => b.onclick = () => { location.hash = rHash(b.dataset.v, surf); });
$('#rq').oninput = renderRating;
['#pa', '#pb', '#ps', '#pbo'].forEach(s => $(s).onchange = renderPredictor);
$('#ps').value = 'clay';

function route() {
  let [id, arg, arg2] = (location.hash || '#home').slice(1).split('/');
  if (id === 'draw') id = 'pdraw';                               // point 9 : #draw/<id> = tableau d'un tournoi passé
  if (!document.getElementById('p-' + id)) id = 'home';
  if (id === 'player') { if (arg && SLUG[arg] != null) PL = SLUG[arg]; renderPlayer(); }
  if (id === 'surface') { if (SFS.includes(arg)) SF = arg; renderSurface(); }
  if (id === 'rating') { const [v0, s0] = (arg || '').split('-'), isV = ['sv', 'rt'].includes(v0);
    rview = isV ? v0 : 'gen'; const sa = isV ? s0 : v0; surf = SFS.includes(sa) || (sa === 'gap' && !isV) ? sa : 'note';
    document.querySelectorAll('[data-s]').forEach(x => x.classList.toggle('on', x.dataset.s === surf)); renderRating(); }
  if (id === 'contest' && arg === 'join' && arg2) { CT.invite = arg2.toUpperCase(); CT.inviteInfo = null; if (CT.loaded) ctLoad(); }   // lien d'invitation d'une ligue (point 3d)
  else if (id === 'contest' && CT.loaded) ctLoad();                       // rafraîchit en revenant sur la page
  if (id === 'event') { EVK = decodeURIComponent(arg || ''); renderEvent(); }
  if (id === 'nations') renderNations();
  if (id === 'past') renderPast();
  if (id === 'pdraw' || id === 'draw') { PDID = arg || ''; PDR = null; renderPD(); }
  if (id === 'tournament') { const sl = arg && DRAWS.some(x => x.slug === arg) ? arg : dDef(); if (sl !== DSL || !TOUR) showDraw(sl); }
  if (id === 'calendar') { calCat = ['big', '500', '250', 'C'].includes(arg) ? arg : 'all'; renderCalendar(); }
  if (id === 'predictor' && arg && SLUG[arg] != null) {           // « Comparer » depuis une page joueur
    const k = SLUG[arg]; $('#pa').value = k; if (+$('#pb').value === k) $('#pb').value = k === 0 ? 1 : 0; renderPredictor(); }
  document.querySelectorAll('.page').forEach(p => p.style.display = p.id === 'p-' + id ? 'block' : 'none');
  document.querySelectorAll('.nav a').forEach(a => a.classList.toggle('on', a.getAttribute('href') === '#' + (['surface', 'event', 'nations', 'pdraw'].includes(id) ? 'calendar' : id === 'archives' ? 'record' : id === 'past' ? 'tournament' : id)));
  window.scrollTo(0, 0);
  if (id === 'rating' && arg2 && SLUG[arg2] != null) {          // #rating/clay/carlos-alcaraz : surligne le joueur dans le classement
    const a = document.querySelector(`#r-full a[href="#player/${arg2}"]`), tr = a && a.closest('tr');
    if (tr) { tr.classList.add('hl'); tr.scrollIntoView({block: 'center'}); } }
  if (id === 'method' && /^\d+$/.test(arg || '')) {            // #method/2 : va directement à la section 2 de la méthodologie
    const h = document.querySelectorAll(`[data-mlang="${L}"] h2`)[+arg - 1]; if (h) h.scrollIntoView(); }
}
window.onhashchange = route;
renderAll(); route();
</script>__CFB__</body></html>"""

import os
# point 15a : adresse + clé PUBLIQUE de Supabase (secrets GitHub SUPABASE_URL / SUPABASE_PUBLISHABLE_KEY) ; jamais la clé secrète
_sb_url, _sb_key = os.environ.get("SUPABASE_URL", "").rstrip("/"), os.environ.get("SUPABASE_PUBLISHABLE_KEY", "")
SUPABASE_JS = json.dumps({"url": _sb_url, "key": _sb_key}) if (_sb_url and _sb_key.startswith("sb_publishable_")) else "null"


import flags


def upcoming(sd):
    """Point 9 : prochains matchs connus. Source 1 = tableaux en cours (Matchstat) : chaque match dont les deux joueurs
    sont connus et qui n'est pas encore joué, avec la proba Seeded du simulateur de la page tournoi. Source 2 = matchs
    cotés (The Odds API : heure de début + proba du marché, circuit principal seulement). Jamais de match inventé."""
    from seeded_model import bo3_to_bo5
    import numpy as np
    R = sd["ranking"]
    by_name = {r["name"]: i for i, r in enumerate(R)}
    items = []
    for x in sd.get("draws", []):
        d = sd.get("drawd", {}).get(x["slug"])
        if x.get("final") or not d:
            continue
        P, br = d["players"], [None if b == -1 else b for b in d["bracket"]]
        won = {(min(w, l), max(w, l)): w for w, l, *_ in d["played"]}
        cur, size, k = [(b if b is not None else "bye") for b in br], len(br), 0
        while len(cur) > 1:
            left, nxt = size >> k, []
            for i in range(0, len(cur), 2):
                a_, b_ = cur[i], cur[i + 1]
                if a_ == "bye" or b_ == "bye":
                    nxt.append(b_ if a_ == "bye" else a_)
                elif a_ is None or b_ is None:
                    nxt.append(None)                       # adversaire pas encore connu
                elif (min(a_, b_), max(a_, b_)) in won:
                    nxt.append(won[(min(a_, b_), max(a_, b_))])
                else:
                    pa, pb = P[a_], P[b_]
                    pr = 1 / (1 + 10 ** ((pb["level"] - pa["level"]) / 400 / (1 + pa.get("u", 0) + pb.get("u", 0)) ** 0.5))   # + point 8b
                    if d.get("bo") == 5:
                        pr = float(bo3_to_bo5(np.array([pr]))[0])
                    side = lambda q: [q["name"], flags.iso_player(q.get("ioc") or "") or "", q.get("seed"), q.get("entry"),
                                      q.get("note"), by_name.get(q["name"])]
                    items.append({"s": x["slug"], "rd": {2: "F", 4: "SF", 8: "QF"}.get(left, f"R{left}"), "a": side(pa), "b": side(pb),
                                  "p": round(pr, 4), "time": None, "pm": None})
                    nxt.append(None)
            cur, k = nxt, k + 1
    for e in (sd.get("odds") or {}).get("events", []):     # matchs cotés : heure + marché (affichage seulement)
        hit = next((m for m in items if {m["a"][5], m["b"][5]} == {e.get("ai"), e.get("bi")} and e.get("ai") is not None), None)
        if hit:
            hit["time"] = e["time"]
            hit["pm"] = e["pm"] if hit["a"][5] == e["ai"] else round(1 - e["pm"], 4)
        elif e.get("ps") is not None:
            side = lambda i, n: [n, R[i]["iso"], None, None, R[i].get("note"), i] if i is not None else [n, "", None, None, None, None]
            items.append({"s": None, "t": e["t"], "rd": None, "a": side(e.get("ai"), e["a"]), "b": side(e.get("bi"), e["b"]),
                          "p": e["ps"], "time": e["time"], "pm": e["pm"]})
    return {"items": items}
def flag_css(d):
    """Point 1 : feuille de style des drapeaux, réduite aux pays présents dans les données de la page."""
    used = {r.get("iso") for r in d.get("ranking", [])} | set((d.get("tflags") or {}).values())
    used |= {e.get("iso") for e in (d.get("cal") or {}).get("ch", []) if isinstance(e, dict)}
    used |= set(d.get("pal_isos") or []) | {x.get("iso") for x in d.get("draws") or []} | set(d.get("draw_isos") or [])
    used |= {c for tie in (d.get("tnext") or {}).get("ties", []) for c in tie}   # point 16 : Coupe Davis 2027
    return "\n".join(l for l in flags.css().split("\n") if not l.startswith(".fl-") or l[4:l.index("{")] in used)

SEO_TXT = {
    "en": ("Seeded — tennis by the numbers | {T} ratings & predictions",
           "Seeded rates every {T} player out of 100 from their real level and gives each player's chances in every match and draw: "
           "rankings, player pages, calendar, match predictor, archives."),
    "fr": ("Seeded — le tennis en chiffres | notes et pronostics {T}",
           "Seeded note chaque {J} {T} sur 100 selon son vrai niveau et donne les chances de {C} pour chaque match et chaque tableau : "
           "classements, fiches, calendrier, comparateur, archives."),
}


def seo_head(lang, circ):
    """Point 12 : balises de référencement d'une page (titre, description, adresse canonique, hreflang, aperçu de partage)."""
    T = "WTA" if circ == "wta" else "ATP"
    title, desc = (x.format(T=T, J="joueuse" if circ == "wta" else "joueur", C="chacune" if circ == "wta" else "chacun") for x in SEO_TXT[lang])
    if circ == "wta":
        title = title.replace("Seeded —", "Seeded WTA —")
    f = "wta.html" if circ == "wta" else ""
    url = {"en": f"https://{SITE_URL}/{f}", "fr": f"https://{SITE_URL}/fr/{f}"}
    img = f"https://{SITE_URL}/apple-touch-icon{'-wta' if circ == 'wta' else ''}.png"
    e = html.escape
    tags = [f'<meta name="description" content="{e(desc)}">', f'<link rel="canonical" href="{url[lang]}">',
            f'<link rel="alternate" hreflang="en" href="{url["en"]}">', f'<link rel="alternate" hreflang="fr" href="{url["fr"]}">',
            f'<link rel="alternate" hreflang="x-default" href="{url["en"]}">',
            '<meta property="og:type" content="website">', '<meta property="og:site_name" content="Seeded">',
            f'<meta property="og:title" content="{e(title)}">', f'<meta property="og:description" content="{e(desc)}">',
            f'<meta property="og:url" content="{url[lang]}">', f'<meta property="og:image" content="{img}">',
            f'<meta property="og:locale" content="{"fr_FR" if lang == "fr" else "en_GB"}">',
            f'<meta property="og:locale:alternate" content="{"en_GB" if lang == "fr" else "fr_FR"}">',
            '<meta name="twitter:card" content="summary">']
    return title, "\n".join(tags)


def page(data_obj, facts, tour, circ="atp", files=True, lang=None):
    """lang=None : fichier autonome (langue choisie dans la page) ; 'en' / 'fr' : page publiée à son adresse (point 12)."""
    title, seo = seo_head(lang or "en", circ)
    # 18/12 (point 3b) : Cloudflare Web Analytics (sans cookie) — seulement sur le vrai site, jamais dans les copies autonomes (artifact)
    beacon = __import__("seo_pages").CF_BEACON if files else ""   # jeton : un seul endroit, src/seo_pages.py
    h = (HTML.replace("__HL__", lang or "en").replace("__TITLE__", html.escape(title)).replace("__SEO__", seo if lang else "")
             .replace("__PAGEL__", lang or "").replace("__FAV__", logo.favicon_links(files, circ)).replace("__LOGO__", logo.icon(bg=None)).replace("__LOGO_SVG__", json.dumps(logo.icon(size=128))).replace("__SUPABASE__", SUPABASE_JS)
             .replace("__FB__", FEEDBACK_FORM).replace("__M_CSS__", methodo.CSS).replace("__LEGAL__", legal.pages()).replace("__M_EN__", methodo.render("en", facts, circ))
             .replace("__M_FR__", methodo.render("fr", facts, circ)).replace("__CIRCUIT__", circ)
             .replace("__TCSS__", T_CSS).replace("__TJS__", T_JS).replace("__FACTS__", json.dumps(facts))
             .replace("__TOUR__", tour).replace("__CFB__", beacon).replace("__DATA__", json.dumps(data_obj))
             .replace("__FLAGS_CSS__", flag_css(data_obj)))
    if lang:              # point 12 : boutons ATP | WTA vers les adresses propres de la même langue
        base = "/fr/" if lang == "fr" else "/"
        h = h.replace('href="index.html" data-circ="atp"', f'href="{base}" data-circ="atp"').replace('href="wta.html" data-circ="wta"', f'href="{base}wta.html" data-circ="wta"')
    if lang == "fr":      # point 12 : page dans /fr/ → fichiers du site cherchés à la racine
        h = (h.replace("'data/", "'/data/").replace("`data/", "`/data/")
              .replace('href="favicon', 'href="/favicon').replace('href="apple-touch', 'href="/apple-touch'))
    if circ == "wta":
        for a, b in WTA_THEME.items():
            h = h.replace(a, b).replace(a.upper(), b).replace(a.replace("#", "%23"), b.replace("#", "%23"))
    return h


(SITE / "data").mkdir(exist_ok=True)
import seo_pages
SEO_GROUPS = []
for circ, html_name, pdir, h2h_name, alone in (("atp", "index.html", "p", "h2h.json", "seeded-standalone.html"),
                                                ("wta", "wta.html", "w", "h2h_wta.json", "seeded-standalone-wta.html")):
    site_data, facts, tour = load_circuit(circ)
    # 1) version publiée : face-à-face et pages joueurs à part (chargés à la demande)
    (SITE / "data" / h2h_name).write_text(json.dumps(site_data["h2h"]))
    (SITE / "data" / pdir).mkdir(exist_ok=True)
    for f in (SITE / "data" / pdir).glob("*.json"):
        f.unlink()
    for p in site_data["players"]:
        (SITE / "data" / pdir / f"{p['id']}.json").write_text(json.dumps(p))
    (SITE / "data" / ("events_wta.json" if circ == "wta" else "events.json")).write_text(json.dumps(site_data.get("evh", {})))
    # point 17 : tableaux disponibles (index dans la page, chaque tableau dans data/draws/<slug>.json, chargé à la demande)
    site_data["draws"] = [dict(x, iso=flags.iso_tourney(x["city"]) or flags.iso_player(x.get("cc") or "") or "")
                          for x in DRAWS_IDX if x["circ"] == circ]
    ddir = SITE / "data" / "draws"
    ddir.mkdir(exist_ok=True)
    if circ == "atp":
        for f in ddir.glob("*.json"):
            f.unlink()
    site_data["drawd"], _disos = {}, set()
    for x in site_data["draws"]:
        src = OUT / "draws" / f"{x['slug']}_data.json"
        _dd = json.loads(src.read_text())
        for _p in _dd.get("players", []):            # 8/12 : drapeau de CHAQUE joueur du tableau (avant : seulement le top 300)
            _p["iso"] = flags.iso_player(_p.get("ioc") or "") or ""
            _disos.add(_p["iso"])
        (ddir / f"{x['slug']}.json").write_text(json.dumps(_dd, ensure_ascii=False))
        site_data["drawd"][x["slug"]] = _dd
    _disos |= {_p.get("iso") for _p in json.loads(tour).get("players", [])}      # démo AO 2026 comprise
    site_data["draw_isos"] = sorted(i for i in _disos if i)
    site_data["upc"] = upcoming(site_data)          # point 9 (liste) : matchs à venir, page « Matchs » + encadré de l'accueil
    # point 14 : matchs passés (proba figée dès que l'affiche est connue, résultat ajouté ensuite) → state/match_log*.json
    site_data["past"] = match_log.update(site_data, STATE / ("match_log_wta.json" if circ == "wta" else "match_log.json"))
    if os.environ.get("SEEDED_PAST_DEMO"):          # APERÇU LOCAL UNIQUEMENT : exemple tiré d'un tableau terminé
        site_data["past"] = match_log.demo(circ)
    # point 9 : tableaux des tournois passés (data/pd ou data/pdw/<id>.json) ; l'aperçu autonome n'embarque que ceux du top 10
    pdsrc, pddst = OUT / ("pd_wta" if circ == "wta" else "pd"), SITE / "data" / ("pdw" if circ == "wta" else "pd")
    if pddst.exists():
        shutil.rmtree(pddst)
    if pdsrc.exists():
        shutil.copytree(pdsrc, pddst)
    # 18/12 (point 12b, demande de Cyrus) : index des tournois passés, un fichier par saison (data/pd/idx-<année>.json) ;
    # les 2 dernières saisons sont aussi dans la page (pas de chargement), les autres sont chargées à la demande
    PDY = {}
    if pdsrc.exists():
        for f in pdsrc.glob("*.json"):
            try:
                d = json.loads(f.read_text())
                R_, P_ = d.get("r") or [], d.get("p") or []
                nm = lambda i: [P_[i][0], P_[i][1] or "", P_[i][2]] if i is not None and 0 <= i < len(P_) else None
                fin = R_[-1][1][0] if R_ and R_[-1][0] == "F" and R_[-1][1] else None
                ch, ru, sc = (nm(fin[1] if fin[2] else fin[0]), nm(fin[0] if fin[2] else fin[1]), fin[3]) if fin else (None, None, "")
                PDY.setdefault(d["d"][:4], []).append([d["id"], d["n"], d.get("lv") or "", d.get("iso") or "", d["d"], d.get("s") or "",
                                                       2 * len(R_[0][1]) if R_ else 0, ch, ru, sc])
            except Exception as e:
                print("  index des tournois passés : fichier ignoré", f.name, type(e).__name__)
        for y, L_ in PDY.items():
            L_.sort(key=lambda x: (x[4], x[1]), reverse=True)
            (pddst / f"idx-{y}.json").write_text(json.dumps(L_, ensure_ascii=False, separators=(",", ":")))
    site_data["pdy"] = sorted(PDY, reverse=True)
    site_data["pdi"] = {y: PDY[y] for y in site_data["pdy"][:2]}
    print(f"  tournois passés : {sum(map(len, PDY.values()))} sur {len(PDY)} saisons")
    want = {x[11] for p in site_data["players"][:10] for x in p.get("pal", []) if len(x) > 11}
    site_data["pdd"] = {i: json.loads((pdsrc / f"{i}.json").read_text()) for i in want if (pdsrc / f"{i}.json").exists()}
    former = site_data.pop("former", None) or []           # point 13 : seulement pour les pages Google, jamais dans la page du site
    light = {k: v for k, v in site_data.items() if k not in ("h2h", "players", "evh", "drawd", "pdd")}
    (SITE / html_name).write_text(page(light, facts, tour, circ, lang="en"), encoding="utf-8")
    (SITE / "fr").mkdir(exist_ok=True)          # point 12 : version française à sa propre adresse (/fr/, /fr/wta.html)
    (SITE / "fr" / html_name).write_text(page(light, facts, tour, circ, lang="fr"), encoding="utf-8")
    # point 10 : une vraie page par joueur pour Google (+ index A-Z), en anglais et en français
    SEO_GROUPS += seo_pages.build(site_data, circ, SITE, SITE_URL, flags.css(), site_html=(SITE / "fr" / html_name).read_text(),
                                  theme=WTA_THEME if circ == "wta" else None, former=former)
    # 2) version tout-en-un (fichier unique, pour l'ouvrir sans serveur)
    (OUT / alone).write_text(page(site_data, facts, tour, circ, files=False), encoding="utf-8")
(SITE / ".nojekyll").write_text("")
# point 12 : plan du site (4 adresses, chacune avec sa version dans l'autre langue) + robots.txt qui le signale
_u = lambda l, f: f"https://{SITE_URL}/" + ("fr/" if l == "fr" else "") + f
_sm = ['<?xml version="1.0" encoding="UTF-8"?>',
       '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
for _g in SEO_GROUPS:                           # point 10 : pages joueurs et index (chacune avec sa version dans l'autre langue)
    for _l, _href in _g:
        _sm += [f"<url><loc>{_href}</loc>"] + [f'<xhtml:link rel="alternate" hreflang="{l2}" href="{h2}"/>' for l2, h2 in _g] + \
               [f'<xhtml:link rel="alternate" hreflang="x-default" href="{_g[0][1]}"/></url>']
for _f in ("", "wta.html"):
    for _l in ("en", "fr"):
        _sm += [f"<url><loc>{_u(_l, _f)}</loc><lastmod>{datetime.now(timezone.utc).date().isoformat()}</lastmod>",
                f'<xhtml:link rel="alternate" hreflang="en" href="{_u("en", _f)}"/>',
                f'<xhtml:link rel="alternate" hreflang="fr" href="{_u("fr", _f)}"/>',
                f'<xhtml:link rel="alternate" hreflang="x-default" href="{_u("en", _f)}"/></url>']
(SITE / "sitemap.xml").write_text("\n".join(_sm + ["</urlset>"]) + "\n")
(SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: https://{SITE_URL}/sitemap.xml\n")
# point 4f : ads.txt prêt ; on y mettra la ligne AdSense (google.com, pub-…, DIRECT, f08c47fec0942fa0) le jour où la pub est activée
(SITE / "ads.txt").write_text("# ads.txt - seeded-tennis.com\n# Aucune publicité pour l'instant : aucun vendeur autorisé.\n")
for f in ("favicon-32.png", "apple-touch-icon.png", "favicon.svg", "favicon-32-wta.png", "apple-touch-icon-wta.png"):       # icônes d'onglet / d'écran d'accueil
    shutil.copy(ROOT / "assets" / f, SITE / f)
print("Site écrit :", SITE / "index.html", "+", SITE / "wta.html", "| versions autonomes dans", OUT)
