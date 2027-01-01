"""Contenu de la page Méthodologie (EN + FR), intégré à la maquette par maquette.py."""

CSS = r"""
.mt{max-width:900px;line-height:1.6}
.mt h2{font-size:15px;margin:22px 0 6px;padding:5px 8px}
.mt p{margin:6px 0} .mt ul{margin:6px 0 6px 18px;padding:0} .mt li{margin:3px 0}
.mt .lead{font-size:14px;color:#333;margin:6px 0 10px}
.flow{display:flex;align-items:stretch;gap:0;margin:12px 0}
.flow .st{flex:1;border:1px solid #1d3557;background:#f3f6fa;padding:8px;font-size:12px;text-align:center}
.flow .st b{display:block;color:#1d3557;font-size:13px;margin-bottom:3px}
.flow .ar{display:flex;align-items:center;padding:0 6px;color:#1d3557;font-weight:bold;font-size:18px}
.mt table{width:auto;min-width:420px} .mt .faq b{display:block;margin-top:8px;color:#1d3557}
.mt td{white-space:normal;vertical-align:top} .mt .ver td:first-child{font-weight:bold;white-space:nowrap}
.kpi{display:flex;gap:10px;margin:8px 0} .kpi div{border:1px solid #ccc;padding:8px 12px;background:#fbfcfe;flex:1}
.kpi b{display:block;font-size:20px;color:#1d3557}
@media (max-width:760px){.flow{flex-direction:column} .flow .ar{justify-content:center;transform:rotate(90deg);padding:2px 0} .kpi{flex-direction:column}}
"""
import seeded_model as _sm0
if _sm0.UNC_ON:      # v0.59 (en plus) : sur téléphone, tableaux ✅/❌ et versions à la largeur de l'écran, 1re colonne qui passe à la ligne
    CSS += "\n@media (max-width:600px){.mt table.ver{min-width:0;width:100%} .mt .ver td:first-child{white-space:normal;min-width:6.5em}}\n"

EN = r"""
<h1>Methodology — how Seeded works</h1>
<p class="lead">Seeded estimates the <b>real level</b> of every ATP player, then <b>simulates tournaments</b> thousands of times
to turn that level into probabilities. Every number on the site is measured and checked against what really happened.</p>
<div class="flow">
  <div class="st"><b>1 · Matches</b>{n_matches_en} ATP, Challenger &amp; qualifying matches since 1995</div><div class="ar">→</div>
  <div class="st"><b>2 · Seeded Rating</b>each player's real level, out of 100, by surface</div><div class="ar">→</div>
  <div class="st"><b>3 · Simulation</b>the draw is played 50,000 times</div><div class="ar">→</div>
  <div class="st"><b>4 · Probabilities</b>chance to reach each round and win the title</div>
</div>

<h2>1. The data</h2>
<ul><li>Every ATP main-tour, Challenger and qualifying match since 1995: score, surface, and points won on serve and return.</li>
<li>Walkovers are left out (the match was never played). Retirements count for half in the rating, with the score played before the retirement (since v0.44, see Retirements below); they are never used to measure the model's accuracy.</li>
<li>Match length is shown as raw information (time on court in a tournament, length of each match, average length over 12 months). It is <b>not</b> used by the model: see Fatigue below. Obviously wrong durations in the source are left out.</li>
<li>Source: TennisMyLife (<a href="https://tennismylife.org" target="_blank" rel="noopener">Tennis data provided by TennisMyLife</a>). Full refresh every night, plus a check of ongoing tournaments every 30 minutes.</li></ul>

<h2>2. The Seeded Rating</h2>
<ul>
<li><b>Dominance, match by match.</b> We measure the share of points each player won (games won when point stats are missing).</li>
<li><b>Compared with the opponent's level.</b> Winning 45% of points against the world #1 is an excellent performance; winning 55% against the world #300 is ordinary. Each match gets a performance rating.</li>
<li><b>Last 12 months, recent matches first.</b> A player's rating is the weighted average of his performances over the last 12 months (up to 30 matches). A match from 4 months ago counts half as much as yesterday's.</li>
<li><b>Blended with a surface Elo</b> (70% Elo, 30% dominance): this mix predicts results best in our tests.</li>
<li><b>Clear wins count more in the Elo</b> (since v0.52). The more of the points the winner took, the more his Elo moves, unless he was already a big favourite: crushing a much weaker player teaches us little.</li>
<li><b>By surface.</b> Hard, clay and grass ratings give double weight to matches on that surface. <b>Indoor</b> (hard courts under a roof: Paris, Vienna, Basel, the ATP Finals…) is a fourth rating: half the hard-court rating, half a rating built only from indoor matches. Indoor matches still count in the hard-court rating. The WTA data does not say which events are played indoors, so we use a list of known indoor events.</li>
<li><b>Comebacks.</b> After 90+ days without a match, a player's rating adapts 1.5× faster for his next 10 matches.</li>
<li><b>Status.</b> <i>Reliable</i>: 15+ matches in the last 12 months (ranked) · <i>Provisional</i>: 5–14 matches (shown apart) · not rated below 5 · an <i>inactive</i> badge after 90 days without a match.</li>
</ul>
<p><b>Reading the scale:</b> the gap between two ratings gives the chance to win a best-of-3 match.</p>
<div class="boxin" style="max-width:640px"><svg class="curve" width="100%" viewBox="0 0 620 230"></svg></div>

<h2>3. The draw simulation</h2>
<ul><li><b>Every draw, automatically:</b> each A_T_P and WTA draw (and the A_T_P Challengers) is picked up as soon as it is made, with seeds, qualifiers, wild cards and byes, then followed every night until the final (from mid-January 2027, up to three times a day, so that withdrawals and replacements show up the same day more often). A qualifying spot not filled yet counts as a typical qualifier of that level of tournament.</li>
<li>Each match probability comes from the two players' ratings on the tournament's surface, adjusted for best-of-5 at Grand Slams.</li>
<li><b>Matches to play</b> (Matches page, together with the day's finished matches on the "Today" page): every match of these draws whose two players are known and that has not been played yet, with the same probability. The start time and the bookmakers' figure are added when we have them (main tour only), for information. No time means the day is not confirmed yet.</li>
<li>The whole draw is played <b>50,000 times</b>. A player's chance to reach a round is the share of simulations where he gets there.</li>
<li>Matches already played are locked in, and the odds are updated as soon as a new result reaches our source (checked every 30 minutes).</li>
<li><b>What if?</b> Your picks are locked in too, and 20,000 draws are replayed instantly in your browser.</li>
<li><b>“Our favourite”</b> (since v0.54), one per tournament, the same on the Draws page, in the Calendar and in the Archives: (1) the best Seeded player in the draw, named as soon as the draw is complete (qualifiers placed), and at the latest when the tournament starts, then frozen; (2) if he withdraws before the tournament starts, he is replaced by the best player among those who have not played yet, with the ratings from the start of the tournament, then frozen too; (3) a favourite who withdraws or retires once the tournament has started (even before his own first match) is not counted (neither ✓ nor ✗). The ✗ shows as soon as our favourite is beaten, without waiting for the final. The title chances in the draw keep moving after every match.</li></ul>

<h2>4. Match context: what we tested</h2>
<p>Beyond level, we tested whether the context of a match improves predictions (tuned on 2019–2022, checked on 2023–2026):</p>
<table class="ver">
<tr><td>✅ Rhythm</td><td><b>Kept.</b> Each match played in the last 14 days (including earlier rounds and qualifying) adds a small bonus — about +0.9 percentage point per match more than the opponent. Players on a run win a bit more often than their rating says. Positive in every test year.</td></tr>
<tr><td>✅ Ratings that live during the tournament</td><td><b>Kept.</b> During a tournament, every match already played updates the players' ratings (Elo, dominance and rhythm) before the rest of the draw is simulated — the same engine as our match-by-match predictions. Tested on 2012–26: neutral in Grand Slams (−0.1‰ log-loss), better in other tournaments (+1.5‰, positive in 12 of 15 years), especially in the late rounds.</td></tr>
<tr><td>❌ Fatigue</td><td>Rejected. The length of the previous match, a deciding set or the minutes played in the tournament do not help. Surprisingly, a player coming out of a marathon wins slightly <i>more</i> often than expected: if he is still there, he is in form.</td></tr>
<tr><td>✅ Indoor as a 4th surface</td><td><b>Kept (v0.26).</b> On indoor matches, using the indoor rating instead of the hard-court rating improves predictions slightly: WTA better in all three periods tested (2012–17, 2018–22, 2023–26, −2.6 to −4.3‰ log-loss), ATP better in two of three (−0.9‰ and −1.7‰, +0.9‰ in 2018–22). Small gains, nothing changes outside indoor events. An earlier test (v0.6), as a simple indoor/outdoor bonus, had no effect.</td></tr>
<tr><td>✅ Grass borrows from hard (A_T_P)</td><td><b>Kept (v0.37, A_T_P only).</b> On grass, the surface rating now takes 30% from the hard-court rating: both surfaces are fast and the grass season lasts only five weeks, so a grass rating rests on few matches. A_T_P: better predictions on grass in every period (−0.3 / −1.6 / −3.9 ‰ of log-loss on 2012-17 / 2018-22 / 2023-26). WTA: not better every time (+2.2 ‰ on 2018-22), so not used.</td></tr>
<tr><td>❌ Clay-court tweaks</td><td>Rejected (December 2026). More or less weight for the clay rating, a clay rating that moves faster, more weight for clay matches in the dominance rating, a weight that grows with the number of clay matches: none does better than today on A_T_P or WTA. Other grass ideas (more or less weight, faster rating) are also worse.</td></tr>
<tr><td>✅ Retirements</td><td><b>Kept (v0.44).</b> A win by retirement used to count for nothing. It now counts for half: half the usual Elo change, and the score played before the retirement counts for half in the dominance rating. Better in all three periods tested, on both tours (log-loss A_T_P −0.6 / −0.5 / −1.0 ‰, WTA −0.6 / −0.2 / −0.7 ‰); counting it fully or at 25% was less good. Bonus finding: in their first match after retiring, players win less often than expected (A_T_P 52.4% instead of 55.6%, WTA 53.3% instead of 59.5%), so that match gets a small penalty (15 rating points on the A_T_P, 30 on the WTA), which helps a little more.</td></tr>
<tr><td>✅ Score margin in the Elo</td><td><b>Kept (v0.52).</b> A 6-0 6-0 win and a 7-6 7-6 win used to move the Elo by the same amount (the margin only counted in the dominance rating, 30%). The Elo change is now larger when the winner took a bigger share of the points, with a brake when the favourite beats a much weaker player (an idea from FiveThirtyEight). Better in all three periods, on both tours (log-loss A_T_P −1.0 / −1.6 / −1.2 ‰, WTA −1.3 / −1.9 / −1.7 ‰). Without the brake, worse on the A_T_P since 2018; using games instead of points, smaller gain; simply slowing the Elo down without looking at the score, almost nothing. Ratings were shifted slightly so the scale stays the same (no probability changes because of that).</td></tr>
<tr><td>✅ Calibration of the percentages (WTA)</td><td><b>Kept (v0.39, WTA only).</b> On the WTA, Seeded was too sure of itself: when it said 75%, it happened 70% of the time. We now soften WTA percentages a little (the level gap is multiplied by 0.81 before turning it into a chance), a value learned each year on the six previous seasons only. Log-loss better in every period (−3.1 / −3.4 / −3.6 ‰), and announced 75% now happens 75% of the time. The ratings and the favourites do not change, only how sure we are. A_T_P: the learned value stays close to 1 and does not help every time, so no change. On the WTA, 10 rating points apart now means about 67% (instead of 70%).</td></tr>
<tr><td>✅ Young players and recent trend (A_T_P)</td><td><b>Kept (v0.57, A_T_P only for now).</b> The Elo runs after young players who improve fast: since 2012, in matches with an under-21, the younger player won 46.8% of the time for 44.1% expected. Two small corrections, in the percentages only (never in the Seeded Rating): a youth bonus (the younger, the bigger, from 23 years old down) and a slight brake on very sharp recent rises (Elo trend over 6 months — a big jump is often a little over-rated). Both learned each year on the 6 previous seasons. Log-loss −0.6 / −1.1 / −1.3 ‰ (2012-17 / 2018-22 / 2023-26), better favourites +0.2 / +0.2 / +0.1 point, −3.5 ‰ on matches with a young player. “Young AND rising” as a single idea: nothing. WTA: to be retested once the WTA 125 / ITF results are in the model.</td></tr>
<tr><td>❌ Head-to-head</td><td>Rejected (see below).</td></tr>
</table>
<p>The rhythm bonus is used for predictions only: it does not change the Seeded Rating shown on the site.</p>

<h2>5. Does it work?</h2>
<p>The model was tuned on 2010–2022 and tested on {test_years} matches it had never seen.</p>
<div class="kpi"><div><b>{acc_main}</b>correct picks, ATP main tour ({n_main} matches)</div><div><b>{acc_atp}</b>with the ATP ranking (higher-ranked player wins)</div><div><b>{acc_slam}</b>correct picks in Grand Slams (ATP ranking: {acc_slam_atp})</div></div>
<p>{top3_en} And when we announce X% chances of winning the title, it happens about X% of the time ({n_calib} Grand Slams since 2012):</p>
<table class="calib-tbl"></table>
<p>These figures come from a test done after the fact. To check the model for real, every prediction is now also saved <b>before</b> the match, dated and never changed afterwards: see the <a class="ql" href="#archives">Archives</a> page.</p>

<h2>6. What we don't do — and why</h2>
<ul><li><b>No head-to-head adjustment.</b> We tested it: adding past meetings does not improve predictions (log-loss 0.6043 → 0.6042). We show head-to-heads for context only.</li>
<li><b>No injury news.</b> The model only sees results. A player carrying an injury can be overrated until he plays.</li>
<li><b>No betting advice.</b> These are probabilities from our own model, not tips. For big tournaments we show the bookmakers' average probability next to ours, for comparison only: <b>the model never uses odds</b>.</li>
<li>Seeded is an independent project, not affiliated with the ATP.</li></ul>

<h2>7. Serve and return</h2>
<p>On the Seeded Rating page (and on each player page and in the comparator), two extra rankings look at <b>how</b> a player wins his points, over the last 12 months, from the statistics of each match (main tour, Challengers and qualifying; about 98% of matches have them).</p>
<ul><li><b>Serve</b>: share of service points won. <b>Return</b>: share of return points won. A raw percentage depends on who you played: 70% of service points won against Challenger returners is not the same as against the best returners on tour. So we correct it for the level of opponents: we fit “service points won = average on the surface + server's serve level − returner's return level” on every match, weighted by the number of points, with a pull towards the average for small samples. The figure shown is what the player would win <b>against an average returner</b> (or server) on the tour. Next to it: break points saved (Serve view) and converted (Return view), as they are.</li>
<li>To be ranked: at least 1,200 service points and as many return points with stats in 12 months (700 on hard, 500 on clay, 300 on grass, 300 indoor; 80% of that for the WTA, where matches are shorter).</li>
<li>These rankings are <b>for information only</b>: they are not used in the Seeded Rating or in the probabilities. Forehand and backhand: no public data exists for every match, so we do not rank them.</li></ul>

<h2>8. Known limits</h2>
<ul><li>Fatigue is not modelled: our tests found no reliable effect.</li>
<li>Injuries are invisible to the model until the player plays again.</li>
<li>Results arrive when our source publishes them, usually within a few hours (a warning appears if nothing new has arrived for 24 hours during a tournament).</li>
<li>The official ATP ranking covers the top 500: beyond that, we show the player's rank at his last match (with “≈” when it is old).</li>
<li>2027 calendar: dates come from the official ATP calendar (January 2026). If the ATP moves a tournament, we update it by hand.</li>
<li>Young players and comebacks have little data: their rating moves fast and is less certain.</li></ul>

<h2>9. FAQ</h2>
<div class="faq">
<b>Why is a player rated above his ATP ranking?</b>The ATP ranking adds up points from tournaments over 52 weeks: it rewards playing (and winning) a lot. The Seeded Rating measures how well you play, whatever your schedule. A player back from injury, or who plays few events, can be much better than his ranking.
<b>Why is a player still #1 if he hasn't played for months?</b>His matches from the last 12 months still count. The "inactive" badge flags it, and his rating updates as soon as he plays again.
<b>Is Seeded a betting tool?</b>No. Seeded publishes its own probabilities to understand and enjoy tennis. It gives no tips.
<b>Why show the bookmakers' probabilities?</b>For Grand Slams, Masters 1000 and ATP 500 events, we show next to ours the average probability of about 15 European bookmakers (margin removed; offshore sites not licensed in France are excluded). Our model never uses them: it only looks at match results, so it sometimes disagrees with the market — sometimes a lot. That is the point: it is an independent opinion. Since November 2026 we keep a live record of both, match after match, on the Track record page. Disagreeing with the market is not a reason to bet: bookmakers also know things our model cannot see (injuries, last-minute news). 18+ · Gambling involves risks.
<b>Which players have a page?</b>Every player in the Seeded top 300 (15+ matches in the last 12 months). Each page shows his rating over the last 24 months, his rating and rank on each surface, his record over the last 12 months and his recent matches. Click any name on the site to open it.
<b>Where does the list of titles come from?</b>Each player page has a "Career titles" box: every main-tour final since 1990 (titles and finals lost), with category, surface, opponent and score, plus Challenger titles on the ATP side. It is built from the same match data as the rest of the site, so it updates by itself after each final. Each category has its own colour (Grand Slam, Finals, Masters 1000, 500, 250, Challenger). Click a tournament in the Calendar (or in a player's titles) to see its history: every final since 1990, defending champion, most titles and titles by country. Team events (Davis Cup, Billie Jean King Cup, United Cup, ATP Cup…) and exhibitions (Next Gen Finals, Laver Cup…) are not counted; titles won by retirement or walkover are. Our data starts in 1990, and on the WTA side it has no WTA 125 or ITF events.
<b>Why do some dates have a "≈"?</b>For many tournaments (WTA, Challengers, older seasons), our source only gives the start date of the tournament, not the day of each match. Rather than show every match on the same day, we estimate it from the round: the final on the last day of the tournament, the semi-final the day before, and so on (one round every two days at the Grand Slams). These dates are marked "≈" and may be a day or two off. They are only used for display: the model keeps the date given by the source.
<b>How are Davis Cup and Billie Jean King Cup ties estimated?</b>On the "Davis Cup" page (or "Billie Jean King Cup" on the WTA side), pick two countries, a surface and a format: finals (2 singles + 1 doubles, first to 2 wins) or qualifiers (4 singles + 1 doubles, first to 3). Each singles uses the Seeded Rating of the two players on that surface. For the doubles we have no doubles ratings, so we use the average rating of the two players who play it. The page also ranks the strongest nations (average of their two best players) and lists the ties of the last 12 months. On the Davis Cup side it also shows the 13 ties of the 2027 Qualifiers 1st round (5–7 February 2027, official draw), with our chances on the surface announced by the home nation (hard court until it is known), using the two best players of each country until the teams are announced, and the 7 ties of the 2nd round (17–19 September) set by the draw. Each result appears as soon as the singles are in our data (a tie decided in the doubles waits for the official score). Russia and Belarus are suspended from team competitions. These matches already count in the players' ratings, like any other match.
<b>Where does the player profile come from?</b>The "Player profile" box mixes two sources. From our own match data (since 1990): career-high ranking (the month he first reached it, seen through his matches), number of titles and career record on the main tour. From Matchstat: date and place of birth, residence, weight, plays (forehand and backhand), coach and year turned pro. These profiles are collected a few per night, from No. 1 downwards, and refreshed every 3 months. On his birthday, a little message appears 🎂.
<b>How can I contact you?</b>By e-mail at <a class="mailto"></a>, or with the "Your feedback" button at the bottom right of every page (anonymous if you like). For advertising or partnerships, the e-mail is best.
<b>Is there a women's version?</b>Yes: click “WTA” at the top of any page. Same method and same settings as for the men (we checked them on WTA data only: no variant did better). The WTA ranking covers about 115 players, because our source does not include WTA 125 and ITF events: fewer players reach the 15 matches needed. The 2027 WTA calendar comes from the official WTA calendar (October 2026).
<b>Can you change a prediction after the match?</b>No. Every prediction is saved before the match (or before each round for title odds), with its date, and never edited: only the result is added. The archive files are public on GitHub, whose history shows when each line was written. Everything is on the Archives page.
<b>How does the “Beat the model” contest work?</b>For each match, you pick the winner before it starts. Right pick: 10 ÷ the chance Seeded gave your player (favourite at 80% → 13 points, underdog at 20% → 50, 100 at most). Wrong pick: 0. Seeded always plays its favourite, and the leaderboard ranks everyone by total points. You only need a nickname (no account, no email); it is kept in your browser. Everyone's picks become visible once the match has started.
<b>What are the Serve and Return rankings?</b>Two extra views of the Seeded Rating page: the share of service points and return points won over 12 months, corrected for the level of opponents. They are for information only and do not change the Seeded Rating. Details in section 7.
<b>Can I play against my friends?</b>Yes: on the “Beat the model” page, create a private league, click “Invite” and send the link (or the 6-character code) to your friends. Each league has its own leaderboard, with the same points as the overall one, and Seeded can be a member too. You can be in several leagues.
<b>Where does the ATP rank come from? Why do some show a “≈”?</b>It is the official ATP ranking of the week, refreshed every night. For a player outside the official top 500, or whose name we could not match, we show the rank he had at his last match instead. If that match is more than 3 weeks older than our latest main-tour data, the rank may have changed: it is shown with “≈” (its date appears when you hover it) and left out of the “underrated / overrated” gap.
<b>What do "most underrated" and "most overrated" mean?</b>The "Gap" compares the Seeded ranking with the official ranking. Most underrated: among the Seeded top 50, the player whose official ranking is furthest below his level. Most overrated: among the official top 50, the one whose Seeded level is furthest below his official ranking. Inactive players (no match for 3 months, often injured) are left out: an injured player keeps a good official ranking for a while without playing. Click "Gap" in the ranking to sort everyone by it.
<b>Why does the third card on the home page change?</b>It rotates: a different card on each visit, and the dots (or a swipe on a phone) show the others. Next Grand Slam (countdown, then our favourite once the draw is out; during a Grand Slam it comes first), Hot / cold (biggest rise and drop of the Seeded Rating in 30 days, among players who played in the last 2 weeks), Match of the day (the tightest upcoming match by our odds) and Stat of the day (a different stat each day: longest winning run, biggest upset of the week, most titles this season, youngest in the top 100). A card with nothing to show is skipped. Everything comes from our own data, updated every night.
<b>Can I compare an ATP rating with a WTA rating?</b>No: the two tours never play each other, so a rating only makes sense within its own tour. On the same raw scale, WTA ratings came out about 7 points lower than ATP ratings at the same rank (our data has no WTA 125 or ITF events, and the top of the WTA is tighter). Since v0.38, every WTA rating is shifted by about 7 points so that the top of both rankings looks alike. It is a simple shift, so no probability changes because of it. (Since v0.39 and the calibration of WTA percentages, 10 points apart means about 67% on the WTA, 70% on the A_T_P.)
<b>Why is there an “Indoor” surface?</b>Hard courts under a roof (Paris, Vienna, Basel, the ATP Finals…) play differently: no wind, no sun, often faster. Some players are much better there. The Indoor rating mixes the hard-court rating and a rating built only from indoor matches; it is used for the probabilities of indoor tournaments. Details in section 2.
<b>Can I see the full draw of a past tournament?</b>Yes, for every tournament completed since 1990 (A_T_P, Challengers and WTA): on a player page, click a year or a score in the Titles box, or a tournament in the latest matches; on a tournament's history page, click a year or a score. The draw follows the official order (seed 1 at the top, seed 2 at the bottom), with every round, score, seed, qualifier and wild card, the champion's path and, for the season finale, the round-robin groups with their standings.
<b>When does a tournament's draw appear?</b>Usually the night after the draw is made (2 to 4 days before the first match), on the Draws page and from the Calendar (“Draw →”). Odds are then updated after every match. A draw stays on the Draws page for 2 weeks after the final, then in Past tournaments with its full draw; the predictions we published stay in the Archives forever.
<b>How often is it updated?</b>A full refresh every night. On top of that, a robot checks ongoing tournaments every 30 minutes: as soon as a new result appears in our source, ratings, draws and pages are recalculated and republished (usually within the hour). The limit is our source: when it publishes a result late, Seeded is late too. In practice (measured in November 2026), our source adds results several times a day, usually within a few hours. If a tournament is in progress and no new result has arrived for more than 24 hours, a yellow warning appears in the bar at the top of the page.
</div>

<h2>10. Data &amp; credits</h2>
<p>Match data: <b><a href="https://tennismylife.org" target="_blank" rel="noopener">Tennis data provided by TennisMyLife</a></b>, used under licence. Official A_T_P and WTA rankings, player cards, match dates and draws: <b>Matchstat Tennis API</b>, refreshed every night. Flags: <b>flag-icons</b> (MIT licence). Thanks to everyone who keeps tennis data open.</p>

<h2>11. Version history</h2>
<table class="ver">
<tr><td>v0.57</td><td>Young players and recent trend (A_T_P): a small youth bonus and a slight brake on very sharp recent rises, in the percentages only (model a little more accurate, especially for young players)</td></tr>
<tr><td>v0.56.2</td><td>“Our favourite”: ✗ shown as soon as he is beaten (Draws page, Calendar, Archives), without waiting for the end of the tournament</td></tr>
<tr><td>v0.56.1</td><td>“Our favourite”: replaced only if he withdraws before the tournament starts; a withdrawal once the tournament has started (even before his first match) is not counted. Fix: a lucky loser who replaced a player after we read the draw now takes his place in the draw</td></tr>
<tr><td>v0.56</td><td>Matches page: one page per day; "Today" shows the matches to play and the finished ones, with All / Finished / To play tabs</td></tr>
<tr><td>v0.55.2</td><td>Year-end Finals: in the champion's path, every match is marked Win (green) or Loss (red), since a round-robin match can be lost along the way</td></tr>
<tr><td>v0.55.1</td><td>Tournament histories fixed: when our source renames a tournament from one year to the next (Monte Carlo Masters → Monte Carlo, Shanghai Masters → Shanghai) or alternates cities (Montreal / Toronto), the editions are now joined by the tournament's identifier, so recent winners no longer go missing</td></tr>
<tr><td>v0.55</td><td>Clearer Draws page: the tournament header in one box (category, surface, progress, our favourite), the title chance first then Final, SF, QF, a flag for every player, the explanation and knocked-out players folded away; shorter names in the draw view</td></tr>
<tr><td>v0.54</td><td>“Our favourite”: named as soon as the draw is complete (qualifiers placed), at the latest when the tournament starts; replaced if he withdraws before playing; one single favourite per tournament everywhere on the site</td></tr>
<tr><td>v0.53</td><td>One address per language: seeded-tennis.com in English, seeded-tennis.com/fr in French (better found on Google in both languages); a browser set to French lands on the French version, and the EN | FR switch moves from one to the other</td></tr>
<tr><td>v0.52</td><td>Score margin in the Elo: a clear win moves the rating more than a narrow one (model a little more accurate); ratings rescaled so the scale stays the same</td></tr>
<tr><td>v0.51</td><td>"Our favourite" (draws and calendar): a favourite who withdraws or retires is not counted (neither ✓ nor ✗), as for single matches</td></tr>
<tr><td>v0.50</td><td>Matches page: the last days' finished matches, with the Seeded chance saved before each match and a green / red box (did our favourite win?), plus the score of each day; public log in state/match_log.json</td></tr>
<tr><td>v0.49</td><td>About, Legal notice and Privacy policy pages (links in the footer)</td></tr>
<tr><td>v0.48</td><td>New address: <b>seeded-tennis.com</b> (seeded.fr also leads there) and a new contact address (footer); the old github.io links redirect automatically; shared images and “Copy link” use the new address</td></tr>
<tr><td>v0.47</td><td>Draws page: “Our favourite” for every tournament (best Seeded rating at the start of the tournament), shown on the tournament card and above the draw, frozen for good; the title chances keep moving after every match</td></tr>
<tr><td>v0.46</td><td>Calendar favourite: now the best Seeded player among those really in the draw, announced as soon as the draw is out and then frozen (before, the same world n°1 could be announced everywhere in the same week) · Challengers with two events in a row at the same place keep their number (Hersonissos 4 / 5)</td></tr>
<tr><td>v0.45</td><td>New Matches page: every upcoming match of the draws we follow, with the Seeded chances. On every probability bar of the site, the dark part is now always the favourite</td></tr>
<tr><td>v0.44</td><td>Retirements now count for half in the ratings (model a little more accurate), small penalty in the first match after a retirement, and retirements shown in each player's recent matches</td></tr>
<tr><td>v0.43</td><td>Davis Cup 2027: real dates of the Qualifiers in the Calendar, the 13 ties of the 1st round with our chances and the 7 ties of the 2nd round on the Davis Cup page (Spain exempt until September, Italy qualified as host)</td></tr>
<tr><td>v0.42</td><td>“Feedback” button easier to spot; say whether it is an idea, a bug or something else, and leave your email to get a reply</td></tr>
<tr><td>v0.41</td><td>Full draw of every tournament completed since 1990 (A_T_P, Challengers, WTA), in the official order: from a player's Titles box, latest matches or a tournament's history (every round, scores, seeds, champion's path, round-robin groups)</td></tr>
<tr><td>v0.40</td><td>Every draw on the site automatically (A_T_P, WTA and Challengers), as soon as it is made: list of draws on the Draws page, link from the Calendar, seeds and qualifiers shown</td></tr>
<tr><td>v0.39</td><td>WTA percentages calibrated (they were a little too confident); ratings and favourites unchanged</td></tr>
<tr><td>v0.38</td><td>WTA ratings shifted by +7 points (same scale meaning; no probability changes)</td></tr>
<tr><td>v0.37</td><td>Model: on grass, the A_T_P surface rating borrows 30% from the hard-court rating (clay-court tweaks tested and rejected)</td></tr>
<tr><td>v0.36</td><td>Home page: most underrated and most overrated in one card; ranking can be sorted by gap</td></tr>
<tr><td>v0.35</td><td>Contact e-mail in the footer and the FAQ</td></tr>
<tr><td>v0.34</td><td>Player profile on every player page: date and place of birth, plays (backhand), coach, turned pro, career-high ranking, titles, career record</td></tr>
<tr><td>v0.33</td><td>Davis Cup and Billie Jean King Cup: 2027 stages in the Calendar, strongest nations, tie simulator (singles + doubles) and ties of the last 12 months</td></tr>
<tr><td>v0.32</td><td>Match dates: when our source only gives the start of a tournament, each match gets a date estimated from the round (marked "≈") instead of all showing the same day</td></tr>
<tr><td>v0.31</td><td>Career titles on every player page (all main-tour finals since 1990, Challenger titles, a colour per category); history of every tournament from the Calendar (past champions since 1990); flags for every opponent, even outside the top 300</td></tr>
<tr><td>v0.30</td><td>Flags everywhere: next to every player and every tournament (rankings, calendar, player pages, comparator, archives, contest…)</td></tr>
<tr><td>v0.29</td><td>Methodology: the WTA version now shows the WTA's own figures (data, results, examples); known limits updated</td></tr>
<tr><td>v0.28</td><td>“Beat the model”: private leagues between friends (code or invitation link, own leaderboard, Seeded as an optional member)</td></tr>
<tr><td>v0.27</td><td>Official ATP and WTA rankings, refreshed every night (Matchstat). Outside the official top 500: rank at the last match, marked “≈” when older than 3 weeks and left out of the underrated/overrated gap</td></tr>
<tr><td>v0.26</td><td>Indoor (hard courts under a roof) as a 4th surface: rating and ranking, surface page, player pages, comparator, calendar, Serve/Return views; used for the probabilities of indoor tournaments</td></tr>
<tr><td>v0.25</td><td>Warning in the top bar when no new result has arrived from our source for more than 24 hours during a tournament</td></tr>
<tr><td>v0.24</td><td>Seeded Rating page: Serve and Return rankings (12 months, corrected for the level of opponents, by surface), also on player pages and in the comparator</td></tr>
<tr><td>v0.23</td><td>“Beat the model” contest (pick the winner, more points for underdogs Seeded did not believe in, leaderboard, everyone's picks visible once the match has started) · the top menu stays on one line</td></tr>
<tr><td>v0.22</td><td>Calendar: a Seeded favourite for every tournament, announced 7 days before it starts and frozen until the end (kept in the Archives)</td></tr>
<tr><td>v0.21</td><td>“Share this visual” button on player pages, the match comparator and draws: a ready-to-post image (1080×1350) with a link back to the page</td></tr>
<tr><td>v0.20</td><td>WTA pages: pink browser-tab and iPhone home-screen icons</td></tr>
<tr><td>v0.19</td><td>Calendar: no more favourites shown for tournaments months away; they will only come back for upcoming tournaments, set at a fixed date before each one</td></tr>
<tr><td>v0.18</td><td>Archives page: every prediction saved before the match or the tournament, dated, never changed, with its result and a live record</td></tr>
<tr><td>v0.17</td><td>WTA tour: a full women's version of the site (Seeded Rating, player pages, Australian Open 2026 draw, 2027 WTA calendar, model record, market odds), reached with the ATP / WTA switch at the top</td></tr>
<tr><td>v0.16</td><td>Many more links: surfaces, ranks, categories, upcoming tournaments, key figures and methodology terms now lead to the matching page</td></tr>
<tr><td>v0.15</td><td>2027 Challenger calendar in the Calendar (with categories 50 to 175, added as the ATP releases it)</td></tr>
<tr><td>v0.14</td><td>Seeded logo (a mini-draw that ends on the winning ball), tab and phone icons; the logo now takes you home</td></tr>
<tr><td>v0.13</td><td>Time on court as raw information: per tournament, per match and on average (tournament pages, player pages, comparator)</td></tr>
<tr><td>v0.12</td><td>Live updates: ongoing tournaments checked every 30 minutes, site republished as soon as a new result arrives</td></tr>
<tr><td>v0.11</td><td>Live record against the bookmakers on the Track record page (both probabilities saved before each match, result checked after)</td></tr>
<tr><td>v0.10</td><td>Bookmakers' probabilities shown next to ours for big tournaments (comparator), never used by the model</td></tr>
<tr><td>v0.9</td><td>Ratings updated after every match during a tournament (shown with their change since the start of the tournament)</td></tr>
<tr><td>v0.8</td><td>2027 calendar, season results incl. Challengers (with our pre-tournament favourite) and pages by surface · site adapted to phones</td></tr>
<tr><td>v0.7</td><td>A page for every player in the top 300 · clickable player names everywhere</td></tr>
<tr><td>v0.6</td><td>Match context tested: rhythm over 14 days kept (fatigue, indoor rejected) · 6-month trend lines</td></tr>
<tr><td>v0.5</td><td>"What if?" draw simulator, enriched match predictor, site in English &amp; French</td></tr>
<tr><td>v0.4</td><td>Seeded Rating (point-by-point dominance + Elo) becomes the engine of the simulations</td></tr>
<tr><td>v0.3</td><td>Tournament pages: odds by round and match-by-match draw</td></tr>
<tr><td>v0.2</td><td>Faster adaptation for players coming back from a break</td></tr>
<tr><td>v0.1</td><td>Surface Elo and draw simulation</td></tr>
</table>
"""

FR = r"""
<h1>Méthodologie — comment fonctionne Seeded</h1>
<p class="lead">Seeded estime le <b>vrai niveau</b> de chaque joueur ATP, puis <b>simule les tournois</b> des milliers de fois
pour transformer ce niveau en probabilités. Chaque chiffre du site est mesuré, puis vérifié face à ce qui s'est vraiment passé.</p>
<div class="flow">
  <div class="st"><b>1 · Les matchs</b>plus de {n_matches_fr} matchs ATP, Challenger et qualifs depuis 1995</div><div class="ar">→</div>
  <div class="st"><b>2 · Le Seeded Rating</b>le vrai niveau de chaque joueur, sur 100, par surface</div><div class="ar">→</div>
  <div class="st"><b>3 · La simulation</b>le tableau est joué 50 000 fois</div><div class="ar">→</div>
  <div class="st"><b>4 · Les probabilités</b>chances d'atteindre chaque tour et de gagner le titre</div>
</div>

<h2>1. Les données</h2>
<ul><li>Tous les matchs ATP du circuit principal, des Challengers et des qualifications depuis 1995 : score, surface, et points gagnés au service et au retour.</li>
<li>Les forfaits ne comptent pas (le match n'a pas eu lieu). Les abandons comptent à moitié dans la note, avec le score joué avant l'abandon (depuis la v0.44, voir Abandons plus bas) ; ils ne servent jamais à mesurer la précision du modèle.</li>
<li>La durée des matchs est affichée en info brute (temps passé sur le court dans un tournoi, durée de chaque match, durée moyenne sur 12 mois). Elle n'est <b>pas</b> utilisée par le modèle : voir Fatigue plus bas. Les durées visiblement fausses dans la source sont écartées.</li>
<li>Source : TennisMyLife (<a href="https://tennismylife.org" target="_blank" rel="noopener">Tennis data provided by TennisMyLife</a>). Mise à jour complète chaque nuit, plus une vérification des tournois en cours toutes les 30 minutes.</li></ul>

<h2>2. Le Seeded Rating</h2>
<ul>
<li><b>La domination, match par match.</b> On mesure la part des points gagnés par chaque joueur (ou des jeux quand les stats manquent).</li>
<li><b>Comparée au niveau de l'adversaire.</b> Gagner 45 % des points contre le n°1 mondial est une excellente performance ; en gagner 55 % contre le 300e mondial est banal. Chaque match reçoit une note de performance.</li>
<li><b>12 derniers mois, les plus récents d'abord.</b> La note d'un joueur est la moyenne pondérée de ses performances sur 12 mois (30 matchs au plus). Un match d'il y a 4 mois compte moitié moins que celui d'hier.</li>
<li><b>Mélangée avec un Elo par surface</b> (70 % Elo, 30 % domination) : c'est le mélange qui prédit le mieux dans nos tests.</li>
<li><b>Une victoire nette compte plus dans l'Elo</b> (depuis la v0.52). Plus le vainqueur a pris de points, plus son Elo bouge, sauf s'il était déjà grand favori : écraser un joueur bien plus faible ne nous apprend presque rien.</li>
<li><b>Par surface.</b> Les notes dur, terre et gazon comptent double les matchs joués sur cette surface. <b>Indoor</b> (le dur en salle : Paris, Vienne, Bâle, les ATP Finals…) est une 4e note : moitié note sur dur, moitié note calculée sur les seuls matchs en salle. Les matchs en salle comptent toujours aussi dans la note sur dur. Les données WTA ne disent pas quels tournois se jouent en salle : on utilise une liste des tournois en salle connus.</li>
<li><b>Retours de blessure.</b> Après 90 jours ou plus sans match, la note d'un joueur s'adapte 1,5 fois plus vite pendant ses 10 matchs suivants.</li>
<li><b>Statut.</b> <i>Fiable</i> : 15 matchs ou plus sur 12 mois (classé) · <i>Provisoire</i> : 5 à 14 matchs (affiché à part) · non classé en dessous de 5 · badge <i>inactif</i> après 90 jours sans match.</li>
</ul>
<p><b>Lire l'échelle :</b> l'écart entre deux notes donne les chances de gagner un match en 2 sets gagnants.</p>
<div class="boxin" style="max-width:640px"><svg class="curve" width="100%" viewBox="0 0 620 230"></svg></div>

<h2>3. La simulation des tableaux</h2>
<ul><li><b>Tous les tableaux, automatiquement :</b> chaque tableau A_T_P et WTA (et les Challengers A_T_P) est relevé dès le tirage, avec les têtes de série, les qualifiés, les invités (wild cards) et les exemptions, puis suivi chaque nuit jusqu'à la finale (à partir de mi-janvier 2027, jusqu'à trois fois par jour, pour afficher plus souvent les forfaits et les remplaçants le jour même). Une place de qualifié pas encore connue compte comme un qualifié typique de ce niveau de tournoi.</li>
<li>La probabilité de chaque match vient des notes des deux joueurs sur la surface du tournoi, ajustée pour les matchs en 3 sets gagnants des Grands Chelems.</li>
<li><b>Matchs à jouer</b> (page Matchs, avec les terminés du jour sur la page « Aujourd'hui ») : chaque match de ces tableaux dont les deux joueurs sont connus et qui n'est pas encore joué, avec la même probabilité. L'heure de début et le chiffre des bookmakers s'ajoutent quand on les a (circuit principal seulement), pour info. Sans heure, le jour n'est pas encore confirmé.</li>
<li>Le tableau entier est joué <b>50 000 fois</b>. Les chances d'un joueur d'atteindre un tour = la part des simulations où il y arrive.</li>
<li>Les matchs déjà joués sont figés, et les probabilités sont mises à jour dès qu'un nouveau résultat arrive dans notre source (vérifié toutes les 30 minutes).</li>
<li><b>Et si ?</b> Tes choix sont figés eux aussi, et 20 000 tableaux sont rejoués instantanément dans ton navigateur.</li>
<li><b>« Notre favori »</b> (depuis la v0.54), un seul par tournoi, le même sur la page Tableaux, dans le Calendrier et dans les Archives : (1) le meilleur joueur Seeded du tableau, désigné dès que le tableau est complet (qualifiés placés), et au plus tard au début du tournoi, puis figé ; (2) s'il déclare forfait avant le début du tournoi, il est remplacé par le meilleur joueur parmi ceux qui n'ont pas encore joué, avec les notes du début du tournoi, puis figé lui aussi ; (3) un favori qui déclare forfait ou abandonne une fois le tournoi commencé (même avant son propre 1er match) n'est pas compté (ni ✓ ni ✗). Le ✗ s'affiche dès que notre favori est battu, sans attendre la finale. Les chances de titre du tableau, elles, continuent d'évoluer après chaque match.</li></ul>

<h2>4. Le contexte du match : ce qu'on a testé</h2>
<p>Au-delà du niveau, on a testé si le contexte d'un match améliore les prédictions (réglage sur 2019-2022, vérification sur 2023-2026) :</p>
<table class="ver">
<tr><td>✅ Rythme</td><td><b>Retenu.</b> Chaque match joué sur les 14 derniers jours (tours précédents et qualifs compris) ajoute un petit bonus : environ +0,9 point de pourcentage par match de plus que l'adversaire. Un joueur lancé gagne un peu plus souvent que ce que dit sa note. Positif chaque année testée.</td></tr>
<tr><td>✅ Notes qui vivent pendant le tournoi</td><td><b>Retenu.</b> Pendant un tournoi, chaque match déjà joué met à jour les notes des joueurs (Elo, domination et rythme) avant de simuler la suite du tableau — le même moteur que nos prédictions match par match. Testé sur 2012-26 : neutre en Grand Chelem (−0,1 ‰ de log-loss), mieux dans les autres tournois (+1,5 ‰, positif 12 années sur 15), surtout dans les derniers tours.</td></tr>
<tr><td>❌ Fatigue</td><td>Rejetée. La durée du match précédent, un set décisif ou les minutes jouées dans le tournoi n'aident pas. Surprise : un joueur qui sort d'un marathon gagne même un peu <i>plus</i> souvent que prévu — s'il est encore là, c'est qu'il est en forme.</td></tr>
<tr><td>✅ Indoor comme 4e surface</td><td><b>Retenu (v0.26).</b> Sur les matchs en salle, prendre la note indoor plutôt que la note sur dur améliore un peu les prédictions : WTA mieux sur les trois périodes testées (2012-17, 2018-22, 2023-26, −2,6 à −4,3 ‰ de log-loss), ATP mieux sur deux sur trois (−0,9 ‰ et −1,7 ‰, +0,9 ‰ en 2018-22). Petits gains, rien ne change en dehors des tournois en salle. Un premier test (v0.6), sous forme de simple bonus salle/extérieur, n'avait rien donné.</td></tr>
<tr><td>✅ Le gazon emprunte au dur (A_T_P)</td><td><b>Retenu (v0.37, A_T_P seulement).</b> Sur gazon, la note surface prend maintenant 30 % de la note sur dur : ce sont deux surfaces rapides et la saison de gazon ne dure que cinq semaines, donc une note gazon repose sur peu de matchs. A_T_P : prédictions meilleures sur gazon sur chaque période (−0,3 / −1,6 / −3,9 ‰ de log-loss sur 2012-17 / 2018-22 / 2023-26). WTA : pas meilleur à chaque fois (+2,2 ‰ sur 2018-22), donc pas utilisé.</td></tr>
<tr><td>❌ Réglages terre battue</td><td>Rejetés (décembre 2026). Plus ou moins de poids pour la note terre, une note terre qui bouge plus vite, plus de poids aux matchs sur terre dans la note de domination, un poids qui grandit avec le nombre de matchs sur terre : aucun ne fait mieux qu'aujourd'hui, ni sur l'A_T_P ni sur la WTA. Les autres idées sur gazon (plus ou moins de poids, note plus rapide) sont aussi moins bonnes.</td></tr>
<tr><td>✅ Abandons</td><td><b>Retenu (v0.44).</b> Une victoire par abandon ne comptait pas du tout. Elle compte maintenant à moitié : la note Elo bouge deux fois moins que pour un vrai match, et le score joué avant l'abandon compte à moitié dans la domination. Mieux sur les trois périodes testées, sur les deux circuits (log-loss A_T_P −0,6 / −0,5 / −1,0 ‰, WTA −0,6 / −0,2 / −0,7 ‰) ; compter l'abandon en entier ou à 25 % était moins bon. Découverte en plus : au premier match après son abandon, un joueur gagne moins souvent que prévu (A_T_P 52,4 % au lieu de 55,6 %, WTA 53,3 % au lieu de 59,5 %) : ce match reçoit un petit malus (15 points de note côté A_T_P, 30 côté WTA), qui aide encore un peu.</td></tr>
<tr><td>✅ Écart de score dans l'Elo</td><td><b>Retenu (v0.52).</b> Une victoire 6-0 6-0 et une victoire 7-6 7-6 faisaient bouger l'Elo pareil (l'écart ne comptait que dans la note de domination, 30 %). Désormais, l'Elo bouge plus quand le vainqueur a pris une plus grosse part des points, avec un frein quand le favori bat un joueur bien plus faible (idée reprise de FiveThirtyEight). Mieux sur les trois périodes testées, sur les deux circuits (log-loss A_T_P −1,0 / −1,6 / −1,2 ‰, WTA −1,3 / −1,9 / −1,7 ‰). Sans le frein : moins bon sur l'A_T_P depuis 2018 ; avec les jeux au lieu des points : gain plus petit ; simplement ralentir l'Elo sans regarder le score : presque rien. Les notes ont été légèrement recalées pour garder la même échelle (aucune probabilité ne change à cause de ça).</td></tr>
<tr><td>✅ Calibration des pourcentages (WTA)</td><td><b>Retenue (v0.39, WTA seulement).</b> Sur la WTA, Seeded était trop sûr de lui : quand il annonçait 75 %, ça arrivait 70 % du temps. On adoucit maintenant un peu les pourcentages WTA (l'écart de niveau est multiplié par 0,81 avant d'être converti en chance), une valeur apprise chaque année sur les six saisons précédentes seulement. Log-loss meilleure sur chaque période (−3,1 / −3,4 / −3,6 ‰), et un 75 % annoncé arrive maintenant 75 % du temps. Les notes et les favoris ne changent pas, seulement le degré de certitude. A_T_P : la valeur apprise reste proche de 1 et n'aide pas à chaque fois, donc pas de changement. Sur la WTA, 10 points d'écart valent maintenant environ 67 % (au lieu de 70 %).</td></tr>
<tr><td>✅ Jeunes et tendance récente (A_T_P)</td><td><b>Retenu (v0.57, A_T_P seulement pour l'instant).</b> L'Elo court après les jeunes qui progressent vite : depuis 2012, dans les matchs avec un moins de 21 ans, le plus jeune a gagné 46,8 % des fois pour 44,1 % prévus. Deux petites corrections, dans les pourcentages seulement (jamais dans le Seeded Rating) : une prime de jeunesse (d'autant plus grande qu'on est jeune, à partir de 23 ans) et un léger frein sur les très fortes hausses récentes (tendance de l'Elo sur 6 mois : une grosse montée est souvent un peu surcotée). Les deux réappris chaque année sur les 6 saisons d'avant. Log-loss −0,6 / −1,1 / −1,3 ‰ (2012-17 / 2018-22 / 2023-26), bons favoris +0,2 / +0,2 / +0,1 point, −3,5 ‰ sur les matchs avec un jeune. L'idée « jeune ET en hausse » toute seule : rien. WTA : à retester quand les résultats WTA 125 / ITF seront dans le modèle.</td></tr>
<tr><td>❌ Face-à-face</td><td>Rejeté (voir plus bas).</td></tr>
</table>
<p>Le bonus de rythme sert uniquement aux prédictions : il ne change pas le Seeded Rating affiché sur le site.</p>

<h2>5. Est-ce que ça marche ?</h2>
<p>Le modèle a été réglé sur 2010-2022, puis testé sur des matchs {test_years_fr} qu'il n'avait jamais vus.</p>
<div class="kpi"><div><b>{acc_main}</b>de bons pronostics sur le circuit ATP ({n_main} matchs)</div><div><b>{acc_atp}</b>avec le classement ATP (le mieux classé gagne)</div><div><b>{acc_slam}</b>de bons pronostics en Grand Chelem (classement ATP : {acc_slam_atp})</div></div>
<p>{top3_fr} Et quand on annonce X % de chances de titre, ça arrive environ X % du temps ({n_calib} Grands Chelems depuis 2012) :</p>
<table class="calib-tbl"></table>
<p>Ces chiffres viennent d'un test fait après coup. Pour vérifier le modèle en conditions réelles, chaque prédiction est désormais aussi enregistrée <b>avant</b> le match, datée et jamais modifiée ensuite : voir la page <a class="ql" href="#archives">Archives</a>.</p>

<h2>6. Ce qu'on ne fait pas — et pourquoi</h2>
<ul><li><b>Pas d'ajustement face-à-face.</b> On l'a testé : ajouter les confrontations passées n'améliore pas les prédictions (log-loss 0,6043 → 0,6042). On affiche le face-à-face pour info seulement.</li>
<li><b>Pas d'infos blessures.</b> Le modèle ne voit que les résultats. Un joueur blessé peut être surestimé tant qu'il n'a pas joué.</li>
<li><b>Pas de conseils de paris.</b> Ce sont les probabilités de notre propre modèle, pas des pronostics à jouer. Pour les gros tournois, on affiche à côté la probabilité moyenne des bookmakers, pour comparer : <b>le modèle n'utilise jamais les cotes</b>.</li>
<li>Seeded est un projet indépendant, sans lien avec l'ATP.</li></ul>

<h2>7. Service et retour</h2>
<p>Sur la page Seeded Rating (et sur chaque page joueur et dans le comparateur), deux classements en plus regardent <b>comment</b> un joueur gagne ses points, sur les 12 derniers mois, à partir des statistiques de chaque match (circuit principal, Challengers et qualifs ; environ 98 % des matchs en ont).</p>
<ul><li><b>Service</b> : part des points gagnés au service. <b>Retour</b> : part des points gagnés au retour. Un pourcentage brut dépend de qui on a joué : gagner 70 % de ses points de service face à des relanceurs de Challenger, ce n'est pas pareil que face aux meilleurs relanceurs du circuit. On le corrige donc du niveau des adversaires : on ajuste « points gagnés au service = moyenne de la surface + niveau de service du serveur − niveau de retour du relanceur » sur tous les matchs, pondéré par le nombre de points, avec un rappel vers la moyenne pour les petits échantillons. Le chiffre affiché, c'est ce que le joueur gagnerait <b>face à un retour moyen</b> (ou un service moyen) du circuit. À côté : les balles de break sauvées (vue Service) et converties (vue Retour), telles quelles.</li>
<li>Pour être classé : au moins 1 200 points au service et autant au retour avec statistiques sur 12 mois (700 sur dur, 500 sur terre, 300 sur gazon, 300 en indoor ; 80 % de ces seuils pour la WTA, où les matchs sont plus courts).</li>
<li>Ces classements sont <b>pour information</b> : ils n'entrent ni dans le Seeded Rating ni dans les probabilités. Coup droit et revers : il n'existe pas de données publiques pour chaque match, donc on ne les classe pas.</li></ul>

<h2>8. Limites connues</h2>
<ul><li>La fatigue n'est pas prise en compte : nos tests n'ont trouvé aucun effet fiable.</li>
<li>Les blessures sont invisibles pour le modèle tant que le joueur n'a pas rejoué.</li>
<li>Les résultats arrivent quand notre source les publie, en général dans les quelques heures (un avertissement s'affiche si rien de neuf n'est arrivé depuis 24 h pendant un tournoi).</li>
<li>Le classement ATP officiel couvre le top 500 : au-delà, on affiche le rang du joueur à son dernier match (avec « ≈ » s'il est ancien).</li>
<li>Calendrier 2027 : dates issues du calendrier officiel ATP (janvier 2026). Si l'ATP déplace un tournoi, on le met à jour à la main.</li>
<li>Les jeunes joueurs et les retours de blessure ont peu de données : leur note bouge vite et est moins sûre.</li></ul>

<h2>9. FAQ</h2>
<div class="faq">
<b>Pourquoi un joueur est-il mieux noté que son classement ATP ?</b>Le classement ATP additionne les points des tournois sur 52 semaines : il récompense le fait de jouer (et gagner) beaucoup. Le Seeded Rating mesure ton niveau de jeu, quel que soit ton calendrier. Un joueur qui revient de blessure, ou qui joue peu, peut valoir bien mieux que son classement.
<b>Pourquoi un joueur reste-t-il n°1 alors qu'il n'a pas joué depuis des mois ?</b>Ses matchs des 12 derniers mois comptent toujours. Le badge « inactif » le signale, et sa note se met à jour dès qu'il rejoue.
<b>Seeded est-il un outil de paris ?</b>Non. Seeded publie ses propres probabilités pour comprendre et apprécier le tennis. Il ne donne aucun pronostic à jouer.
<b>Pourquoi afficher les probabilités des bookmakers ?</b>Pour les Grands Chelems, Masters 1000 et ATP 500, on affiche à côté des nôtres la probabilité moyenne d'une quinzaine de bookmakers européens (marge retirée ; les sites offshore non agréés en France sont exclus). Notre modèle ne les utilise jamais : il ne regarde que les résultats des matchs, donc il n'est parfois pas d'accord avec le marché — parfois franchement. C'est tout l'intérêt : c'est un avis indépendant. Depuis novembre 2026, on tient un bilan en direct des deux, match après match, sur la page Bilan. Être en désaccord avec le marché n'est pas une raison de parier : les bookmakers savent aussi des choses que notre modèle ne voit pas (blessures, infos de dernière minute). 18+ · Jouer comporte des risques.
<b>Quels joueurs ont une page ?</b>Tous les joueurs du top 300 Seeded (15 matchs ou plus sur 12 mois). Chaque page montre l'évolution de sa note sur 24 mois, sa note et son rang sur chaque surface, son bilan sur 12 mois et ses derniers matchs. Clique sur n'importe quel nom du site pour l'ouvrir.
<b>D'où vient le palmarès ?</b>Chaque page joueur a un encadré « Palmarès » : toutes ses finales du circuit principal depuis 1990 (titres et finales perdues), avec la catégorie, la surface, l'adversaire et le score, plus les titres Challenger côté ATP. Il est construit avec les mêmes données de matchs que le reste du site, donc il se met à jour tout seul après chaque finale. Chaque catégorie a sa couleur (Grand Chelem, Masters de fin d'année, Masters 1000, 500, 250, Challenger). Clique sur un tournoi dans le Calendrier (ou dans un palmarès) pour voir son historique : toutes les finales depuis 1990, tenant du titre, les plus titrés et les titres par pays. Les épreuves par équipes (Coupe Davis, Billie Jean King Cup, United Cup, ATP Cup…) et les exhibitions (Next Gen Finals, Laver Cup…) ne comptent pas ; les titres gagnés sur abandon ou forfait, si. Nos données commencent en 1990, et côté WTA elles n'ont ni WTA 125 ni ITF.
<b>Pourquoi certaines dates ont-elles un « ≈ » ?</b>Pour beaucoup de tournois (WTA, Challengers, saisons plus anciennes), notre source ne donne que la date de début du tournoi, pas le jour de chaque match. Plutôt que d'afficher tous les matchs le même jour, on l'estime d'après le tour : la finale le dernier jour du tournoi, la demi-finale la veille, et ainsi de suite (un tour tous les deux jours en Grand Chelem). Ces dates sont marquées « ≈ » et peuvent être décalées d'un ou deux jours. Elles ne servent qu'à l'affichage : le modèle garde la date donnée par la source.
<b>Comment sont estimées les rencontres de Coupe Davis et de Billie Jean King Cup ?</b>Sur la page « Coupe Davis » (ou « Billie Jean King Cup » côté WTA), choisis deux pays, une surface et un format : phase finale (2 simples + 1 double, 2 victoires pour gagner) ou qualifications (4 simples + 1 double, 3 victoires). Chaque simple utilise le Seeded Rating des deux joueurs sur cette surface. Pour le double, nous n'avons pas de note de double : on prend la moyenne des notes des deux joueurs qui le jouent. La page classe aussi les nations les plus fortes (moyenne de leurs deux meilleurs joueurs) et liste les rencontres des 12 derniers mois. Côté Coupe Davis, elle montre aussi les 13 rencontres du 1er tour des qualifications 2027 (5-7 février 2027, tirage officiel), avec nos chances sur la surface annoncée par le pays qui reçoit (sur dur tant qu'elle n'est pas connue), en prenant les deux meilleurs joueurs de chaque pays en attendant les équipes, ainsi que les 7 affiches du 2e tour (17-19 septembre) fixées par le tirage. Chaque résultat s'affiche dès que les simples sont dans nos données (une rencontre décidée au double attend le score officiel). La Russie et la Biélorussie sont suspendues des compétitions par équipes. Ces matchs comptent déjà dans les notes des joueurs, comme tous les autres.
<b>D'où vient la fiche du joueur ?</b>L'encadré « Fiche du joueur » mélange deux sources. Nos données de matchs (depuis 1990) donnent le meilleur classement (le mois où il l'a atteint pour la première fois, vu à travers ses matchs), le nombre de titres et le bilan en carrière sur le circuit principal. Matchstat donne la date et le lieu de naissance, la résidence, le poids, le jeu (main et revers), l'entraîneur et l'année du passage pro. Ces fiches sont récupérées quelques-unes chaque nuit, du n°1 vers le bas, et mises à jour tous les 3 mois. Le jour de son anniversaire, un petit message s'affiche 🎂.
<b>Comment vous contacter ?</b>Par e-mail à <a class="mailto"></a>, ou avec le bouton « Ton avis » en bas à droite de chaque page (anonyme si tu veux). Pour la publicité ou un partenariat, l'e-mail est le plus simple.
<b>Y a-t-il une version féminine ?</b>Oui : clique sur « WTA » en haut de n'importe quelle page. Même méthode et mêmes réglages que chez les hommes (vérifiés sur les seules données WTA : aucune variante ne faisait mieux). Le classement WTA compte environ 115 joueuses, car notre source n'inclut pas les tournois WTA 125 et ITF : moins de joueuses atteignent les 15 matchs nécessaires. Le calendrier WTA 2027 vient du calendrier officiel de la WTA (octobre 2026).
<b>Pouvez-vous modifier une prédiction après le match ?</b>Non. Chaque prédiction est enregistrée avant le match (ou avant chaque tour pour les chances de titre), avec sa date, et n'est jamais retouchée : seul le résultat est ajouté. Les fichiers d'archives sont publics sur GitHub, dont l'historique montre quand chaque ligne a été écrite. Tout est sur la page Archives.
<b>Comment marche le concours « Battez le modèle » ?</b>Pour chaque match, tu choisis le vainqueur avant le début. Bon choix : 10 ÷ la chance que Seeded donnait à ton joueur (favori à 80 % → 13 points, outsider à 20 % → 50, 100 au maximum). Mauvais choix : 0. Seeded joue toujours son favori, et le classement range tout le monde par total de points. Il suffit d'un pseudo (pas de compte, pas d'e-mail), gardé dans ton navigateur. Les pronostics de tous deviennent visibles dès que le match commence.
<b>Que sont les classements Service et Retour ?</b>Deux vues en plus sur la page Seeded Rating : la part des points gagnés au service et au retour sur 12 mois, corrigée du niveau des adversaires. Ils sont là pour information et ne changent pas le Seeded Rating. Détails en partie 7.
<b>Je peux jouer contre mes amis ?</b>Oui : sur la page « Battez le modèle », crée une ligue privée, clique sur « Inviter » et envoie le lien (ou le code de 6 caractères) à tes amis. Chaque ligue a son propre classement, avec les mêmes points que le général, et Seeded peut en faire partie. On peut être dans plusieurs ligues.
<b>D'où vient le classement ATP ? Pourquoi certains ont un « ≈ » ?</b>C'est le classement ATP officiel de la semaine, relevé chaque nuit. Pour un joueur au-delà du top 500 officiel, ou dont on n'a pas retrouvé le nom, on affiche à la place le rang qu'il avait à son dernier match. Si ce match date de plus de 3 semaines avant nos dernières données du circuit principal, ce rang a pu changer : il est affiché avec « ≈ » (sa date apparaît au survol) et n'entre pas dans l'écart « sous-coté / surcoté ».
<b>Que veulent dire « le plus sous-coté » et « le plus sur-coté » ?</b>L'« Écart » compare le classement Seeded au classement officiel. Le plus sous-coté : parmi le top 50 Seeded, le joueur dont le classement officiel est le plus en dessous de son niveau. Le plus sur-coté : parmi le top 50 officiel, celui dont le niveau Seeded est le plus en dessous de son classement. Les joueurs inactifs (pas de match depuis 3 mois, souvent blessés) sont écartés : un blessé garde un bon classement officiel un moment sans jouer. Clique sur « Écart » dans le classement pour trier tout le monde.
<b>Pourquoi la 3e carte de l'accueil change-t-elle ?</b>Elle tourne : une carte différente à chaque visite, et les petits points (ou un glissement du doigt sur téléphone) montrent les autres. Prochain Grand Chelem (compte à rebours, puis notre favori dès le tirage ; pendant un Grand Chelem, elle passe en premier), En forme / en panne (plus forte hausse et plus forte baisse du Seeded Rating sur 30 jours, parmi les joueurs qui ont joué ces 2 dernières semaines), Le match du jour (le match à venir le plus serré selon nos chances) et Le chiffre du jour (une stat différente chaque jour : plus longue série de victoires, plus grosse surprise de la semaine, plus de titres sur la saison, plus jeune du top 100). Une carte sans contenu est sautée. Tout vient de nos propres données, mises à jour chaque nuit.
<b>Peut-on comparer une note ATP et une note WTA ?</b>Non : les deux circuits ne jouent jamais l'un contre l'autre, donc une note n'a de sens que dans son circuit. Sur la même échelle brute, les notes WTA sortaient environ 7 points plus bas que les notes ATP au même rang (nos données n'ont ni WTA 125 ni ITF, et le haut de la WTA est plus serré). Depuis la v0.38, toutes les notes WTA sont décalées d'environ 7 points pour que le haut des deux classements se ressemble. C'est un simple décalage, donc il ne change aucune probabilité. (Depuis la v0.39 et la calibration des pourcentages WTA, 10 points d'écart valent environ 67 % sur la WTA, 70 % sur l'A_T_P.)
<b>Pourquoi une surface « Indoor » ?</b>Le dur en salle (Paris, Vienne, Bâle, les ATP Finals…) se joue différemment : pas de vent, pas de soleil, souvent plus rapide. Certains joueurs y sont bien meilleurs. La note Indoor mélange la note sur dur et une note calculée sur les seuls matchs en salle ; elle sert aux probabilités des tournois en salle. Détails en partie 2.
<b>Peut-on voir le tableau complet d'un tournoi passé ?</b>Oui, pour chaque tournoi terminé depuis 1990 (A_T_P, Challengers et WTA) : sur une page joueur, clique sur une année ou un score dans le Palmarès, ou sur un tournoi dans les derniers matchs ; sur la page historique d'un tournoi, clique sur une année ou un score. Le tableau suit l'ordre officiel (tête de série n°1 en haut, n°2 en bas), avec chaque tour, chaque score, les têtes de série, les qualifiés et les invités, le parcours du vainqueur et, pour le Masters de fin d'année, les poules avec leur classement.
<b>Quand le tableau d'un tournoi apparaît-il ?</b>En général la nuit qui suit le tirage (2 à 4 jours avant le premier match), sur la page Tableaux et depuis le Calendrier (« Tableau → »). Les chances sont ensuite mises à jour après chaque match. Un tableau reste sur la page Tableaux 2 semaines après la finale, puis dans Tournois passés avec son tableau complet ; les prédictions publiées restent pour toujours dans les Archives.
<b>À quelle fréquence c'est mis à jour ?</b>Une mise à jour complète chaque nuit. En plus, un robot vérifie les tournois en cours toutes les 30 minutes : dès qu'un nouveau résultat apparaît dans notre source, les notes, les tableaux et les pages sont recalculés et republiés (en général dans l'heure). La limite, c'est notre source : quand elle publie un résultat en retard, Seeded l'est aussi. En pratique (mesuré en novembre 2026), notre source ajoute des résultats plusieurs fois par jour, en général dans les quelques heures. Si un tournoi est en cours et qu'aucun nouveau résultat n'est arrivé depuis plus de 24 h, un avertissement jaune s'affiche dans la barre en haut de la page.
</div>

<h2>10. Données et crédits</h2>
<p>Données des matchs : <b><a href="https://tennismylife.org" target="_blank" rel="noopener">Tennis data provided by TennisMyLife</a></b>, utilisées sous licence. Classements officiels A_T_P et WTA, fiches des joueurs, dates des matchs et tableaux : <b>Matchstat Tennis API</b>, relevés chaque nuit. Drapeaux : <b>flag-icons</b> (licence MIT). Merci à tous ceux qui gardent les données du tennis ouvertes.</p>

<h2>11. Historique des versions</h2>
<table class="ver">
<tr><td>v0.57</td><td>Jeunes et tendance récente (A_T_P) : petite prime de jeunesse et léger frein sur les très fortes hausses récentes, dans les pourcentages seulement (modèle un peu plus précis, surtout pour les jeunes)</td></tr>
<tr><td>v0.56.2</td><td>« Notre favori » : ✗ affiché dès qu'il est battu (page Tableaux, Calendrier, Archives), sans attendre la fin du tournoi</td></tr>
<tr><td>v0.56.1</td><td>« Notre favori » : remplacé seulement s'il déclare forfait avant le début du tournoi ; un forfait une fois le tournoi commencé (même avant son 1er match) n'est pas compté. Correctif : un repêché qui a remplacé un joueur après notre relevé du tableau prend maintenant sa place dans le tableau</td></tr>
<tr><td>v0.56</td><td>Page Matchs : une seule page par jour ; « Aujourd'hui » regroupe les matchs à jouer et les terminés, avec des onglets Tout / Terminés / À jouer</td></tr>
<tr><td>v0.55.2</td><td>Finals de fin d'année : dans le parcours du vainqueur, chaque match est marqué Victoire (vert) ou Défaite (rouge), puisqu'on peut perdre un match de poule en route</td></tr>
<tr><td>v0.55.1</td><td>Palmarès des tournois corrigés : quand notre source renomme un tournoi d'une année à l'autre (Monte Carlo Masters → Monte Carlo, Shanghai Masters → Shanghai) ou alterne les villes (Montréal / Toronto), les éditions sont maintenant reliées par l'identifiant du tournoi, et les derniers vainqueurs ne disparaissent plus</td></tr>
<tr><td>v0.55</td><td>Page Tableaux plus claire : l'en-tête du tournoi en un seul encadré (catégorie, surface, avancement, Notre favori), la chance de titre en premier puis Finale, 1/2, 1/4, un drapeau pour chaque joueur, l'explication et les éliminés repliés ; noms raccourcis dans le tableau en arbre</td></tr>
<tr><td>v0.54</td><td>« Notre favori » : désigné dès que le tableau est complet (qualifiés placés), au plus tard au début du tournoi ; remplacé s'il déclare forfait avant d'avoir joué ; un seul favori par tournoi partout sur le site</td></tr>
<tr><td>v0.53</td><td>Une adresse par langue : seeded-tennis.com en anglais, seeded-tennis.com/fr en français (le site se trouve mieux sur Google dans les deux langues) ; un navigateur réglé en français arrive sur la version française, et le bouton EN | FR passe de l'une à l'autre</td></tr>
<tr><td>v0.52</td><td>Écart de score dans l'Elo : une victoire nette fait plus bouger la note qu'une victoire serrée (modèle un peu plus précis) ; notes recalées pour garder la même échelle</td></tr>
<tr><td>v0.51</td><td>« Notre favori » (tableaux et calendrier) : un favori qui déclare forfait ou abandonne n'est pas compté (ni ✓ ni ✗), comme pour les matchs</td></tr>
<tr><td>v0.50</td><td>Page Matchs : les matchs terminés des derniers jours, avec les chances Seeded enregistrées avant chaque match et une case verte / rouge (notre favori a-t-il gagné ?), plus le bilan de chaque jour ; journal public dans state/match_log.json</td></tr>
<tr><td>v0.49</td><td>Pages À propos, Mentions légales et Politique de confidentialité (liens dans le pied de page)</td></tr>
<tr><td>v0.48</td><td>Nouvelle adresse : <b>seeded-tennis.com</b> (seeded.fr y mène aussi) et nouvelle adresse de contact (pied de page) ; les anciens liens github.io redirigent automatiquement ; visuels partagés et « Copier le lien » avec la nouvelle adresse</td></tr>
<tr><td>v0.47</td><td>Page Tableaux : « Notre favori » pour chaque tournoi (meilleure note Seeded au début du tournoi), affiché sur la carte du tournoi et au-dessus du tableau, figé pour de bon ; les chances de titre continuent d'évoluer après chaque match</td></tr>
<tr><td>v0.46</td><td>Favori du Calendrier : désormais le meilleur joueur Seeded parmi ceux vraiment dans le tableau, annoncé dès la sortie du tableau puis figé (avant, le même n°1 pouvait être annoncé partout la même semaine) · deux Challengers de suite au même endroit gardent leur numéro (Hersonissos 4 / 5)</td></tr>
<tr><td>v0.45</td><td>Nouvelle page Matchs : tous les matchs à venir des tableaux suivis, avec les chances Seeded. Sur toutes les barres de probabilité du site, la partie foncée est maintenant toujours le favori</td></tr>
<tr><td>v0.44</td><td>Les abandons comptent maintenant à moitié dans les notes (modèle un peu plus juste), petit malus au premier match après un abandon, et abandons affichés dans les derniers matchs de chaque joueur</td></tr>
<tr><td>v0.43</td><td>Coupe Davis 2027 : vraies dates des qualifications dans le Calendrier, les 13 rencontres du 1er tour avec nos chances et les 7 affiches du 2e tour sur la page Coupe Davis (Espagne exemptée jusqu'en septembre, Italie qualifiée en tant que pays hôte)</td></tr>
<tr><td>v0.42</td><td>Bouton « Ton avis » plus visible ; on précise si c'est une idée, un bug ou autre chose, et on peut laisser son e-mail pour avoir une réponse</td></tr>
<tr><td>v0.41</td><td>Tableau complet de chaque tournoi terminé depuis 1990 (A_T_P, Challengers, WTA), dans l'ordre officiel : depuis le palmarès d'un joueur, ses derniers matchs ou l'historique d'un tournoi (chaque tour, scores, têtes de série, parcours du vainqueur, poules du Masters)</td></tr>
<tr><td>v0.40</td><td>Tous les tableaux sur le site automatiquement (A_T_P, WTA et Challengers), dès le tirage : liste des tableaux sur la page Tableaux, lien depuis le Calendrier, têtes de série et qualifiés affichés</td></tr>
<tr><td>v0.39</td><td>Pourcentages WTA calibrés (ils étaient un peu trop sûrs d'eux) ; notes et favoris inchangés</td></tr>
<tr><td>v0.38</td><td>Notes WTA décalées de +7 points (même sens de l'échelle ; aucune probabilité ne change)</td></tr>
<tr><td>v0.37</td><td>Modèle : sur gazon, la note surface A_T_P emprunte 30 % à la note sur dur (réglages terre battue testés et rejetés)</td></tr>
<tr><td>v0.36</td><td>Accueil : le plus sous-coté et le plus sur-coté dans la même carte ; classement triable par écart</td></tr>
<tr><td>v0.35</td><td>Adresse e-mail de contact dans le pied de page et la FAQ</td></tr>
<tr><td>v0.34</td><td>Fiche du joueur sur chaque page joueur : date et lieu de naissance, jeu (revers), entraîneur, pro depuis, meilleur classement, titres, bilan en carrière</td></tr>
<tr><td>v0.33</td><td>Coupe Davis et Billie Jean King Cup : étapes 2027 dans le Calendrier, nations les plus fortes, simulateur de rencontre (simples + double) et rencontres des 12 derniers mois</td></tr>
<tr><td>v0.32</td><td>Dates des matchs : quand notre source ne donne que le début du tournoi, chaque match reçoit une date estimée d'après le tour (marquée « ≈ ») au lieu d'afficher tous les matchs le même jour</td></tr>
<tr><td>v0.31</td><td>Palmarès sur chaque page joueur (toutes les finales du circuit principal depuis 1990, titres Challenger, une couleur par catégorie) ; historique de chaque tournoi depuis le Calendrier (anciens vainqueurs depuis 1990) ; drapeau de chaque adversaire, même hors top 300</td></tr>
<tr><td>v0.30</td><td>Drapeaux partout : à côté de chaque joueur et de chaque tournoi (classements, calendrier, pages joueurs, comparateur, archives, concours…)</td></tr>
<tr><td>v0.29</td><td>Méthodologie : la version WTA affiche désormais ses propres chiffres (données, résultats, exemples) ; limites connues mises à jour</td></tr>
<tr><td>v0.28</td><td>« Battez le modèle » : ligues privées entre amis (code ou lien d'invitation, classement à part, Seeded en membre au choix)</td></tr>
<tr><td>v0.27</td><td>Classements officiels ATP et WTA, relevés chaque nuit (Matchstat). Au-delà du top 500 officiel : rang au dernier match, marqué « ≈ » s'il a plus de 3 semaines et sorti de l'écart sous-coté / surcoté</td></tr>
<tr><td>v0.26</td><td>Indoor (dur en salle) comme 4e surface : note et classement, page surface, pages joueurs, comparateur, calendrier, vues Service/Retour ; sert aux probabilités des tournois en salle</td></tr>
<tr><td>v0.25</td><td>Avertissement dans la barre du haut quand aucun nouveau résultat n'est arrivé de notre source depuis plus de 24 h pendant un tournoi</td></tr>
<tr><td>v0.24</td><td>Page Seeded Rating : classements Service et Retour (12 mois, corrigés du niveau des adversaires, par surface), aussi sur les pages joueurs et dans le comparateur</td></tr>
<tr><td>v0.23</td><td>Concours « Battez le modèle » (trouve le vainqueur, plus de points pour les outsiders auxquels Seeded ne croyait pas, classement, pronostics de tous visibles dès le début du match) · le menu du haut tient sur une ligne</td></tr>
<tr><td>v0.22</td><td>Calendrier : un favori Seeded pour chaque tournoi, annoncé 7 jours avant son début et figé jusqu'à la fin (gardé dans les Archives)</td></tr>
<tr><td>v0.21</td><td>Bouton « Partager ce visuel » sur les pages joueurs, le comparateur et les tableaux : une image prête à poster (1080×1350) avec un lien vers la page</td></tr>
<tr><td>v0.20</td><td>Pages WTA : icône d'onglet et icône d'écran d'accueil iPhone en rose</td></tr>
<tr><td>v0.19</td><td>Calendrier : plus de favoris affichés pour des tournois dans plusieurs mois ; ils reviendront seulement pour les tournois à venir, fixés à une date précise avant chacun</td></tr>
<tr><td>v0.18</td><td>Page Archives : chaque prédiction enregistrée avant le match ou le tournoi, datée, jamais modifiée, avec son résultat et un bilan en direct</td></tr>
<tr><td>v0.17</td><td>Circuit WTA : une version féminine complète du site (Seeded Rating, pages joueuses, tableau de l'Open d'Australie 2026, calendrier WTA 2027, bilan du modèle, cotes du marché), accessible avec le bouton ATP / WTA en haut</td></tr>
<tr><td>v0.16</td><td>Beaucoup plus de liens : surfaces, rangs, catégories, prochains tournois, chiffres clés et termes de la méthodologie mènent à la bonne page</td></tr>
<tr><td>v0.15</td><td>Calendrier Challenger 2027 dans le Calendrier (avec les catégories 50 à 175, ajouté au fur et à mesure des publications ATP)</td></tr>
<tr><td>v0.14</td><td>Logo Seeded (un mini-tableau qui finit sur la balle du vainqueur), icônes d'onglet et de téléphone ; le logo ramène à l'accueil</td></tr>
<tr><td>v0.13</td><td>Temps passé sur le court en info brute : par tournoi, par match et en moyenne (pages tournoi, pages joueurs, comparateur)</td></tr>
<tr><td>v0.12</td><td>Mises à jour en direct : tournois en cours vérifiés toutes les 30 minutes, site republié dès qu'un nouveau résultat arrive</td></tr>
<tr><td>v0.11</td><td>Bilan en direct contre les bookmakers sur la page Bilan (les deux probabilités enregistrées avant chaque match, résultat vérifié après)</td></tr>
<tr><td>v0.10</td><td>Probabilités des bookmakers affichées à côté des nôtres pour les gros tournois (comparateur), jamais utilisées par le modèle</td></tr>
<tr><td>v0.9</td><td>Notes mises à jour après chaque match pendant un tournoi (avec leur évolution depuis le début du tournoi)</td></tr>
<tr><td>v0.8</td><td>Calendrier 2027, résultats de la saison, Challengers compris (avec notre favori d'avant-tournoi), et pages par surface · site adapté au téléphone</td></tr>
<tr><td>v0.7</td><td>Une page pour chaque joueur du top 300 · noms des joueurs cliquables partout</td></tr>
<tr><td>v0.6</td><td>Contexte du match testé : rythme sur 14 jours retenu (fatigue, salle rejetées) · courbes de tendance sur 6 mois</td></tr>
<tr><td>v0.5</td><td>Simulateur « Et si ? », comparateur de match enrichi, site en anglais et en français</td></tr>
<tr><td>v0.4</td><td>Le Seeded Rating (domination aux points + Elo) devient le moteur des simulations</td></tr>
<tr><td>v0.3</td><td>Pages tournoi : probabilités par tour et tableau match par match</td></tr>
<tr><td>v0.2</td><td>Adaptation plus rapide pour les joueurs qui reviennent d'une pause</td></tr>
<tr><td>v0.1</td><td>Elo par surface et simulation des tableaux</td></tr>
</table>
"""


# Point 16 : version WTA de la Méthodologie — mêmes explications, mais chiffres WTA (outputs/facts_wta.json), exemples
# WTA et texte au féminin. 1) phrases propres à la WTA, 2) chiffres, 3) passage au féminin (mêmes règles que le site).
WTA_PATCH = {
 "en": [("{n_matches_en} ATP, Challenger &amp; qualifying matches since 1995", "{n_matches_en} WTA main-tour matches since 1995"),
        ("Every ATP main-tour, Challenger and qualifying match since 1995: score, surface, and points won on serve and return.",
         "Every WTA main-tour match since 1995: score, surface, and points won on serve and return. Our source does not include WTA 125 and ITF events, which is why the ranking covers fewer players than the A_T_P one."),
        ("(hard courts under a roof: Paris, Vienna, Basel, the ATP Finals…)", "(hard courts under a roof: Linz, Ostrava, Cluj, the WTA Finals…)"),
        ("Hard courts under a roof (Paris, Vienna, Basel, the ATP Finals…)", "Hard courts under a roof (Linz, Ostrava, Cluj, the WTA Finals…)"),
        ("<p>The rhythm bonus is used for predictions only: it does not change the Seeded Rating shown on the site.</p>",
         "<p>The rhythm bonus is used for predictions only: it does not change the Seeded Rating shown on the site.</p>\n<p><b>For the WTA</b>, these tests and settings were first made on the A_T_P. We then checked them on WTA data only (rhythm, dominance mix, surface weight, length of memory): no variant did better (all within ±0.002 log-loss), so the WTA uses the same model. The indoor test and the clay/grass tests (December 2026) were run on both tours; two settings differ: grass borrowing from hard (A_T_P only) and the calibration of the percentages (WTA only).</p>"),
        ("(log-loss 0.6043 → 0.6042)", "(log-loss 0.6043 → 0.6042, A_T_P test)"),
        ("ATP better in two of three", "A_T_P better in two of three"),
        ("(main tour, Challengers and qualifying; about 98% of matches have them)", "(WTA main tour; about 99% of matches have them)"),
        ("70% of service points won against Challenger returners is not the same as against the best returners on tour",
         "70% of service points won against weak returners is not the same as against the best returners on tour"),
        ("<b>Which players have a page?</b>Every player in the Seeded top 300 (15+ matches in the last 12 months).",
         "<b>Which players have a page?</b>Every player in the Seeded ranking (15+ matches in the last 12 months, about 115 today)."),
        ("The official ATP ranking covers the top 500: beyond that,", "The official WTA ranking covers the top 500: beyond that,"),
        ("2027 calendar: dates come from the official ATP calendar (January 2026). If the ATP moves a tournament",
         "2027 calendar: dates come from the official WTA calendar (October 2026); WTA 125 events are not in it yet. If the WTA moves a tournament"),
        ],
 "fr": [("plus de {n_matches_fr} matchs ATP, Challenger et qualifs depuis 1995", "plus de {n_matches_fr} matchs du circuit WTA depuis 1995"),
        ("Tous les matchs ATP du circuit principal, des Challengers et des qualifications depuis 1995 : score, surface, et points gagnés au service et au retour.",
         "Tous les matchs du circuit principal WTA depuis 1995 : score, surface, et points gagnés au service et au retour. Notre source n'a pas les tournois WTA 125 et ITF : c'est pourquoi le classement compte moins de joueuses que celui de l'A_T_P."),
        ("(le dur en salle : Paris, Vienne, Bâle, les ATP Finals…)", "(le dur en salle : Linz, Ostrava, Cluj, les WTA Finals…)"),
        ("Le dur en salle (Paris, Vienne, Bâle, les ATP Finals…)", "Le dur en salle (Linz, Ostrava, Cluj, les WTA Finals…)"),
        ("<p>Le bonus de rythme sert uniquement aux prédictions : il ne change pas le Seeded Rating affiché sur le site.</p>",
         "<p>Le bonus de rythme sert uniquement aux prédictions : il ne change pas le Seeded Rating affiché sur le site.</p>\n<p><b>Pour la WTA</b>, ces tests et réglages ont d'abord été faits sur l'A_T_P. On les a ensuite vérifiés sur les seules données WTA (rythme, mélange avec la domination, poids de la surface, durée de la mémoire) : aucune variante ne faisait mieux (toutes à ±0,002 de log-loss), donc la WTA utilise le même modèle. Le test indoor et les tests terre/gazon (décembre 2026) ont été faits sur les deux circuits ; deux réglages diffèrent : l'emprunt du gazon au dur (A_T_P seulement) et la calibration des pourcentages (WTA seulement).</p>"),
        ("(log-loss 0,6043 → 0,6042)", "(log-loss 0,6043 → 0,6042, test A_T_P)"),
        ("ATP mieux sur deux sur trois", "A_T_P mieux sur deux sur trois"),
        ("(circuit principal, Challengers et qualifs ; environ 98 % des matchs en ont)", "(circuit principal WTA ; environ 99 % des matchs en ont)"),
        ("gagner 70 % de ses points de service face à des relanceurs de Challenger, ce n'est pas pareil que face aux meilleurs relanceurs du circuit",
         "gagner 70 % de ses points de service face à des relanceuses faibles, ce n'est pas pareil que face aux meilleures relanceuses du circuit"),
        ("niveau de service du serveur − niveau de retour du relanceur", "niveau de service de la serveuse − niveau de retour de la relanceuse"),
        ("<b>Quels joueurs ont une page ?</b>Tous les joueurs du top 300 Seeded (15 matchs ou plus sur 12 mois).",
         "<b>Quelles joueuses ont une page ?</b>Toutes les joueuses du classement Seeded (15 matchs ou plus sur 12 mois, environ 115 aujourd'hui)."),
        ("Le classement ATP officiel couvre le top 500 : au-delà,", "Le classement WTA officiel couvre le top 500 : au-delà,"),
        ("Calendrier 2027 : dates issues du calendrier officiel ATP (janvier 2026). Si l'ATP déplace un tournoi",
         "Calendrier 2027 : dates issues du calendrier officiel WTA (octobre 2026) ; les WTA 125 n'y sont pas encore. Si la WTA déplace un tournoi"),
        ("un joueur qui sort d'un marathon gagne", "une joueuse qui sort d'un marathon gagne"),
        ],
}

# Point 6 + 8c WTA (v0.58) : textes qui ne s'affichent QUE quand les WTA 125/ITF sont dans le modèle (seeded_model.WTA_EXTRA),
# pour que rien ne change sur le site tant que Cyrus n'a pas validé l'aperçu.
EXTRA_ALL = {
 "en": [("<tr><td>❌ Head-to-head</td><td>Rejected (see below).</td></tr>",
         "<tr><td>✅ WTA 125 and ITF results (WTA)</td><td><b>Kept (v0.58).</b> Our main source has no WTA 125 or ITF events. Since December 2025 we add the main draws of the WTA 125 and ITF W100/W75 events (results from Matchstat, last 12 months): they move the ratings like the Challengers for the men, but are never used to measure accuracy. On WTA main-tour matches since December 2025: 67.3% → 67.8% correct favourites, log-loss 0.6024 → 0.5941 (−8.3 ‰; −14.7 ‰ since June 2026). Adding the qualifying rounds too: smaller gain (−6.4 ‰), not kept. Reliable players (15+ matches in 12 months): 117 → 342.</td></tr>\n<tr><td>❌ Head-to-head</td><td>Rejected (see below).</td></tr>"),
        ("<b>Kept (v0.57, A_T_P only for now).</b>", "<b>Kept (A_T_P v0.57, WTA v0.58).</b>"),
        ("<tr><td>✅ Young players and recent trend (A_T_P)</td>", "<tr><td>✅ Young players and recent trend (A_T_P and WTA)</td>"),
        ("WTA: to be retested once the WTA 125 / ITF results are in the model.", "WTA, retested with the WTA 125 / ITF results: −0.1 / −0.3 / −1.3 ‰, and −1.0 ‰ in 2026 → kept too (v0.58)."),
        ("<tr><td>v0.57</td><td>", "<tr><td>v0.58</td><td>WTA: WTA 125 and ITF W100/W75 results added (main draws, last 12 months) → 300 players in the WTA ranking and pages, model clearly more accurate; young players and recent trend for the WTA too</td></tr>\n<tr><td>v0.57</td><td>")],
 "fr": [("<tr><td>❌ Face-à-face</td><td>Rejeté (voir plus bas).</td></tr>",
         "<tr><td>✅ Résultats WTA 125 et ITF (WTA)</td><td><b>Retenu (v0.58).</b> Notre source principale n'a pas les tournois WTA 125 et ITF. Depuis décembre 2025, on ajoute les tableaux principaux des WTA 125 et des ITF W100/W75 (résultats Matchstat, 12 derniers mois) : ils font bouger les notes comme les Challengers chez les hommes, mais ne servent jamais à mesurer la précision. Sur les matchs du circuit principal WTA depuis décembre 2025 : 67,3 % → 67,8 % de bons favoris, log-loss 0,6024 → 0,5941 (−8,3 ‰ ; −14,7 ‰ depuis juin 2026). Avec les qualifications en plus : gain plus petit (−6,4 ‰), non retenu. Joueuses fiables (15 matchs ou plus sur 12 mois) : 117 → 342.</td></tr>\n<tr><td>❌ Face-à-face</td><td>Rejeté (voir plus bas).</td></tr>"),
        ("<b>Retenu (v0.57, A_T_P seulement pour l'instant).</b>", "<b>Retenu (A_T_P v0.57, WTA v0.58).</b>"),
        ("<tr><td>✅ Jeunes et tendance récente (A_T_P)</td>", "<tr><td>✅ Jeunes et tendance récente (A_T_P et WTA)</td>"),
        ("WTA : à retester quand les résultats WTA 125 / ITF seront dans le modèle.", "WTA, retesté avec les résultats WTA 125 / ITF : −0,1 / −0,3 / −1,3 ‰, et −1,0 ‰ en 2026 → retenu aussi (v0.58)."),
        ("<tr><td>v0.57</td><td>", "<tr><td>v0.58</td><td>WTA : résultats WTA 125 et ITF W100/W75 ajoutés (tableaux principaux, 12 derniers mois) → 300 joueuses dans le classement et les pages WTA, modèle nettement plus précis ; jeunes et tendance récente aussi pour la WTA</td></tr>\n<tr><td>v0.57</td><td>")],
}
EXTRA_WTA = {
 "en": [("Our source does not include WTA 125 and ITF events, which is why the ranking covers fewer players than the A_T_P one.",
         "Since December 2025, the main draws of the WTA 125 and ITF W100/W75 events too (results from Matchstat): they move the ratings like the Challengers for the men, but are never used to measure accuracy."),
        ("(15+ matches in the last 12 months, about 115 today)", "(the top 300 of the Seeded ranking, 15+ matches in the last 12 months)"),
        ("The WTA ranking covers about 115 players, because our source does not include WTA 125 and ITF events: fewer players reach the 15 matches needed.",
         "Since v0.58 the WTA 125 and ITF W100/W75 results (main draws, last 12 months) are included, so the WTA ranking covers 300 players, like the men's.")],
 "fr": [("Notre source n'a pas les tournois WTA 125 et ITF : c'est pourquoi le classement compte moins de joueuses que celui de l'A_T_P.",
         "Depuis décembre 2025, aussi les tableaux principaux des WTA 125 et des ITF W100/W75 (résultats Matchstat) : ils font bouger les notes comme les Challengers chez les hommes, mais ne servent jamais à mesurer la précision."),
        ("(15 matchs ou plus sur 12 mois, environ 115 aujourd'hui)", "(le top 300 du classement Seeded, 15 matchs ou plus sur 12 mois)"),
        ("Le classement WTA compte environ 115 joueuses, car notre source n'inclut pas les tournois WTA 125 et ITF : moins de joueuses atteignent les 15 matchs nécessaires.",
         "Depuis la v0.58, les résultats WTA 125 et ITF W100/W75 (tableaux principaux, 12 derniers mois) sont inclus : le classement WTA compte 300 joueuses, comme chez les hommes.")],
}

# Point 8b (v0.59) : textes qui ne s'affichent QUE quand l'incertitude est active (seeded_model.UNC_ON), pour que rien
# ne change sur le site tant que Cyrus n'a pas validé l'aperçu.
EXTRA_UNC = {
 "en": [("<tr><td>❌ Head-to-head</td><td>Rejected (see below).</td></tr>",
         "<tr><td>✅ How sure each rating is (WTA)</td><td><b>Kept (v0.59, WTA only).</b> A rating built on few recent matches, or after a long break, is less reliable. The percentages of a match now move a little towards 50% when one of the two players has played little over the last 12 months (WTA 125 and ITF included) or is coming back after a break, an idea borrowed from the Glicko rating. The favourite never changes, only how sure we are. Settings learned each year on the six previous seasons only. Log-loss −0.9 / −0.6 / −1.5 ‰ (2012-17 / 2018-22 / 2023-26) and −2.2 ‰ in 2026, while relearning the overall softening alone gives −0.1 / 0.0 / −0.1 ‰. In return, percentages between regular players get a little firmer (the overall softening goes from 0.81 to 0.94, then is adjusted player by player). A_T_P: nothing regular (players who come back or play little are not harder to predict), not used.</td></tr>\n"
         "<tr><td>❌ Serve-and-return model blended in</td><td>Set aside (December 2026). Predict a match from the share of points won on serve and on return, then blend it with the Seeded Rating. Alone it is clearly worse than the Seeded Rating. A_T_P: nothing regular once blended. WTA: a small extra gain on top of the uncertainty above (−0.7 / −0.4 / −0.8 ‰, −0.4 ‰ in 2026), but it sometimes changes the favourite, needs serve statistics that our WTA 125 / ITF results do not have, and a much heavier calculation everywhere on the site. Not worth it for now.</td></tr>\n"
         "<tr><td>❌ Head-to-head</td><td>Rejected (see below).</td></tr>"),
        ("On the WTA, 10 rating points apart now means about 67% (instead of 70%).</td></tr>",
         "On the WTA, 10 rating points apart now means about 67% (instead of 70%). Since v0.59 this softening also depends on how sure each rating is (see “How sure each rating is”).</td></tr>"),
        ("<tr><td>v0.58</td><td>", "<tr><td>v0.59</td><td>WTA: the percentages now take into account how sure each rating is (few recent matches or a long break → more cautious percentages, well-established ratings a little firmer); more accurate model</td></tr>\n<tr><td>v0.58</td><td>")],
 "fr": [("<tr><td>❌ Face-à-face</td><td>Rejeté (voir plus bas).</td></tr>",
         "<tr><td>✅ Fiabilité de chaque note (WTA)</td><td><b>Retenu (v0.59, WTA seulement).</b> Une note bâtie sur peu de matchs récents, ou après une longue absence, est moins sûre. Les pourcentages d'un match se rapprochent maintenant un peu de 50 % quand une note repose sur peu de matchs sur les 12 derniers mois (WTA 125 et ITF compris) ou suit une longue pause, une idée reprise du classement Glicko. Le favori ne change jamais, seulement notre degré de certitude. Réglages appris chaque année sur les six saisons d'avant seulement. Log-loss −0,9 / −0,6 / −1,5 ‰ (2012-17 / 2018-22 / 2023-26) et −2,2 ‰ en 2026, alors que réapprendre seulement l'adoucissement général donne −0,1 / 0,0 / −0,1 ‰. En échange, les pourcentages deviennent un peu plus nets quand les deux notes sont bien établies (l'adoucissement général passe de 0,81 à 0,94, puis est ajusté joueur par joueur). A_T_P : rien de régulier (un retour de pause ou un manque de matchs n'y rend pas les matchs plus durs à prévoir), non utilisé.</td></tr>\n"
         "<tr><td>❌ Modèle service / retour en mélange</td><td>Mis de côté (décembre 2026). Prévoir un match à partir de la part des points gagnés au service et au retour, puis le mélanger avec le Seeded Rating. Seul, il est nettement moins bon que le Seeded Rating. A_T_P : rien de régulier une fois mélangé. WTA : un petit gain en plus de la fiabilité ci-dessus (−0,7 / −0,4 / −0,8 ‰, −0,4 ‰ en 2026), mais il change parfois le favori, demande des statistiques de service que nos résultats WTA 125 / ITF n'ont pas, et un calcul bien plus lourd partout sur le site. Pas rentable pour l'instant.</td></tr>\n"
         "<tr><td>❌ Face-à-face</td><td>Rejeté (voir plus bas).</td></tr>"),
        ("Sur la WTA, 10 points d'écart valent maintenant environ 67 % (au lieu de 70 %).</td></tr>",
         "Sur la WTA, 10 points d'écart valent maintenant environ 67 % (au lieu de 70 %). Depuis la v0.59, cet adoucissement dépend aussi de la fiabilité de chaque note (voir « Fiabilité de chaque note »).</td></tr>"),
        ("<tr><td>v0.58</td><td>", "<tr><td>v0.59</td><td>WTA : les pourcentages tiennent maintenant compte de la fiabilité de chaque note (peu de matchs récents ou longue pause → pourcentages plus prudents, notes bien établies un peu plus nettes) ; modèle plus précis</td></tr>\n<tr><td>v0.58</td><td>")],
}

V06813 = {"en": "<tr><td>v0.68.13</td><td>Davis Cup 2027: 3 more venues (Varaždin for Croatia–Germany, Hillerød for Denmark–Korea, the Monte-Carlo Country Club, on clay, for Monaco–Belgium)</td></tr>",
          "fr": "<tr><td>v0.68.13</td><td>Coupe Davis 2027 : 3 lieux de plus (Varaždin pour Croatie–Allemagne, Hillerød pour Danemark–Corée, le Monte-Carlo Country Club, sur terre battue, pour Monaco–Belgique)</td></tr>"}
V06812 = {"en": "<tr><td>v0.68.12</td><td>Withdrawals show up faster: from mid-January 2027, current draws are read again up to three times a day instead of once (main tour first); if a source reply comes back empty, the previous draw is kept</td></tr>",
          "fr": "<tr><td>v0.68.12</td><td>Forfaits plus vite à jour : à partir de mi-janvier 2027, les tableaux en cours sont relus jusqu'à trois fois par jour au lieu d'une (circuit principal d'abord) ; si la source renvoie une réponse vide, le tableau précédent est gardé</td></tr>"}
V06811 = {"en": "<tr><td>v0.68.11</td><td>Fix: in the draws, two players with the same initial and surname are no longer mixed up (Leylah Fernandez was shown as Lya Fernandez in Brisbane on 1 January); flags updated for Potapova (Austria), Kasatkina (Australia) and Rakhimova (Uzbekistan)</td></tr>",
          "fr": "<tr><td>v0.68.11</td><td>Correctif : dans les tableaux, deux joueurs avec la même initiale et le même nom ne sont plus confondus (Leylah Fernandez était affichée « Lya Fernandez » à Brisbane le 1er janvier) ; drapeaux à jour pour Potapova (Autriche), Kasatkina (Australie) et Rakhimova (Ouzbékistan)</td></tr>"}
V06810 = {"en": "<tr><td>v0.68.10</td><td>Fix: in draws with first-round byes, half of the seeds could be missing (Brisbane WTA on 1 January, for about an hour); a draw that does not add up is no longer shown</td></tr>",
          "fr": "<tr><td>v0.68.10</td><td>Correctif : dans les tableaux avec des exemptions au 1er tour, la moitié des têtes de série pouvait manquer (Brisbane dames le 1er janvier, pendant environ une heure) ; un tableau incohérent n'est plus affiché</td></tr>"}
V0689 = {"en": "<tr><td>v0.68.9</td><td>Draws: Challenger 125 events are followed too (Bengaluru, Canberra…), and draws that are not out yet are checked again during the day, not only at night</td></tr>",
         "fr": "<tr><td>v0.68.9</td><td>Tableaux : les Challengers 125 sont suivis aussi (Bangalore, Canberra…), et les tableaux pas encore tirés sont redemandés dans la journée, plus seulement la nuit</td></tr>"}
V0688 = {"en": "<tr><td>v0.68.8</td><td>Fix: one unreadable figure in the source match statistics no longer blocks the nightly update (that match is left out of the serve and return rankings only)</td></tr>",
         "fr": "<tr><td>v0.68.8</td><td>Correctif : un chiffre illisible dans les statistiques de match de la source ne bloque plus la mise à jour de nuit (ce match est seulement laissé de côté dans les classements service et retour)</td></tr>"}
V0687 = {"en": "<tr><td>v0.68.7</td><td>Davis Cup 2027: 8 more official venues (Tokyo, Jihlava, Florianópolis, Neuquén, Caen, Vršac, Adelaide, Bengaluru); our chances now use the announced surface (clay in Argentina and Brazil) instead of always hard court</td></tr>",
         "fr": "<tr><td>v0.68.7</td><td>Coupe Davis 2027 : 8 lieux officiels de plus (Tokyo, Jihlava, Florianópolis, Neuquén, Caen, Vršac, Adélaïde, Bangalore) ; nos chances utilisent maintenant la surface annoncée (terre battue en Argentine et au Brésil) au lieu du dur partout</td></tr>"}
V0686 = {"en": "<tr><td>v0.68.6</td><td>Past tournaments: correct start dates again (our source now dates every match, which had shifted some tournaments by 1 to 4 days); a tournament starting on a Sunday is listed in the week that follows</td></tr>",
         "fr": "<tr><td>v0.68.6</td><td>Tournois passés : dates de début de nouveau justes (notre source date maintenant chaque match, ce qui avait décalé certains tournois de 1 à 4 jours) ; un tournoi qui commence un dimanche est classé dans la semaine qui suit</td></tr>"}
V0685 = {"en": "<tr><td>v0.68.5</td><td>Calendar: 2027 Challengers up to the week of 5 April (62 events, official ATP version of 9 December 2026), previously up to 1 February; WTA Calendar: first 2027 WTA 125 tournaments (official WTA calendar), with a “WTA 125” filter</td></tr>",
         "fr": "<tr><td>v0.68.5</td><td>Calendrier : Challengers 2027 jusqu'à la semaine du 5 avril (62 tournois, version officielle ATP du 9 décembre 2026), contre le 1er février avant ; calendrier WTA : premiers WTA 125 de 2027 (calendrier officiel WTA), avec un filtre « WTA 125 »</td></tr>"}
V0684 = {"en": "<tr><td>v0.68.4</td><td>Match dates: since 25 December our match source (TennisMyLife) gives the real day of every ATP match, so the catch-up through Matchstat stops; its daily quota now goes to player profiles (about 30 a night)</td></tr>",
         "fr": "<tr><td>v0.68.4</td><td>Dates des matchs : depuis le 25 décembre, notre source (TennisMyLife) donne le vrai jour de chaque match ATP ; le rattrapage via Matchstat s'arrête et son quota quotidien va aux fiches joueurs (environ 30 par nuit)</td></tr>"}
V0683 = {"en": "<tr><td>v0.68.3</td><td>Billie Jean King Cup 2027: the 7 Qualifiers ties (9–10 April, draw of 21 December) with our chances, and the Finals moved to the USA in the Calendar; Davis Cup: Great Britain–Peru venue (London, Copper Box Arena, 5–6 February)</td></tr>",
         "fr": "<tr><td>v0.68.3</td><td>Billie Jean King Cup 2027 : les 7 rencontres des qualifications (9-10 avril, tirage du 21 décembre) avec nos chances, et les Finales passées aux États-Unis dans le Calendrier ; Coupe Davis : lieu de Grande-Bretagne–Pérou (Londres, Copper Box Arena, 5-6 février)</td></tr>"}
V0682 = {"en": "<tr><td>v0.68.2</td><td>Player profiles (age, height, plays, coach…): extended to the 300 WTA players (previously 150), and up to about 30 a night once the match-date catch-up is finished (12 before)</td></tr>",
         "fr": "<tr><td>v0.68.2</td><td>Fiches joueurs (âge, taille, jeu, entraîneur…) : étendues aux 300 joueuses WTA (150 avant), et jusqu'à environ 30 par nuit dès que le rattrapage des dates des matchs est fini (12 avant)</td></tr>"}
V0681 = {"en": "<tr><td>v0.68.1</td><td>Matches page: when a tournament should be over but the result has not arrived yet, its match shows as “Result pending” (no longer “Upcoming”, nor as Match of the day)</td></tr>",
         "fr": "<tr><td>v0.68.1</td><td>Page Matchs : quand un tournoi devrait être fini mais que le résultat n'est pas encore arrivé, le match s'affiche en « Résultat en attente » (plus en « À jouer », ni en « match du jour »)</td></tr>"}
V068 = {"en": "<tr><td>v0.68</td><td>Home page: the “Last 12 Grand Slams” card is replaced by a rotating card (Next Grand Slam, Hot / cold, Match of the day, Stat of the day): a different one on each visit, dots or a swipe to see the others</td></tr>",
        "fr": "<tr><td>v0.68</td><td>Accueil : la carte « 12 derniers Grands Chelems » est remplacée par une carte qui tourne (Prochain Grand Chelem, En forme / en panne, Le match du jour, Le chiffre du jour) : une différente à chaque visite, des points ou un glissement du doigt pour voir les autres</td></tr>"}
V067 = {"en": "<tr><td>v0.67</td><td>Audience measurement with Cloudflare Web Analytics: no cookie, nothing stored in your browser, no individual tracking (see Privacy)</td></tr>",
        "fr": "<tr><td>v0.67</td><td>Mesure d'audience avec Cloudflare Web Analytics : aucun cookie, rien d'enregistré dans ton navigateur, aucun suivi individuel (voir Confidentialité)</td></tr>"}
V066 = {"en": "<tr><td>v0.66</td><td>TennisMyLife data now used under licence: credit “Tennis data provided by TennisMyLife” with a link on every page, in the Methodology and on the About page</td></tr>",
        "fr": "<tr><td>v0.66</td><td>Données TennisMyLife désormais utilisées sous licence : crédit « Tennis data provided by TennisMyLife » avec un lien sur chaque page, dans la Méthodologie et sur la page À propos</td></tr>"}
V065 = {"en": "<tr><td>v0.65</td><td>A player who drops out of the Seeded top 300 keeps his page (same address, still updated every night, marked “outside the top 300”), listed at the bottom of the A-Z page</td></tr>",
        "fr": "<tr><td>v0.65</td><td>Un joueur qui sort du top 300 Seeded garde sa page (même adresse, toujours mise à jour chaque nuit, mention « hors top 300 »), listée en bas de la page de A à Z</td></tr>"}
V064 = {"en": "<tr><td>v0.64</td><td>New <b>Past tournaments</b> page (link at the end of the Draws row and on the Record page): every finished tournament with winner, finalist, final score and full draw, by week, with season, category, surface and search filters; scores in the Draw tab now line up set by set</td></tr>",
        "fr": "<tr><td>v0.64</td><td>Nouvelle page <b>Tournois passés</b> (lien au bout de la ligne des Tableaux et sur la page Bilan) : tous les tournois terminés avec vainqueur, finaliste, score de la finale et tableau complet, par semaine, avec filtres saison, catégorie, surface et recherche ; les scores de l'onglet Tableau sont alignés set par set</td></tr>"}
V063 = {"en": "<tr><td>v0.63</td><td>Clearer Draws page: tournaments as a single row of chips (finished ones folded, kept 2 weeks), a new <b>Draw</b> tab with every score (sets, tie-breaks, retirements, match length) and our chances for the matches to come, then <b>What if?</b> on its own tab</td></tr>",
        "fr": "<tr><td>v0.63</td><td>Page Tableaux plus claire : les tournois en pastilles sur une ligne (terminés repliés, gardés 2 semaines), un nouvel onglet <b>Tableau</b> avec tous les scores (sets, tie-breaks, abandons, durée) et nos chances pour les matchs à venir, puis <b>Et si ?</b> dans son propre onglet</td></tr>"}
V062 = {"en": "<tr><td>v0.62</td><td>A real page for every player, readable by Google (seeded-tennis.com/players/…, /fr/joueurs/…, WTA too): rating, ranks, surfaces, 12-month record, latest matches; A-Z list at the bottom of every page</td></tr>",
        "fr": "<tr><td>v0.62</td><td>Une vraie page pour chaque joueur et chaque joueuse, lisible par Google (seeded-tennis.com/fr/joueurs/…, /players/…, WTA aussi) : note, rangs, surfaces, bilan 12 mois, derniers matchs ; liste de A à Z en bas de chaque page</td></tr>"}
V061 = {"en": "<tr><td>v0.61</td><td>Lighter site: shorter menu (Archives from the Record page, Methodology in the footer), shorter top bar, clearer “Biggest movers” box on mobile, shorter calendar intro, smaller ad boxes on mobile</td></tr>",
        "fr": "<tr><td>v0.61</td><td>Site allégé : menu plus court (Archives depuis la page Bilan, Méthodologie en bas de page), bande du haut raccourcie, encadré « Plus fortes évolutions » lisible sur mobile, intro du Calendrier raccourcie, encadrés pub plus discrets sur mobile</td></tr>"}
V060 = {"en": "<tr><td>v0.60</td><td>Arrows in the ranking: ▲ green = places gained, ▼ red = places lost in the Seeded ranking over the last 7 days (also on the home page and player pages)</td></tr>",
        "fr": "<tr><td>v0.60</td><td>Flèches dans le classement : ▲ vert = places gagnées, ▼ rouge = places perdues dans le classement Seeded sur les 7 derniers jours (aussi sur l'accueil et les pages joueurs)</td></tr>"}

# 3) passage au féminin, comme le site (règles de build_site.py), plus les pronoms de la Méthodologie
_FEM_EN = [(r"Slams &amp; Masters( 1000)?", "Slams &amp; WTA 1000"), (r"Masters 1000", "WTA 1000"), (r"\bATP\b", "WTA"),
           (r"\bhim\b", "her"), (r"\bhis\b", "her"), (r"\bhe\b", "she"), (r"\bHe\b", "She"), (r"\bhimself\b", "herself")]
_FEM_FR = [(r"Grands Chelems et Masters( 1000)?", "Grands Chelems et WTA 1000"), (r"Masters 1000", "WTA 1000"),
           (r"\bl'ATP\b", "la WTA"), (r"\bL'ATP\b", "La WTA"), (r"\bATP\b", "WTA"),
           (r"où il y arrive", "où elle y arrive"), (r"s'il est encore là, c'est qu'il est en forme", "si elle est encore là, c'est qu'elle est en forme"),
           (r"reste-t-il n°1", "reste-t-elle n°1"),
           (r"Un joueur lancé", "Une joueuse lancée"), (r"\(affiché à part\)", "(affichée à part)"),
           (r"est-il mieux noté", "est-elle mieux notée"), (r"Certains joueurs y sont bien meilleurs", "Certaines joueuses y sont bien meilleures"),
           (r"le mieux classé\b", "la mieux classée"), (r"un autre joueur", "une autre joueuse"), (r"du joueur", "de la joueuse"),
           (r"\b([Tt])on joueur\b", r"\1a joueuse"), (r"\b([Ss])on favori\b", r"\1a favorite"), (r"au joueur", "à la joueuse"),
           (r"\bLe joueur\b", "La joueuse"), (r"\ble joueur\b", "la joueuse"), (r"\bUn joueur\b", "Une joueuse"), (r"\bun joueur\b", "une joueuse"),
           (r"\b([Cc])haque joueur\b", r"\1haque joueuse"), (r"\bjoueurs\b", "joueuses"), (r"\bJoueurs\b", "Joueuses"), (r"\bjoueur\b", "joueuse"),
           (r"\bLe favori\b", "La favorite"), (r"\ble favori\b", "la favorite"), (r"\bun favori\b", "une favorite"), (r"\b([Ff])avoris\b", r"\1avorites"),
           (r"\b([Ff])avori\b", r"\1avorite"), (r"\bdu vainqueur\b", "de la gagnante"), (r"\bLe vainqueur\b", "La gagnante"),
           (r"\ble vainqueur\b", "la gagnante"), (r"\b([Vv])ainqueur\b", lambda m: ("G" if m.group(1) == "V" else "g") + "agnante"),
           (r"\binactif\b", "inactive"), (r"\bblessé\b", "blessée"), (r"\bsurestimé\b", "surestimée"), (r"\bclassé\b", "classée"),
           (r"\bles jeunes joueuses\b", "les jeunes joueuses"),
           # pronoms : seulement dans les tournures de la Méthodologie (relu à la main)
           (r"qu'il n'a pas joué", "qu'elle n'a pas joué"), (r"tant qu'il n'a pas joué", "tant qu'elle n'a pas joué"),
           (r"tant que le joueur n'a pas rejoué", "tant que la joueuse n'a pas rejoué"), (r"dès qu'il rejoue", "dès qu'elle rejoue"),
           (r"s'il est encore là, il est en forme", "si elle est encore là, elle est en forme"), (r"le rang qu'il avait", "le rang qu'elle avait"),
           (r"Pourquoi un joueur est-il mieux noté", "Pourquoi une joueuse est-elle mieux notée"),
           (r"reste-t-il n°1 alors qu'il", "reste-t-elle n°1 alors qu'elle"), (r"Le badge « inactif »", "Le badge « inactive »"),
           (r"chance que Seeded donnait à ta joueuse", "chance que Seeded donnait à ta joueuse"),
           (r"ce que le joueur gagnerait", "ce que la joueuse gagnerait"), (r"Pour être classé :", "Pour être classée :"),
           (r"comment</b> une joueuse gagne ses points", "comment</b> une joueuse gagne ses points"),
           (r"Seeded joue toujours sa favorite", "Seeded joue toujours sa favorite")]


def _fem(text, lang):
    """Passe le texte au féminin, sauf l'historique des versions (il décrit le site, pas une joueuse)."""
    import re
    cut = text.find("<h2>11.")
    head, tail = (text[:cut], text[cut:]) if cut > 0 else (text, "")
    for a, b in (_FEM_FR if lang == "fr" else _FEM_EN):
        head = re.sub(a, b, head)
    return (head + tail).replace("A_T_P", "ATP")


def render(lang, f, tour="atp"):
    """Remplit les chiffres (venant du backtest : outputs/facts.json ou facts_wta.json) dans le texte EN ou FR."""
    fr = lang == "fr"
    wta = tour == "wta"
    pc = lambda v: (f"{v:.1f}".replace(".", ",") + " %") if fr else f"{v:.1f}%"
    nb = lambda v: f"{v:,}".replace(",", " " if fr else ",")
    t3 = f["top3"]
    if fr:
        top3 = (f"Le vainqueur de chacun des {t3['n']} derniers Grands Chelems était dans notre top 3 avant le tournoi."
                if t3["in_top3"] == t3["n"] else
                f"Le vainqueur était dans notre top 3 avant le tournoi pour {t3['in_top3']} des {t3['n']} derniers Grands Chelems.")
    else:
        top3 = (f"The champion of each of the last {t3['n']} Grand Slams was in our pre-tournament top 3."
                if t3["in_top3"] == t3["n"] else
                f"The champion was in our pre-tournament top 3 at {t3['in_top3']} of the last {t3['n']} Grand Slams.")
    vals = {"n_matches_en": nb(f["n_matches_total"] // 1000 * 1000) + "+", "n_matches_fr": nb(f["n_matches_total"] // 1000 * 1000),
            "test_years": f"{f['first_test_year']}–{f['last_year']}", "test_years_fr": f"{f['first_test_year']}-{f['last_year']}",
            "acc_main": pc(f["main"]["seeded"]), "n_main": nb(f["main"]["n"]), "acc_atp": pc(f["main"]["atp"]),
            "acc_slam": pc(f["slams"]["seeded"]), "acc_slam_atp": pc(f["slams"]["atp"]),
            "top3_en": top3, "top3_fr": top3, "n_calib": f["n_slams_calib"]}
    text = FR if fr else EN
    if wta:
        for a, b in WTA_PATCH[lang]:
            assert a in text, ("phrase WTA introuvable", lang, a[:60])
            text = text.replace(a, b)
    import seeded_model as _sm
    if _sm.WTA_EXTRA:                               # v0.58 : seulement quand les WTA 125/ITF sont dans le modèle
        for a, b in EXTRA_ALL[lang] + (EXTRA_WTA[lang] if wta else []):
            assert a in text, ("phrase v0.58 introuvable", lang, a[:60])
            text = text.replace(a, b, 1)
        if _sm.UNC_ON:                              # v0.59 : seulement quand le point 8b est actif
            for a, b in EXTRA_UNC[lang]:
                assert a in text, ("phrase v0.59 introuvable", lang, a[:60])
                text = text.replace(a, b, 1)
            text = text.replace("<tr><td>v0.59</td><td>", V06813[lang] + "\n" + V06812[lang] + "\n" + V06811[lang] + "\n" + V06810[lang] + "\n" + V0689[lang] + "\n" + V0688[lang] + "\n" + V0687[lang] + "\n" + V0686[lang] + "\n" + V0685[lang] + "\n" + V0684[lang] + "\n" + V0683[lang] + "\n" + V0682[lang] + "\n" + V0681[lang] + "\n" + V068[lang] + "\n" + V067[lang] + "\n" + V066[lang] + "\n" + V065[lang] + "\n" + V064[lang] + "\n" + V063[lang] + "\n" + V062[lang] + "\n" + V061[lang] + "\n" + V060[lang] + "\n<tr><td>v0.59</td><td>", 1)   # points 12 et 11
    text = text.format(**vals)
    return _fem(text, lang) if wta else text.replace("A_T_P", "ATP")
