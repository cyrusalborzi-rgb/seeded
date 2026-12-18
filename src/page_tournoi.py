"""
Page tournoi Seeded : composant JavaScript réutilisable (page seule OU intégré à la maquette).
  - onglet 1 : chances par tour / de titre
  - onglet 2 : tableau match par match + simulateur « What if / Et si ? »
Bilingue EN/FR. Les données viennent de tournoi.py (JSON).
"""
import json

CSS = r"""
.st-wrap h1{font-size:18px;margin:12px 0 2px}
.st-meta{color:#555;margin-bottom:8px;font-size:12px}
.st-share{font:inherit;font-size:12px;font-weight:bold;padding:4px 10px;margin:0 0 8px;border:1px solid #1d3557;background:#fff;color:#1d3557;cursor:pointer}
.st-note{background:#f4f4f4;border:1px solid #ddd;padding:6px 8px;margin:8px 0;font-size:12px;line-height:1.5}
.st-wrap input.st-q{font:inherit;padding:3px 6px;border:1px solid #bbb;margin:4px 0 6px;width:220px}
.st-wrap table{border-collapse:collapse;width:100%}
.st-wrap th{background:#e6e6e6;border:1px solid #ccc;padding:4px 5px;white-space:nowrap;user-select:none}
.st-wrap th.s{cursor:pointer} .st-wrap th.s:hover{background:#d6d6d6}
.st-wrap td{border:1px solid #ddd;padding:3px 5px;white-space:nowrap}
.st-wrap td.n{text-align:right;font-variant-numeric:tabular-nums} .st-wrap td.pl{font-weight:bold}
.st-wrap td.z{color:#aaa} .st-wrap td.up{color:#1a7f1a;font-weight:bold} .st-wrap td.down{color:#c0392b;font-weight:bold}
.st-wrap tr:nth-child(even) td{background-color:#fafafa}
.st-wrap tr.out td{color:#999;background:#f2f2f2!important;font-weight:normal} .st-wrap tr.out td.pl{text-decoration:line-through}
.st-wrap tr.wout td{color:#b07a2a;background:#fff8ec!important;font-weight:normal} .st-wrap tr.wout td.pl{text-decoration:line-through}
.st-wrap tr.pick td{background:#fff1d6!important}
.st-tabs{display:flex;align-items:center;flex-wrap:wrap;gap:6px;margin:10px 0 8px}
.st-tab{font:inherit;font-size:13px;padding:5px 14px;border:1px solid #1d3557;border-radius:14px;background:#fff;color:#1d3557;cursor:pointer}
.st-tab.on{background:#1d3557;color:#fff}
.st-howl{font-size:12px;color:#1d4f91;cursor:pointer;margin-left:4px} .st-howl:hover{text-decoration:underline}
.st-tabs .st-sp{flex:1} .st-tabs .st-share{margin:0}
.st-wrap td.ti{font-weight:bold} .st-wrap .fl{margin-right:5px}
.st-elim{margin:6px 0;font-size:12.5px} .st-elim a{cursor:pointer;color:#1d4f91}
@media (max-width:760px){.st-wrap .hm{display:none}}
.st-vbar{margin:4px 0 8px} .st-vb{font:inherit;font-size:12px;padding:3px 9px;border:1px solid #bbb;background:#f6f6f6;cursor:pointer;margin:0 3px 3px 0}
.st-vb.on{background:#d9e4f1;border-color:#1d3557;font-weight:bold}
.st-bwrap{overflow-x:auto;-webkit-overflow-scrolling:touch} .st-tw{overflow-x:auto;-webkit-overflow-scrolling:touch}
@media (max-width:760px){.st-wrap input.st-q{width:100%} .st-tab{padding:6px 10px;font-size:12px} .st-wrap td,.st-wrap th{padding:3px 4px;font-size:12px}
  .st-rd{width:172px} .st-sc{font-size:12px} .st-sc button{width:100%;margin-top:4px}} .st-bv{display:flex;gap:10px;min-width:max-content}
.st-rd{display:flex;flex-direction:column;width:230px}
.st-rh{background:#e6e6e6;border:1px solid #ccc;text-align:center;font-weight:bold;padding:3px;margin-bottom:6px}
.st-rb{display:flex;flex-direction:column;justify-content:space-around;flex:1;gap:6px}
.st-m{border:1px solid #bbb;background:#fff;font-size:12px}
.st-l{display:flex;justify-content:space-between;gap:6px;padding:2px 5px;border-bottom:1px solid #eee;white-space:nowrap;overflow:hidden}
.st-l:last-child{border-bottom:none} .st-l>span{overflow:hidden;text-overflow:ellipsis}
.st-l b{font-variant-numeric:tabular-nums;font-size:11px;flex-shrink:0}
.st-dur{color:#8a8a8a;font-weight:normal} .st-ct{color:#555}
.st-l.win{font-weight:bold;background:#e3f1d6} .st-l.lose{color:#999} .st-l.fav b{color:#1a7f1a}
.st-sd{color:#8a99ad;font-weight:normal;font-size:10px} .st-l.tbd{color:#555} .st-l i{color:#999;font-style:normal;font-size:11px}
.st-l.click{cursor:pointer} .st-l.click:hover{background:#fff1d6;outline:1px solid #f0b85a}
.st-l.pick{background:#ffd98f;font-weight:bold} .st-l.pick b{color:#7a4a00}
.st-l.beaten{color:#b9a27a;text-decoration:line-through}
.st-c{cursor:pointer;text-decoration:underline dotted #999;text-underline-offset:2px} .st-c:hover{background:#fff1d6}
.st-sc{display:none;background:#fff3df;border:1px solid #f0b85a;padding:7px 10px;margin:8px 0;font-size:12.5px;align-items:center;gap:8px;flex-wrap:wrap}
.st-sc.on{display:flex} .st-sc>b{color:#8a5300}
.st-chip{background:#fff;border:1px solid #f0b85a;padding:1px 4px 1px 8px;white-space:nowrap}
.st-chip span{cursor:pointer;color:#b05a00;font-weight:bold;padding:0 4px} .st-chip span:hover{color:#c0392b}
.st-sc .st-sp{flex:1}
.st-sc button{font:inherit;font-weight:bold;background:#1d3557;color:#fff;border:none;padding:4px 12px;cursor:pointer}
.st-nd{font-size:10.5px;margin-left:3px;font-weight:normal} .st-nd.up{color:#1a7f1a} .st-nd.down{color:#c0392b}
.st-plus{background:#9fd36b;color:#1d3557;font-weight:bold;padding:1px 6px;font-size:11px}
.st-how{font-size:12.5px;margin:6px 0 8px} .st-how b{color:#1d3557}
.dv-note{font-size:12px;color:#666;margin:2px 0 8px}
.dv-cols{display:flex;gap:8px;overflow-x:auto;padding-bottom:6px} .dv-c{display:flex;flex-direction:column;flex:0 0 186px;min-width:0}
.dv-h{background:#e6e6e6;border:1px solid #ccc;text-align:center;font-weight:bold;padding:3px;margin-bottom:6px;font-size:12px}
.dv-b{display:flex;flex-direction:column;justify-content:space-around;flex:1;gap:6px}
.dv-m{border:1px solid #c9d2de;background:#fff;font-size:12px} .dv-m.done{border-color:#bbb}
.dv-l{display:flex;justify-content:space-between;align-items:center;gap:6px;padding:3px 6px;border-bottom:1px solid #eee;white-space:nowrap}
.dv-l:last-of-type{border-bottom:none} .dv-n{overflow:hidden;text-overflow:ellipsis;min-width:0}
.dv-l.win{font-weight:bold} .dv-l.win .dv-n{color:#1d3557} .dv-l.lose{color:#888} .dv-l.tbd{color:#999;font-style:italic} .dv-l.bye{color:#aaa}
.dv-s{display:flex;gap:0;font-variant-numeric:tabular-nums;flex-shrink:0}
.dv-s i{font-style:normal;width:15px;text-align:center;color:#999;position:relative} .dv-s i.sw{color:#222;font-weight:bold} .dv-l.lose .dv-s i.sw{color:#555}
.dv-s sup{font-size:8px;position:absolute;left:11px;top:-1px;line-height:1} .dv-s em{font-style:normal;font-size:10.5px;color:#b07a2a;width:26px;text-align:right}
.dv-p{font-size:11px;color:#555} .dv-l.fav .dv-p{color:#1a7f1a}
.dv-f{font-size:10.5px;color:#8a8a8a;padding:2px 6px;border-top:1px solid #eee;background:#fafafa}
.dv-ch .dv-l.win{background:#e3f1d6} .dv-l.tbd .dv-n{font-size:11px}
.dv-rp{display:flex;gap:6px;overflow-x:auto;margin:0 0 8px;padding-bottom:2px}
.dv-r{font:inherit;font-size:12.5px;padding:5px 12px;border:1px solid #c9d2de;background:#fff;color:#1d3557;cursor:pointer;white-space:nowrap}
.dv-r small{display:block;font-size:10px;color:#8a99ad} .dv-r.on{background:#1d3557;color:#fff;border-color:#1d3557} .dv-r.on small{color:#c9d6e8}
.dv-list{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:8px} .dv-list .dv-m{font-size:13px} .dv-list .dv-l{padding:5px 8px}
.dv-list .dv-s i{width:19px} .dv-list .dv-s sup{left:14px} .dv-mob{display:none}
@media (max-width:760px){.dv-desk{display:none} .dv-mob{display:block} .dv-list{grid-template-columns:1fr}}
"""

JS = r"""
function SeededTournament(root, D, lang) {
  const TR = {
    en: {
      title: n => `${n} — title & round probabilities`,
      meta: (maj, st, sims) => `Updated ${maj} · ${st} · ${sims} simulated draws`,
      st0: 'before the first ball', stN: (n, r) => `${n} matches played (through ${r})`,
      tab0: 'Title odds', tab1: 'What if?', tab2: 'Draw', dSel: 'Round', dWin: s => `Winner of ${s}`, dTbd: 'to come', dToday: 'to play', dRet: 'ret.', dWo: 'w/o', dPlayed: n => `${n} played`, dNote: 'Seeded chances shown for matches still to play.',
      note0: '<b>Title</b> = chance to win the tournament. <b>Final</b>, <b>SF</b>, <b>QF</b> = chance to <b>reach</b> that round. Rating = current Seeded Rating /100 (10 points apart ≈ 70% chance to win). +/- = change since the previous update. Click a column to sort.',
      howl: 'How to read?', elim: n => `Knocked out (${n})`, elimH: 'Hide knocked-out players',
      search: 'Search a player…', player: 'Player', ctry: 'Ctry', rating: 'Rating', delta: '+/-', change: 'Change', court: 'Court time', courtTip: 'Total time on court in this tournament (retirements included)', durTip: 'Match length',
      col: {16: 'R16', 8: 'QF', 4: 'SF', 2: 'Final', 1: 'Title'},
      rnd: {2: 'Final', 4: 'Semis', 8: 'Quarters', 16: 'R16'}, rndN: k => `Round ${k}`, champ: 'Champion',
      vQF: 'Quarters → Final', vS: q => `Section ${q}`, vAll: 'Draw',
      how: '<b>What if?</b> Click a player to make him win his match: the whole tournament is replayed instantly. Click again to cancel.',
      how2: 'Played matches show the score and the match length · upcoming matches show each player\'s chance to win · undecided slots show the two most likely players (click a name to send him there).',
      scen: 'Your scenario:', reset: 'Back to reality', replayed: n => `${n} draws replayed`,
      reach: (k, left) => left === 1 ? 'wins the title' : left === 2 ? 'into the final' : left === 4 ? 'into the semis' : left === 8 ? 'into the quarters' : left === 16 ? 'into the last 16' : `into round ${k + 1}`,
      pick: 'your pick', tipWin: n => `Click: ${n} wins this match`, tipSend: n => `Click: send ${n} here`, tipUndo: 'Click to cancel',
      changeTip: 'Change in title chances vs reality, with your scenario'
    },
    fr: {
      title: n => `${n} — probabilités par tour et de titre`,
      meta: (maj, st, sims) => `Mis à jour le ${maj} · ${st} · ${sims} tableaux simulés`,
      st0: 'avant le premier match', stN: (n, r) => `${n} matchs joués (jusqu'au ${r})`,
      tab0: 'Chances de titre', tab1: 'Et si ?', tab2: 'Tableau', dSel: 'Tour', dWin: s => `Vainqueur ${s}`, dTbd: 'à venir', dToday: 'à jouer', dRet: 'ab.', dWo: 'forfait', dPlayed: n => `${n} joués`, dNote: 'Pour les matchs à jouer : chances de chaque joueur selon Seeded.',
      note0: '<b>Titre</b> = chance de gagner le tournoi. <b>Finale</b>, <b>1/2</b>, <b>1/4</b> = chance d\'<b>atteindre</b> ce tour. Note = Seeded Rating /100 actuel (10 points d\'écart ≈ 70 % de chances de gagner). +/- = évolution depuis la dernière mise à jour. Clique sur une colonne pour trier.',
      howl: 'Comment lire ?', elim: n => `Éliminés (${n})`, elimH: 'Masquer les éliminés',
      search: 'Chercher un joueur…', player: 'Joueur', ctry: 'Pays', rating: 'Note', delta: '+/-', change: 'Écart', court: 'Temps de jeu', courtTip: 'Temps total passé sur le court dans ce tournoi (abandons compris)', durTip: 'Durée du match',
      col: {16: '8es', 8: '1/4', 4: '1/2', 2: 'Finale', 1: 'Titre'},
      rnd: {2: 'Finale', 4: 'Demies', 8: 'Quarts', 16: '8es de finale'}, rndN: k => k === 1 ? '1er tour' : `${k}e tour`, champ: 'Vainqueur',
      vQF: 'Quarts → Finale', vS: q => `Partie ${q}`, vAll: 'Tableau',
      how: '<b>Et si ?</b> Clique sur un joueur pour le faire gagner son match : tout le tournoi est rejoué instantanément. Reclique pour annuler.',
      how2: 'Matchs joués : le score et la durée du match · matchs à venir : les chances de chaque joueur · cases pas encore connues : les deux joueurs les plus probables (clique sur un nom pour l\'y envoyer).',
      scen: 'Ton scénario :', reset: 'Revenir à la réalité', replayed: n => `${n} tableaux rejoués`,
      reach: (k, left) => left === 1 ? 'remporte le titre' : left === 2 ? 'en finale' : left === 4 ? 'en demies' : left === 8 ? 'en quarts' : left === 16 ? 'en 8es' : `au ${k + 1}e tour`,
      pick: 'ton choix', tipWin: n => `Clic : ${n} gagne ce match`, tipSend: n => `Clic : envoyer ${n} ici`, tipUndo: 'Clic pour annuler',
      changeTip: 'Écart de chances de titre avec la réalité, selon ton scénario'
    }
  };
  let L = lang || 'en'; const t = () => TR[L];
  if (window.SEEDED_TR) for (const l of ['en', 'fr']) for (const k in TR[l]) { const v = TR[l][k];      // wta.html : textes au féminin + WTA
    TR[l][k] = typeof v === 'function' ? (...a) => { const r = v(...a); return typeof r === 'string' ? window.SEEDED_TR[l](r) : r; } : typeof v === 'string' ? window.SEEDED_TR[l](v) : v; }
  const nf = (v, d = 1) => { const s = Number(v).toFixed(d); return L === 'fr' ? s.replace('.', ',') : s; };
  const pc = (v, d = 0) => nf(v, d) + (L === 'fr' ? ' %' : '%');
  const N = D.players.length, B = D.bracket, SIZE = B.length, NR = Math.round(Math.log2(SIZE));
  const name = i => i < 0 ? 'BYE' : D.players[i].name;
  const short = i => { if (i < 0) return 'BYE'; const w = D.players[i].name.split(' ');      // 8/12 : « N. Jarry » dans le tableau en arbre
    return w.length > 1 && !/^Qualifier/.test(D.players[i].name) ? w[0][0] + '. ' + w.slice(1).join(' ') : D.players[i].name; };
  const flag = i => i >= 0 && window.SEEDED_FLAG && D.players[i].iso ? window.SEEDED_FLAG(D.players[i].iso) : '';
  const tag = i => { const p = D.players[i]; const s = !p ? '' : p.seed ? `[${p.seed}]` : p.entry ? `(${p.entry})` : '';   // point 17 : tête de série / Q, WC…
    return s ? ` <small class="st-sd">${s}</small>` : ''; };
  const pos = new Int32Array(N); B.forEach((p, k) => { if (p >= 0) pos[p] = k; });
  const colLabel = k => (SIZE >> k) > 16 ? (L === 'fr' ? `${k + 1}e tour` : `R${k + 1}`) : (t().col[SIZE >> k] || ('R' + (k + 1)));   // point 17 : tableaux de 16 à 128
  const roundName = k => t().rnd[SIZE >> k] || t().rndN(k + 1);
  const reachTxt = k => t().reach(k, SIZE >> k);

  // probabilités de match (même formule que le modèle)
  function bo5(p) { let lo = 0, hi = 1, s; for (let k = 0; k < 40; k++) { s = (lo + hi) / 2; if (s * s * (3 - 2 * s) > p) hi = s; else lo = s; }
    s = (lo + hi) / 2; const q = 1 - s; return s ** 3 * (1 + 3 * q + 6 * q * q); }
  const P = new Float64Array(N * N);
  for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) {
    const p = 1 / (1 + Math.pow(10, (D.players[j].level - D.players[i].level) / 400 / Math.sqrt(1 + (D.players[i].u || 0) + (D.players[j].u || 0)))); P[i * N + j] = D.bo === 5 ? bo5(p) : p; }
  const K = new Int8Array(N * N).fill(-1), SCORE = {}, LOST = new Uint8Array(N), RW = new Int8Array(N);
  const dur = m => m ? Math.floor(m / 60) + 'h' + String(m % 60).padStart(2, '0') : '';
  D.played.forEach(([w, l, sc, mn]) => { K[w * N + l] = 1; K[l * N + w] = 0; SCORE[Math.min(w, l) + '-' + Math.max(w, l)] = [w, sc, mn]; LOST[l] = 1; RW[w]++; });

  // scénario : FW[i] = nb de victoires imposées au joueur i
  let FW = new Int8Array(N);
  const picks = () => [...Array(N).keys()].filter(i => FW[i] > RW[i]);
  const meet = (i, j) => 31 - Math.clz32(pos[i] ^ pos[j]);   // tour où i et j se croiseraient

  function simulate(nSims) {
    const cnt = Array.from({length: NR + 1}, () => new Float64Array(N));
    let seed = 12345; const rnd = () => { seed = seed + 0x6D2B79F5 | 0; let x = Math.imul(seed ^ seed >>> 15, 1 | seed);
      x = x + Math.imul(x ^ x >>> 7, 61 | x) ^ x; return ((x ^ x >>> 14) >>> 0) / 4294967296; };
    const field = new Int32Array(SIZE);
    for (let s = 0; s < nSims; s++) {
      for (let k = 0; k < SIZE; k++) field[k] = B[k];
      let len = SIZE;
      for (let r = 0; r < NR; r++) {
        for (let m = 0; m < len / 2; m++) {
          const a = field[2 * m], b = field[2 * m + 1]; let w;
          if (a < 0) w = b; else if (b < 0) w = a;
          else { const k = K[a * N + b];
            if (k >= 0) w = k ? a : b; else if (FW[a] > r) w = a; else if (FW[b] > r) w = b;
            else w = rnd() < P[a * N + b] ? a : b; }
          field[m] = w; if (w >= 0) cnt[r + 1][w]++;
        }
        len /= 2;
      }
    }
    const reach = cnt.map(c => Array.from(c, v => 100 * v / nSims)); reach[0] = Array(N).fill(100); return reach;
  }
  const BASE = Array.from({length: NR + 1}, (_, k) => D.players.map(p => p.reach[k]));
  let CUR = BASE;

  function setWins(i, wins) {
    if (LOST[i] && wins > 0) return;
    FW[i] = wins <= RW[i] ? 0 : wins;
    if (FW[i] > 0) for (let j = 0; j < N; j++) {       // un seul joueur sort de chaque branche
      if (j === i || FW[j] === 0) continue;
      const m = meet(i, j); if (FW[i] > m) { FW[j] = Math.min(FW[j], m); if (FW[j] <= RW[j]) FW[j] = 0; }
    }
    CUR = picks().length ? simulate(D.wi_sims) : BASE; render();
  }
  function toggle(i, wins) { setWins(i, FW[i] >= wins ? wins - 1 : wins); }   // reclic = annuler

  // ---------------------------------------------------------------- rendu
  root.innerHTML = `<div class="st-wrap">
    <div data-r="head"></div><h1 data-r="title"></h1><div class="st-meta" data-r="meta"></div>
    <div class="st-sc" data-r="sc"></div>
    <div class="st-tabs"><button class="st-tab on" data-tab="0"></button><button class="st-tab" data-tab="2"></button><button class="st-tab" data-tab="1"></button><a class="st-howl" data-r="howl" data-howl="1"></a>
      <span class="st-sp"></span><button class="st-share" data-r="share" data-tshare="1" style="display:none"></button></div>
    <div class="st-note" data-r="note0" style="display:none"></div>
    <div data-r="p0"><input class="st-q" data-r="q"><div class="st-tw"><table data-r="t"></table></div><div class="st-elim" data-r="elim"></div></div>
    <div data-r="p1" style="display:none"><div class="st-how" data-r="how"></div>
      <div class="st-vbar" data-r="vbar"></div><div class="st-bwrap" data-r="bwrap"></div></div>
    <div data-r="p2" style="display:none"><div data-r="dv"></div></div></div>`;
  const R = k => root.querySelector(`[data-r="${k}"]`);
  let tab = 0, view = 0, rsel = null, sortCol = NR, sortDir = -1, help = false, showOut = false;

  function header() {
    R('title').textContent = t().title(D.meta.nom_l?.[L] || D.meta.nom);
    const st = D.meta.n_played ? t().stN(D.meta.n_played, colLabelForRound(D.meta.last_round)) : t().st0;
    const maj = new Date(D.meta.maj_iso).toLocaleString(L === 'fr' ? 'fr-FR' : 'en-GB', {day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit'});
    R('meta').textContent = t().meta(maj, st, D.meta.sims.toLocaleString(L === 'fr' ? 'fr-FR' : 'en'));
    // 8/12 : sur le site, l'en-tête du tournoi est un encadré (window.SEEDED_HEAD : nom, catégorie, surface, avancement, Notre favori)
    const hd = window.SEEDED_HEAD ? window.SEEDED_HEAD(D, st, L) : '';
    R('head').innerHTML = hd || ''; R('title').style.display = R('meta').style.display = hd ? 'none' : '';
    root.querySelectorAll('.st-tab').forEach(b => { const i = +b.dataset.tab; b.textContent = [t().tab0, t().tab1, t().tab2][i]; b.classList.toggle('on', i === tab); });
    R('howl').textContent = (help ? '▾ ' : 'ⓘ ') + t().howl; R('howl').style.display = tab === 2 ? 'none' : '';
    R('note0').innerHTML = tab ? t().how2 : t().note0; R('note0').style.display = help && tab < 2 ? '' : 'none';
    R('q').placeholder = t().search; R('q').style.display = N > 32 ? '' : 'none'; R('how').innerHTML = t().how;
    R('p0').style.display = tab === 0 ? '' : 'none'; R('p1').style.display = tab === 1 ? '' : 'none'; R('p2').style.display = tab === 2 ? '' : 'none';
    if (window.SEEDED_SHARE) { R('share').style.display = ''; R('share').textContent = window.SEEDED_SHL ? window.SEEDED_SHL() : 'Share'; }
  }
  function shareData() {          // point 15 : visuel « chances de titre » (top 8, scénario « Et si ? » compris)
    const top = [...Array(N).keys()].filter(i => !LOST[i] && CUR[NR][i] > 0).sort((a, b) => CUR[NR][b] - CUR[NR][a]).slice(0, 8);
    return {slug: (D.meta.nom || '').toLowerCase().replace(/[^a-z0-9]+/g, '-'), name: D.meta.nom_l?.[L] || D.meta.nom, scen: picks().length > 0,
            state: D.meta.n_played ? t().stN(D.meta.n_played, colLabelForRound(D.meta.last_round)) : t().st0, rows: top.map(i => [name(i), CUR[NR][i]])};
  }
  function colLabelForRound(r) {   // "R32" (tour joué) -> libellé du tour
    const left = {R128: 128, R64: 64, R32: 32, R16: 16, QF: 8, SF: 4, F: 2}[r] || 0, k = Math.round(Math.log2(SIZE / left)) + 1;
    if (left > 16) return L === 'fr' ? (k === 1 ? '1er tour' : `${k}e tour`) : `round ${k}`;
    return L === 'fr' ? ({16: '8es', 8: 'quarts', 4: 'demies', 2: 'la finale'}[left] || r)
                      : ({16: 'R16', 8: 'QF', 4: 'SF', 2: 'final'}[left] || r);
  }
  function scenario() {
    const P_ = picks(), sc = R('sc');
    sc.classList.toggle('on', P_.length > 0);
    if (!P_.length) { sc.innerHTML = ''; return; }
    sc.innerHTML = `<b>🔮 ${t().scen}</b>` + P_.map(i => `<span class="st-chip">${name(i)} ${reachTxt(FW[i])}<span data-undo="${i}" title="${t().tipUndo}">×</span></span>`).join('') +
      `<span class="st-sp"></span><span class="st-meta" style="margin:0">${t().replayed(D.wi_sims.toLocaleString(L === 'fr' ? 'fr-FR' : 'en'))}</span><button data-reset="1">${t().reset}</button>`;
  }
  function isOutWhatIf(j) { for (let i = 0; i < N; i++) if (i !== j && FW[i] > 0 && FW[i] > meet(i, j)) return true; return false; }

  function odds() {
    const what = picks().length > 0, q = (R('q').value || '').toLowerCase();
    const rows = D.players.map((p, i) => ({i, p, r: CUR.map(x => x[i]), out: !!LOST[i], wout: what && !LOST[i] && isOutWhatIf(i)}));
    rows.sort((a, b) => (a.out - b.out) || (a.wout - b.wout) || sortDir * (a.r[sortCol] - b.r[sortCol]) || (b.p.level - a.p.level));
    const cols = []; for (let k = NR; k >= 1; k--) if ((SIZE >> k) <= 8) cols.push(k);      // 8/12 : Titre, Finale, 1/2, 1/4 (le titre en premier)
    const cx = k => (k === NR ? ' ti' : '') + ((SIZE >> k) >= 8 ? ' hm' : '');
    const noteDelta = p => { if (p.note0 == null || p.note == null) return ''; const d = p.note - p.note0;
      return Math.abs(d) < 0.1 ? '' : `<span class="st-nd ${d > 0 ? 'up' : 'down'}">${d > 0 ? '+' : ''}${nf(d)}</span>`; };
    const cell = (v, x = '') => v <= 0 ? `<td class="n z${x}">–</td>` : v >= 99.95 ? `<td class="n${x}" style="background:#cfe8b5">100</td>` :
      `<td class="n${x}" style="background:rgba(70,140,40,${(Math.pow(v / 100, .6) * .55).toFixed(3)})">${v >= .1 ? nf(v) : '&lt;' + nf(.1)}</td>`;
    const showCourt = D.players.some(p => p.court);
    let h = `<tr><th>#</th><th style="text-align:left">${t().player}</th>` +
      cols.map(k => `<th class="s${cx(k).replace(' ti', '')}" data-sort="${k}">${colLabel(k)}${sortCol === k ? (sortDir < 0 ? ' ▼' : ' ▲') : ''}</th>`).join('') +
      `<th class="hm">${t().rating}</th><th class="hm"${what ? ` title="${t().changeTip}"` : ''}>${what ? t().change : t().delta}</th>` +
      (showCourt ? `<th class="hm" title="${t().courtTip}">${t().court}</th>` : '') + '</tr>';
    let n = 0;
    const nOut = rows.filter(o => o.out).length;
    R('elim').innerHTML = nOut ? `<a data-elim="1">${showOut ? '▾ ' + t().elimH : '▸ ' + t().elim(nOut)}</a>` : '';
    h += rows.filter(o => o.p.name.toLowerCase().includes(q) && (showOut || !o.out || q)).map(o => {
      n++; const d = what ? o.r[NR] - BASE[NR][o.i] : o.p.delta;
      const dc = (d == null || o.out || Math.abs(d) < .1) ? `<td class="n z hm">${o.out || d == null ? '–' : '='}</td>` :
        `<td class="n hm ${d > 0 ? 'up' : 'down'}">${d > 0 ? '+' : ''}${nf(d)}</td>`;
      const cls = o.out ? 'out' : o.wout ? 'wout' : FW[o.i] > RW[o.i] ? 'pick' : '';
      const pl = window.SEEDED_PLINK ? window.SEEDED_PLINK(o.p.name) : o.p.name;
      return `<tr class="${cls}"><td class="n">${n}</td><td class="pl" style="white-space:normal">${/class="fl/.test(pl) ? '' : flag(o.i)}${pl}${tag(o.i)}${FW[o.i] > RW[o.i] ? ' 🔮' : ''}</td>` +
        cols.map(k => o.out ? `<td class="n z${cx(k)}">–</td>` : cell(o.r[k], cx(k))).join('') +
        `<td class="n hm">${nf(o.p.note ?? (o.p.level - 1000) / 15)}${noteDelta(o.p)}</td>` + dc +
        (showCourt ? `<td class="n st-ct hm">${dur(o.p.court) || '–'}</td>` : '') + '</tr>';
    }).join('');
    R('t').innerHTML = h;
  }

  const reach = (i, k) => i < 0 ? 0 : CUR[k][i];
  function side(players, k) {
    const ranked = players.filter(p => p >= 0).sort((a, b) => reach(b, k) - reach(a, k));
    if (!ranked.length) return {t: 'bye'};
    if (reach(ranked[0], k) >= 99.95) return {t: 'known', p: ranked[0]};
    return {t: 'open', c: ranked.slice(0, 2).filter(p => reach(p, k) >= .05)};
  }
  const ln = (i, right, cls, wins, tip) =>
    `<div class="st-l ${cls}"${wins ? ` data-win="${i},${wins}" title="${tip}"` : ''}><span>${flag(i)}${short(i)}${i >= 0 ? tag(i) : ''}</span><b>${right}</b></div>`;
  function box(k, j) {
    const span = 2 ** (k + 1), lo = j * span;
    const sa = side(B.slice(lo, lo + span / 2), k), sb = side(B.slice(lo + span / 2, lo + span), k), out = [];
    if (sa.t === 'known' && sb.t === 'known') {
      const a = sa.p, b = sb.p, res = SCORE[Math.min(a, b) + '-' + Math.max(a, b)];
      if (res) { const [w, sc, mn] = res, d = mn ? `<span class="st-dur" title="${t().durTip}">⏱ ${dur(mn)}</span>` : '';
        out.push(ln(a, w === a ? sc : d, w === a ? 'win' : 'lose'), ln(b, w === b ? sc : d, w === b ? 'win' : 'lose')); }
      else {
        const pa = reach(a, k + 1), ka = FW[a] > k, kb = FW[b] > k;
        [[a, pa, ka, kb], [b, 100 - pa, kb, ka]].forEach(([p, v, mine, other]) =>
          out.push(ln(p, mine ? '🔮 ' + t().pick : other ? '' : pc(v), 'click ' + (mine ? 'pick' : other ? 'beaten' : v >= 50 ? 'fav' : ''),
                      k + 1, mine ? t().tipUndo : t().tipWin(name(p)))));
      }
    } else {
      [sa, sb].forEach(s => {
        if (s.t === 'known') { const mine = FW[s.p] > k;
          out.push(ln(s.p, mine ? '🔮 ' + t().pick : '', 'click ' + (mine ? 'pick' : ''), k + 1, mine ? t().tipUndo : t().tipWin(name(s.p)))); }
        else if (s.t === 'bye') out.push('<div class="st-l lose"><span>BYE</span><b></b></div>');
        else if (!s.c.length) out.push('<div class="st-l tbd"><span>?</span><b></b></div>');
        else { const [c1, c2] = s.c;
          out.push(`<div class="st-l tbd"><span><span class="st-c" data-win="${c1},${k}" title="${t().tipSend(name(c1))}">${short(c1)}</span> ${pc(reach(c1, k))}` +
            (c2 !== undefined ? ` <i><span class="st-c" data-win="${c2},${k}" title="${t().tipSend(name(c2))}">${short(c2)}</span> ${pc(reach(c2, k))}</i>` : '') + '</span><b></b></div>'); }
      });
    }
    return `<div class="st-m">${out.join('')}</div>`;
  }
  const column = (k, j0, j1) => { let s = ''; for (let j = j0; j < j1; j++) s += box(k, j);
    return `<div class="st-rd"><div class="st-rh">${roundName(k)}</div><div class="st-rb">${s}</div></div>`; };
  function champion() {
    const ranked = [...Array(N).keys()].sort((a, b) => reach(b, NR) - reach(a, NR)).slice(0, 3);
    const inner = reach(ranked[0], NR) >= 99.95 ? ln(ranked[0], '🏆', 'win') : ranked.map(p => ln(p, pc(reach(p, NR)), 'tbd')).join('');
    return `<div class="st-rd"><div class="st-rh">${t().champ}</div><div class="st-rb"><div class="st-m">${inner}</div></div></div>`;
  }
  function views() {
    if (SIZE < 16) return [[t().vAll, () => { let s = ''; for (let k = 0; k < NR; k++) s += column(k, 0, SIZE >> (k + 1)); return s + champion(); }]];
    const quarter = SIZE / 4, lastK = NR - 3, v = [[t().vQF, () => { let s = ''; for (let k = lastK; k < NR; k++) s += column(k, 0, SIZE >> (k + 1)); return s + champion(); }]];
    for (let q = 0; q < 4; q++) v.push([t().vS(q + 1), () => { let s = '';
      for (let k = 0; k <= lastK; k++) s += column(k, q * (quarter >> (k + 1)), (q + 1) * (quarter >> (k + 1))); return s; }]);
    return v;
  }
  function bracket() {
    const V = views();
    R('vbar').innerHTML = V.map((v, i) => `<button class="st-vb${i === view ? ' on' : ''}" data-view="${i}">${v[0]}</button>`).join('');
    R('bwrap').innerHTML = `<div class="st-bv">${V[view][1]()}</div>`;
  }
  // 18/12 (point 12, demande de Cyrus) : onglet « Tableau » = le vrai tableau, scores des matchs joués,
  // chances Seeded pour les matchs à jouer ; « Et si ? » reste à part (onglet 2).
  const MOCK = 'A';                          // 18/12 : Cyrus a choisi la version A (tableau en colonnes sur ordi)
  const REAL = (() => {                       // qui occupe chaque case, d'après les seuls résultats réels (null = pas encore connu)
    const out = [Array.from(B)];
    for (let k = 0; k < NR; k++) { const prev = out[k], nx = [];
      for (let m = 0; m < prev.length / 2; m++) { const a = prev[2 * m], b = prev[2 * m + 1];
        nx.push(a === null || b === null ? (a === -1 ? b : b === -1 ? a : null) : a < 0 && b < 0 ? -1 : a < 0 ? b : b < 0 ? a
          : K[a * N + b] === 1 ? a : K[a * N + b] === 0 ? b : null); }
      out.push(nx); }
    return out; })();
  function setsOf(sc) {                       // « 6-7(3) 6-2 7-6(4) » → [[w, l, tb], …] du point de vue du vainqueur
    const toks = String(sc || '').trim().split(/\s+/), sets = []; let ret = false, wo = false;
    toks.forEach(x => { const m = /^(\d+)-(\d+)(?:\((\d+)\))?$/.exec(x); if (m) sets.push([+m[1], +m[2], m[3]]);
      else if (/RET|ab/i.test(x)) ret = true; else if (/W\/?O|DEF/i.test(x)) wo = true; });
    return {sets, ret, wo}; }
  const dfm = d => d ? new Date(d + 'T12:00:00').toLocaleDateString(L === 'fr' ? 'fr-FR' : 'en-GB', {day: 'numeric', month: 'short'}) : '';
  const DAY = {}; D.played.forEach(([w, l, sc, mn, day]) => { DAY[Math.min(w, l) + '-' + Math.max(w, l)] = day; });
  function realMatch(k, j) {                  // case j du tour k
    const a = REAL[k][2 * j], b = REAL[k][2 * j + 1];
    const key = a >= 0 && b >= 0 ? Math.min(a, b) + '-' + Math.max(a, b) : null, res = key ? SCORE[key] : null;
    return {a, b, res, day: key ? DAY[key] : null, k, j}; }
  const prevNames = (k, j) => k === 0 ? '' : [REAL[k - 1][2 * j], REAL[k - 1][2 * j + 1]].filter(x => x !== null && x >= 0).map(short).join(' / ');
  function dLine(m, side) {
    const p = side ? m.b : m.a, other = side ? m.a : m.b;
    if (p === -1) return `<div class="dv-l bye"><span class="dv-n">BYE</span></div>`;
    if (p === null) { const k = m.k, jj = 2 * m.j + side, pn = k ? [REAL[k - 1][2 * jj], REAL[k - 1][2 * jj + 1]].filter(x => x !== null && x >= 0).map(short).join(' / ') : '';
      return `<div class="dv-l tbd"><span class="dv-n">${pn || '?'}</span></div>`; }
    let right = '', cls = '';
    if (m.res) { const [w, sc] = m.res, S = setsOf(sc), won = w === p; cls = won ? 'win' : 'lose';
      // 18/12 (Cyrus : « décalage des scores ») : chaque set a une case de largeur fixe (le tie-break en exposant ne pousse plus
      // les autres sets) ; « ab. » / « forfait » a sa propre case, vide sur la ligne du vainqueur, pour que les sets restent en face
      right = S.sets.map(([a, b, tb]) => { const g = won ? a : b, lostSet = won ? a < b : b < a;
        return `<i class="${lostSet ? '' : 'sw'}">${g}${tb && lostSet ? `<sup>${tb}</sup>` : ''}</i>`; }).join('') +
        (S.ret || S.wo ? `<em>${won ? '' : S.ret ? t().dRet : t().dWo}</em>` : ''); }
    else if (other !== null && other >= 0) { const v = 100 * P[p * N + other]; cls = v >= 50 ? 'fav' : '';
      right = `<b class="dv-p">${pc(v)}</b>`; }
    return `<div class="dv-l ${cls}"><span class="dv-n">${flag(p)}${short(p)}${tag(p)}</span><span class="dv-s">${right}</span></div>`;
  }
  function dBox(m, foot) {
    const f = !foot ? '' : m.res ? [m.res[2] ? dur(m.res[2]) : '', dfm(m.day)].filter(Boolean).join(' · ')
      : (m.a !== null && m.a >= 0 && m.b !== null && m.b >= 0) ? t().dToday : t().dTbd;
    return `<div class="dv-m${m.res ? ' done' : ''}">${dLine(m, 0)}${dLine(m, 1)}${foot ? `<div class="dv-f">${f}</div>` : ''}</div>`; }
  function curK() {                           // tour en cours : le premier qui a un match connu pas encore joué
    for (let k = 0; k < NR; k++) for (let j = 0; j < SIZE >> (k + 1); j++) { const m = realMatch(k, j);
      if (m.a !== null && m.b !== null && m.a >= 0 && m.b >= 0 && !m.res) return k; }
    for (let k = NR - 1; k >= 0; k--) if (realMatch(k, 0).res || REAL[k + 1].some(x => x !== null && x >= 0)) return k;
    return 0; }
  function drawView() {
    if (rsel === null) rsel = curK();
    const rounds = [...Array(NR).keys()];
    const pills = `<div class="dv-rp">` + rounds.map(k => { const n = SIZE >> (k + 1), done = [...Array(n).keys()].filter(j => realMatch(k, j).res).length;
      return `<button class="dv-r${k === rsel ? ' on' : ''}" data-rsel="${k}">${roundName(k)}<small>${done}/${n}</small></button>`; }).join('') + `</div>`;
    const list = `<div class="dv-list">` + [...Array(SIZE >> (rsel + 1)).keys()].map(j => dBox(realMatch(rsel, j), true)).join('') + `</div>`;
    let cols = '';
    if (MOCK === 'A') {
      const champ = REAL[NR][0];
      cols = `<div class="dv-cols">` + rounds.map(k => `<div class="dv-c"><div class="dv-h">${roundName(k)}</div><div class="dv-b">` +
        [...Array(SIZE >> (k + 1)).keys()].map(j => dBox(realMatch(k, j), false)).join('') + `</div></div>`).join('') +
        `<div class="dv-c dv-ch"><div class="dv-h">${t().champ}</div><div class="dv-b"><div class="dv-m">${champ !== null && champ >= 0
          ? `<div class="dv-l win"><span class="dv-n">${flag(champ)}${short(champ)}</span><span class="dv-s">🏆</span></div>` : `<div class="dv-l tbd"><span class="dv-n">?</span></div>`}</div></div></div></div>`;
    }
    R('dv').innerHTML = `<div class="dv-note">${t().dNote}</div>` + (MOCK === 'A' ? `<div class="dv-desk">${cols}</div><div class="dv-mob">${pills}${list}</div>` : pills + list);
  }
  function render() { header(); scenario(); odds(); bracket(); drawView(); }

  // ------------------------------------------------------------ interactions
  // 9/12 (bug signalé par Cyrus : « Éliminés » sur Trnava ouvrait Copenhague) : le tableau est remonté dans le même cadre à
  // chaque changement de tournoi ; l'écouteur du tableau précédent restait branché et répondait au clic avec SES données
  // → un seul écouteur par cadre, celui du tableau affiché.
  if (root._stClick) root.removeEventListener('click', root._stClick);
  root.addEventListener('click', root._stClick = e => {
    const el = e.target.closest('[data-win],[data-undo],[data-reset],[data-tab],[data-view],[data-sort],[data-tshare],[data-howl],[data-elim],[data-rsel]');
    if (!el || !root.contains(el)) return;
    if (el.dataset.tshare) { window.SEEDED_SHARE(shareData()); return; }
    if (el.dataset.howl) { help = !help; header(); return; }
    if (el.dataset.elim) { showOut = !showOut; odds(); return; }
    if (el.dataset.rsel) { rsel = +el.dataset.rsel; drawView(); return; }
    if (el.dataset.win) { const [i, w] = el.dataset.win.split(',').map(Number); toggle(i, w); }
    else if (el.dataset.undo) setWins(+el.dataset.undo, 0);
    else if (el.dataset.reset) { FW = new Int8Array(N); CUR = BASE; render(); }
    else if (el.dataset.tab) { tab = +el.dataset.tab; render(); }
    else if (el.dataset.view) { view = +el.dataset.view; bracket(); }
    else if (el.dataset.sort) { const k = +el.dataset.sort; if (sortCol === k) sortDir = -sortDir; else { sortCol = k; sortDir = -1; } odds(); }
  });
  R('q').addEventListener('input', odds);
  render();
  return { setLang(l) { L = l; render(); } };
}
"""

PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__ – title odds | Seeded</title>
__FAV__
<style>
*{box-sizing:border-box}
body{font-family:Verdana,Arial,sans-serif;font-size:13px;color:#222;background:#fff;margin:0}
.top{background:#1d3557;color:#fff;padding:6px 10px;font-weight:bold;display:flex;gap:8px}
.top span{font-weight:normal;color:#c9d6e8} .top .tlogo{font-weight:bold;color:#fff;display:inline-flex;align-items:center;gap:6px} .tlogo svg{width:18px;height:18px} .top .sp{flex:1} .top a{color:#9fb3cc;cursor:pointer;font-weight:normal;font-size:11px} .top a.on{color:#fff;font-weight:bold}
.wrap{max-width:1320px;margin:0 auto;padding:10px}
.foot{color:#777;font-size:11px;margin:12px 0}
__CSS__
</style></head><body>
<div class="top"><span class="tlogo">__LOGO__SEEDED</span><span>tennis draw probabilities</span><span class="sp"></span><a data-l="en" class="on">EN</a><a data-l="fr">FR</a></div>
<div class="wrap"><div id="app"></div>
<div class="foot">Model: Seeded Rating (surface Elo blended with point-by-point dominance over the last 12 months; ATP, Challenger &amp; qualifying matches), Monte Carlo draw simulation.
<a href="https://tennismylife.org" target="_blank" rel="noopener">Tennis data provided by TennisMyLife</a>. Not betting advice.</div></div>
<script>
__JS__
const app = SeededTournament(document.getElementById('app'), __DATA__, 'en');
document.querySelectorAll('[data-l]').forEach(a => a.onclick = () => {
  document.querySelectorAll('[data-l]').forEach(x => x.classList.toggle('on', x === a)); app.setLang(a.dataset.l); });
</script></body></html>"""


def build_page(data, title):
    import logo
    return (PAGE.replace("__FAV__", logo.favicon_links(False)).replace("__LOGO__", logo.icon(bg=None))
                .replace("__CSS__", CSS).replace("__JS__", JS)
                .replace("__DATA__", json.dumps(data)).replace("__TITLE__", title))
