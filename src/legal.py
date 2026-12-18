# Point 4f (préparation des pubs) : pages « À propos », « Mentions légales » et « Politique de confidentialité ».
# Pages statiques bilingues (blocs data-mlang, affichés par renderMethod selon la langue).
# L'adresse e-mail n'est jamais écrite en clair : liens <a class="mailto"> remplis en JS (fillMail).
# À METTRE À JOUR quand la pub (AdSense), les stats d'audience ou l'affiliation seront activées.

UPDATED = {"fr": "4 décembre 2026", "en": "4 December 2026"}

ABOUT = {
"fr": """
<h1>À propos de Seeded</h1>
<p><b>Seeded, c'est le tennis en chiffres.</b> Un site indépendant, créé et tenu par Cyrus Alborzi, passionné de tennis basé en France.</p>
<h2>Ce qu'on fait</h2>
<ul>
<li>Une note pour chaque joueur et chaque joueuse, par surface (le <b>Seeded Rating</b>), calculée à partir de tous leurs matchs.</li>
<li>Les chances de chaque match et de chaque tableau, mises à jour au fil des résultats, sur le circuit ATP (Challengers compris) et WTA.</li>
<li>Un simulateur « Et si ? », un comparateur de matchs, un calendrier, des fiches joueurs et un concours pour battre le modèle.</li>
</ul>
<h2>Nos principes</h2>
<ul>
<li><b>Notre propre modèle.</b> Les cotes des bookmakers ne servent jamais à le régler : elles sont seulement affichées à côté, pour information.</li>
<li><b>Pas de triche après coup.</b> Chaque pronostic est enregistré avant le match et archivé (page Archives), avec son historique public sur GitHub.</li>
<li><b>Tout est expliqué.</b> La page Méthodologie détaille le calcul, ce qui marche et ce qui a été testé puis rejeté.</li>
</ul>
<h2>À savoir</h2>
<p>Seeded n'est affilié ni à l'ATP, ni à la WTA, ni à l'ITF. Nos chiffres sont des estimations statistiques : <b>ce n'est pas un conseil de pari.</b></p>
<p>Données : résultats de TennisMyLife, sous licence (<a href="https://tennismylife.org" target="_blank" rel="noopener">Tennis data provided by TennisMyLife</a>) ; classements officiels, fiches joueurs et tableaux : Matchstat ; probabilités moyennes des bookmakers : The Odds API.</p>
<p>Une question, une idée, un partenariat ? Écris-nous : <a class="mailto"></a>.</p>
""",
"en": """
<h1>About Seeded</h1>
<p><b>Seeded is tennis by the numbers.</b> An independent site, created and run by Cyrus Alborzi, a tennis fan based in France.</p>
<h2>What we do</h2>
<ul>
<li>A rating for every player, by surface (the <b>Seeded Rating</b>), built from all their matches.</li>
<li>Win chances for every match and every draw, updated as results come in, on the ATP (Challengers included) and WTA tours.</li>
<li>A "What if?" simulator, a match predictor, a calendar, player pages and a contest to beat the model.</li>
</ul>
<h2>Our principles</h2>
<ul>
<li><b>Our own model.</b> Bookmaker odds are never used to tune it: they are only shown next to ours, for information.</li>
<li><b>No cheating after the fact.</b> Every prediction is saved before the match and archived (Archives page), with a public history on GitHub.</li>
<li><b>Everything is explained.</b> The Methodology page details the maths, what works and what was tested and dropped.</li>
</ul>
<h2>Good to know</h2>
<p>Seeded is not affiliated with the ATP, the WTA or the ITF. Our numbers are statistical estimates: <b>this is not betting advice.</b></p>
<p>Data: results from TennisMyLife, under licence (<a href="https://tennismylife.org" target="_blank" rel="noopener">Tennis data provided by TennisMyLife</a>); official rankings, player cards and draws: Matchstat; average bookmaker probabilities: The Odds API.</p>
<p>A question, an idea, a partnership? Write to us: <a class="mailto"></a>.</p>
""",
}

LEGAL = {
"fr": """
<h1>Mentions légales</h1>
<h2>Éditeur du site</h2>
<p>seeded-tennis.com est édité à titre personnel par <b>Cyrus Alborzi</b>.<br>Contact : <a class="mailto"></a><br>Directeur de la publication : Cyrus Alborzi.</p>
<h2>Hébergeur</h2>
<p>GitHub, Inc. (service GitHub Pages)<br>88 Colin P. Kelly Jr. Street, San Francisco, CA 94107, États-Unis<br>Téléphone : +1 415 735 4488 · github.com</p>
<h2>Propriété intellectuelle</h2>
<p>Les textes, notes Seeded, graphiques, visuels et le logo Seeded sont la propriété de l'éditeur. Les noms des tournois, des joueurs et les marques citées appartiennent à leurs titulaires respectifs. Les sources de données sont citées en bas de chaque page.</p>
<h2>Responsabilité</h2>
<p>Les informations du site sont données à titre indicatif. Les probabilités sont des estimations statistiques et peuvent se tromper : elles ne constituent pas un conseil de pari. Les jeux d'argent sont interdits aux mineurs.</p>
<h2>Signaler un contenu</h2>
<p>Pour signaler une erreur ou un contenu, écris à <a class="mailto"></a> ou utilise le bouton « Ton avis ».</p>
<p class="meta">Mise à jour : __UPD__.</p>
""",
"en": """
<h1>Legal notice</h1>
<h2>Publisher</h2>
<p>seeded-tennis.com is published privately by <b>Cyrus Alborzi</b>.<br>Contact: <a class="mailto"></a><br>Publication director: Cyrus Alborzi.</p>
<h2>Host</h2>
<p>GitHub, Inc. (GitHub Pages)<br>88 Colin P. Kelly Jr. Street, San Francisco, CA 94107, USA<br>Phone: +1 415 735 4488 · github.com</p>
<h2>Intellectual property</h2>
<p>The texts, Seeded ratings, charts, images and the Seeded logo belong to the publisher. Tournament names, player names and trademarks belong to their respective owners. Data sources are credited at the bottom of every page.</p>
<h2>Liability</h2>
<p>Information on this site is provided for guidance only. Probabilities are statistical estimates and can be wrong: they are not betting advice. Gambling is for adults only.</p>
<h2>Report content</h2>
<p>To report a mistake or any content, write to <a class="mailto"></a> or use the "Your feedback" button.</p>
<p class="meta">Last updated: __UPD__.</p>
""",
}

PRIVACY = {
"fr": """
<h1>Politique de confidentialité</h1>
<p><b>En bref :</b> pas de compte, pas de publicité, pas d'outil de mesure d'audience et aucun cookie publicitaire pour l'instant. On garde le strict minimum pour que le site fonctionne.</p>
<h2>Qui est responsable ?</h2>
<p>Cyrus Alborzi, éditeur du site. Contact : <a class="mailto"></a>.</p>
<h2>Ce qui reste dans ton navigateur</h2>
<p>Quelques réglages sont enregistrés dans le stockage local de ton navigateur (pas de cookie) : la langue choisie, le fait d'avoir déjà vu le bouton « Ton avis », et, si tu joues au concours, un identifiant anonyme et ton pseudo. Tu peux les effacer à tout moment dans les réglages de ton navigateur.</p>
<h2>Le concours « Battez le modèle »</h2>
<p>Si tu participes, ton pseudo, ton identifiant anonyme, tes pronostics et tes ligues sont enregistrés chez Supabase (serveurs dans l'Union européenne, en Irlande). Ton pseudo, ton classement et tes pronostics sont visibles par les autres joueurs (les pronostics seulement une fois le match commencé). Aucun nom ni e-mail n'est demandé. Tu peux demander la suppression de tes données par e-mail.</p>
<h2>Le formulaire « Ton avis »</h2>
<p>Il est géré par Tally (Tally BV, Belgique ; données stockées dans l'Union européenne). On reçoit ton message, son type (idée, bug…), la page et la langue d'où tu écris, et ton e-mail seulement si tu le donnes. Ils servent uniquement à te répondre et à améliorer le site.</p>
<h2>Les e-mails</h2>
<p>Les messages envoyés à notre adresse de contact sont reçus dans une boîte Gmail (Google). On les garde le temps nécessaire pour te répondre.</p>
<h2>L'hébergement</h2>
<p>Le site est hébergé par GitHub Pages, qui peut enregistrer l'adresse IP des visiteurs pour la sécurité du service (voir la déclaration de confidentialité de GitHub). Pour afficher le concours, ton navigateur contacte aussi Supabase (Union européenne), qui voit alors ton adresse IP technique.</p>
<h2>La mesure d'audience</h2>
<p>Pour savoir combien de personnes visitent le site, on utilise Cloudflare Web Analytics (Cloudflare, Inc., États-Unis). Aucun cookie n'est déposé, rien n'est enregistré dans ton navigateur et Cloudflare ne suit pas les visiteurs un par un : on voit seulement des chiffres globaux (pages vues, visites, pays, type d'appareil, site d'où l'on arrive). Pour envoyer ces chiffres, ton navigateur contacte Cloudflare, qui voit alors ton adresse IP technique.</p>
<h2>Tes droits</h2>
<p>Tu peux demander l'accès, la correction ou la suppression de tes données, ou t'opposer à leur utilisation, en écrivant à <a class="mailto"></a>. Tu peux aussi saisir la CNIL (cnil.fr).</p>
<h2>Et plus tard ?</h2>
<p>Si on ajoute de la publicité, cette page sera mise à jour avant, et un bandeau te demandera ton accord avant tout cookie publicitaire.</p>
<p class="meta">Mise à jour : __UPD__.</p>
""",
"en": """
<h1>Privacy policy</h1>
<p><b>In short:</b> no account, no advertising, no audience tracking and no advertising cookies for now. We keep the bare minimum for the site to work.</p>
<h2>Who is responsible?</h2>
<p>Cyrus Alborzi, publisher of the site. Contact: <a class="mailto"></a>.</p>
<h2>What stays in your browser</h2>
<p>A few settings are saved in your browser's local storage (no cookies): the language you chose, whether you have already seen the "Your feedback" button and, if you play the contest, an anonymous ID and your nickname. You can delete them at any time in your browser settings.</p>
<h2>The "Beat the model" contest</h2>
<p>If you play, your nickname, anonymous ID, picks and leagues are stored with Supabase (servers in the European Union, in Ireland). Your nickname, ranking and picks are visible to other players (picks only once the match has started). No name or e-mail is asked. You can ask us by e-mail to delete your data.</p>
<h2>The "Your feedback" form</h2>
<p>It is run by Tally (Tally BV, Belgium; data stored in the European Union). We receive your message, its type (idea, bug…), the page and language you write from, and your e-mail only if you give it. It is only used to answer you and improve the site.</p>
<h2>E-mails</h2>
<p>Messages sent to our contact address are received in a Gmail (Google) inbox. We keep them as long as needed to answer you.</p>
<h2>Hosting</h2>
<p>The site is hosted by GitHub Pages, which may log visitors' IP addresses for the security of the service (see GitHub's privacy statement). To show the contest, your browser also contacts Supabase (European Union), which then sees your IP address.</p>
<h2>Audience measurement</h2>
<p>To know how many people visit the site, we use Cloudflare Web Analytics (Cloudflare, Inc., United States). No cookie is set, nothing is stored in your browser and Cloudflare does not track visitors individually: we only see overall figures (page views, visits, country, device type, referring site). To send these figures, your browser contacts Cloudflare, which then sees your IP address.</p>
<h2>Your rights</h2>
<p>You can ask to access, correct or delete your data, or object to its use, by writing to <a class="mailto"></a>. You can also contact your data protection authority (in France: the CNIL, cnil.fr).</p>
<h2>And later?</h2>
<p>If we add advertising, this page will be updated first, and a banner will ask for your consent before any advertising cookie.</p>
<p class="meta">Last updated: __UPD__.</p>
""",
}


def pages():
    """Les 3 pages (#about, #legal, #privacy), chacune avec un bloc par langue."""
    out = []
    for pid, src in (("about", ABOUT), ("legal", LEGAL), ("privacy", PRIVACY)):
        blocks = "".join(f'<div class="mt lg-page" data-mlang="{l}">{src[l].replace("__UPD__", UPDATED[l])}</div>' for l in ("en", "fr"))
        out.append(f'<div class="page" id="p-{pid}">{blocks}</div>')
    return "\n".join(out)
