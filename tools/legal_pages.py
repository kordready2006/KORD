"""Writes the legal pages (privacy, terms, cookies, copyright, about, community rules) with one shared header and footer.

  python3 tools/legal_pages.py

These are plain-English DRAFTS written from what the code does. They are not legal advice. Anything only the owner
knows is marked [[FILL IN: ...]]; search for that marker before publishing.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPDATED = "December 7, 2026"
NAME = "Delicious Deals"
WHO = "[[FILL IN: legal name of the person or company that runs Delicious Deals]]"
EMAIL = "[[FILL IN: contact email address]]"
PAGES = [("privacy.html", "Privacy Policy"), ("terms.html", "Terms of Service"), ("cookies.html", "Cookie Policy"),
         ("rules.html", "Community Rules"), ("copyright.html", "Copyright and Reporting"), ("about.html", "About and Contact")]

CSS = """/* Shared styles for the legal pages. Same paper, ink and rust as the app; fonts are served from this site. */
@font-face { font-family: "Fraunces"; font-style: normal; font-weight: 600 700; font-display: swap; src: url("fonts/fraunces-latin.woff2") format("woff2"); }
@font-face { font-family: "Inter"; font-style: normal; font-weight: 400 700; font-display: swap; src: url("fonts/inter-latin.woff2") format("woff2"); }
* { box-sizing: border-box; }
body { margin: 0; background: #FFFDFA; color: #16100C; font: 400 16px/1.6 "Inter", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }
.skip { position: absolute; left: -999px; top: 0; background: #16100C; color: #FFFDFA; padding: 10px 14px; z-index: 5; }
.skip:focus { left: 8px; top: 8px; }
header, main, footer { max-width: 680px; margin: 0 auto; padding: 0 20px; }
header { padding-top: 20px; }
main { padding-bottom: 32px; }
h1 { font: 700 34px/1.1 "Fraunces", Georgia, serif; letter-spacing: -.015em; margin: 18px 0 6px; border-bottom: 3px double #16100C; padding-bottom: 14px; }
h2 { font: 700 22px/1.2 "Fraunces", Georgia, serif; margin: 30px 0 8px; }
h3 { font: 700 17px/1.3 "Inter", system-ui, sans-serif; margin: 20px 0 6px; }
a { color: #9A3015; }
a:focus-visible, button:focus-visible { outline: 3px solid #9A3015; outline-offset: 2px; }
.draft { background: #FBE9E4; color: #5E1C0C; border: 1px solid #B23B1D; border-radius: 8px; padding: 10px 14px; font-weight: 600; }
.fill { background: #FFF1B8; padding: 0 3px; border-radius: 3px; font-weight: 600; }
.wrap { overflow-x: auto; }
table { border-collapse: collapse; width: 100%; font-size: 14.5px; }
th, td { text-align: left; vertical-align: top; border: 1px solid #D9D0C5; padding: 8px 10px; }
th { background: #F6F1EA; }
.wrap:focus-visible { outline: 3px solid #9A3015; outline-offset: 2px; }
code { background: #F6F1EA; padding: 1px 5px; border-radius: 4px; font-size: .92em; overflow-wrap: anywhere; }
footer { border-top: 1px solid #16100C; padding-top: 16px; padding-bottom: 40px; font-size: 14px; }
footer ul { list-style: none; margin: 0; padding: 0; display: flex; flex-wrap: wrap; gap: 6px 18px; }
footer p { color: #5F5852; margin: 12px 0 0; }
"""


def fill(text):
    """Highlight every [[FILL IN: ...]] marker so it cannot be missed on the page."""
    out, rest = "", text
    while "[[FILL IN" in rest:
        a = rest.index("[[FILL IN")
        b = rest.index("]]", a) + 2
        out += rest[:a] + '<span class="fill">' + rest[a:b] + "</span>"
        rest = rest[b:]
    return out + rest


def page(fname, title, body):
    nav = "".join('<li><a href="%s"%s>%s</a></li>' % (f, ' aria-current="page"' if f == fname else "", t) for f, t in PAGES)
    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light">
<title>{title} · {NAME}</title>
<link rel="stylesheet" href="legal.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header><p><a href="./">← Back to {NAME}</a></p></header>
<main id="main">
<h1>{title}</h1>
<p class="draft">Draft. This page was written from how the app works, not by a lawyer. Have a lawyer review it before launch.</p>
<p>Last updated: {UPDATED}</p>
{fill(body)}
</main>
<footer><nav aria-label="Legal pages"><ul>{nav}</ul></nav>
<p>{NAME} is independent. It is not affiliated with, sponsored by or endorsed by Ohio University, Miami University, The Ohio State University or any restaurant listed.</p></footer>
</body>
</html>
"""
    open(os.path.join(ROOT, fname), "w").write(html)


PRIVACY = f"""
<h2>Who we are</h2>
<p>{NAME} is run by {WHO}. It lists food deals and menus near three Ohio campuses and lets members rate dishes, comment, post and add photos. Contact: {EMAIL}.</p>

<h2>What we collect, and why</h2>
<div class="wrap" tabindex="0" role="region" aria-label="What we collect"><table>
<tr><th>What</th><th>When</th><th>Why</th><th>Who can see it</th></tr>
<tr><td>Email address and password</td><td>When you create an account</td><td>To sign you in and to send verification and password-reset emails</td><td>Only us. Your password is stored by Supabase in hashed form; we cannot read it</td></tr>
<tr><td>Display name</td><td>When you create an account</td><td>Shown beside what you post</td><td>Everyone</td></tr>
<tr><td>Your school</td><td>When you pick it</td><td>To show the right deals</td><td>Only us</td></tr>
<tr><td>That you confirmed you are 13 or older and agreed to the Terms and this policy, and when</td><td>At sign-up</td><td>To keep a record of your agreement</td><td>Only us</td></tr>
<tr><td>Dish ratings (1 to 10)</td><td>When you rate</td><td>To work out scores and standings</td><td>Scores are public as averages. Your member page publicly lists the restaurants you rated and your ten highest-rated dishes</td></tr>
<tr><td>Comments and Wire posts</td><td>When you post</td><td>To show them to other students</td><td>Everyone at your school (posts are hidden from anyone you block or who blocks you)</td></tr>
<tr><td>Photos you add</td><td>When you upload</td><td>To show the dish, the post or the restaurant</td><td>Everyone. See "Photos" below</td></tr>
<tr><td>Who you follow and who you block; follower counts</td><td>When you follow or block</td><td>The Friends page and blocking</td><td>Counts are public. Who you blocked is not shown to anyone</td></tr>
<tr><td>Reports you send</td><td>When you report something</td><td>Moderation</td><td>Only us</td></tr>
<tr><td>When you made each new rating</td><td>When you rate</td><td>To enforce the limit on new ratings per 12 hours</td><td>Only you (as a count) and us</td></tr>
<tr><td>Which restaurant pages were opened: your account ID if signed in, otherwise a random ID made on your device; once per restaurant per day</td><td>When you open a restaurant</td><td>To count views without counting refreshes</td><td>Only us, as totals</td></tr>
<tr><td>Taps on a restaurant's Order online or Website button: the school, the restaurant and a random one-time ID</td><td>When you tap</td><td>To count how many visits the app sends to restaurants</td><td>Only us, as totals</td></tr>
<tr><td>Perks you unlock or redeem</td><td>When you do</td><td>So a perk can be used once</td><td>Only you and us</td></tr>
</table></div>
<p>We do not ask for your real name, phone number, student ID, date of birth, precise location or payment details.</p>

<h2>What stays on your device</h2>
<p>Your points, badges, streak, demo orders, the name you type on a demo order, your optional profile picture and your school choice are kept in your browser's storage and are not sent to us. Your sign-in session is also kept there. The <a href="cookies.html">Cookie Policy</a> lists every key.</p>

<h2>Photos</h2>
<p>Before a photo leaves your phone, the app redraws it at a smaller size and saves a fresh copy. This removes the hidden details cameras add, including location, time and device model. Only the fresh copy is uploaded. Photos are public to anyone with their link, so do not upload photos with people's faces or anything private.</p>

<h2>Who we share it with</h2>
<ul>
<li><strong>Supabase</strong> hosts our database, sign-in system and photo storage. It processes everything listed above on our behalf and sees your IP address when the app talks to it. Data location: [[FILL IN: region of the Supabase project, shown in the Supabase dashboard under Project Settings]].</li>
<li><strong>GitHub Pages</strong> serves the app's files and sees your IP address and browser type when you load it.</li>
<li><strong>Restaurants and other sites you choose to open.</strong> When you tap a link to a restaurant's website or ordering page, that site sees your visit. We add <code>utm_source=kord</code> to those links so the restaurant can tell the visit came from this app. Directions and "Look it up" links open Google Maps or Google Search. Nothing is sent to these sites until you tap.</li>
</ul>
<p>We do not sell personal information, show advertising or use analytics or tracking services. The app's fonts are served from our own site.</p>

<h2>How long we keep it</h2>
<p>We keep your account and what you posted until you delete it or delete your account. There is no automatic deletion schedule yet. View and tap counts are kept as rows without a time limit. Supabase may keep backups for a period it sets: [[FILL IN: backup retention for your Supabase plan]]. Server logs kept by Supabase and GitHub follow their own policies.</p>

<h2>Your choices</h2>
<ul>
<li><strong>Remove a rating:</strong> open the dish and tap your score again.</li>
<li><strong>Delete a comment, photo or post:</strong> use the Delete link beside it.</li>
<li><strong>Delete your account:</strong> open the You tab, tap Delete account and type DELETE. This permanently removes your login, profile, ratings, comments, posts, photos (including the files), follows, blocks, reports and perk records from our database.</li>
<li><strong>Clear what is on your device:</strong> sign out, or clear this site's data in your browser settings.</li>
<li><strong>Ask us anything about your data,</strong> or ask for a copy or a correction: {EMAIL}.</li>
</ul>

<h2>Children</h2>
<p>{NAME} is for college students. You must be 13 or older to make an account, and sign-up asks you to confirm that. We do not knowingly collect information from children under 13. If you believe a child under 13 has an account, contact us and we will delete it.</p>

<h2>Security</h2>
<p>Connections use HTTPS. Database tables cannot be read or changed directly by the app's public key; every change goes through a function that checks who is signed in. No system is perfectly secure. If we learn of a breach that affects your personal information, we will tell you as the law requires.</p>

<h2>Changes</h2>
<p>If we change this policy we will update the date at the top. If a change is significant we will say so in the app.</p>
"""

TERMS = f"""
<p>These terms are an agreement between you and {WHO} ("we", "us"), who runs {NAME}. By creating an account or using the app you agree to them and to the <a href="privacy.html">Privacy Policy</a> and <a href="rules.html">Community Rules</a>. If you do not agree, do not use the app.</p>

<h2>Who can use it</h2>
<p>You must be 13 or older. If you are under 18, use the app only with a parent's or guardian's permission. Some listings mention bars and alcohol; you are responsible for following the law on alcohol where you are.</p>

<h2>Your account</h2>
<ul>
<li>Give a real email address and keep your password to yourself. You are responsible for what happens under your account.</li>
<li>One account per person. Do not use an account to pretend to be someone else or a business.</li>
<li>You can delete your account at any time from the You tab.</li>
<li>We may suspend or remove an account that breaks these terms or the Community Rules.</li>
</ul>

<h2>What you post</h2>
<p>You keep ownership of your ratings, comments, posts and photos. By posting them you give us a free, worldwide, non-exclusive licence to store, resize, display and share them in the app, on its website and in its app-store listings and promotion, for as long as they stay posted. When you delete something or your account, we stop showing it, though copies may remain in backups for a time.</p>
<p>You promise that what you post is yours to post: photos you took yourself, and reviews of food you actually ate.</p>

<h2>What is not allowed</h2>
<ul>
<li>Fake, paid or incentivised reviews, or rating a restaurant you own, work for or are paid by without saying so.</li>
<li>Harassment, hate, threats or bullying, including of restaurant staff.</li>
<li>Sexual, violent or illegal content.</li>
<li>Photos you did not take or do not have the right to use, and photos of people who have not agreed.</li>
<li>Private information about anyone.</li>
<li>Spam, advertising, or using scripts or bots to post, rate or collect data from the app.</li>
</ul>
<p>We may hide or remove anything, and we act on reports. See <a href="copyright.html">Copyright and Reporting</a> for how to report something.</p>

<h2>Deals, menus and prices</h2>
<p>We collect deals, menus, prices and ingredient lists from restaurants' own websites, menus and other public sources. Each deal links to where we found it. <strong>Restaurants change their deals, hours, prices and recipes without telling us, and listings may be out of date or wrong.</strong> Always confirm with the restaurant before you go, and check ingredients with the restaurant yourself if you have an allergy or dietary need. Do not rely on the app for allergen information.</p>
<p>Photos marked "Example photo" show that kind of food, not that restaurant's dish.</p>

<h2>Not affiliated</h2>
<p>{NAME} is independent. It is not affiliated with, sponsored by or endorsed by any restaurant or university it lists unless a listing clearly says otherwise. Restaurant, product and school names belong to their owners and are used only to identify them.</p>

<h2>Ordering, points, perks and the membership</h2>
<p>Ordering in the current version is a demonstration. No payment is taken, no order is sent to a restaurant, and the prices, tax and fee shown are illustrations. The "Plus" membership is also a demonstration and charges nothing. Points, badges and rewards have no cash value and can be changed or removed. If a perk is offered, the restaurant offering it decides whether to honour it.</p>

<h2>No warranty</h2>
<p>The app is provided "as is" and "as available", without warranties of any kind, to the extent the law allows. We do not promise it will be accurate, uninterrupted or error-free.</p>

<h2>Limit of liability</h2>
<p>To the extent the law allows, we are not liable for indirect, incidental or consequential losses arising from your use of the app, including relying on a listing, deal or review, or for what other members post. [[FILL IN: liability cap and exact wording, to be set by your lawyer]]. Some places do not allow these limits, so they may not apply to you.</p>

<h2>Governing law</h2>
<p>These terms are governed by the laws of [[FILL IN: state, probably Ohio]], and disputes will be handled in the courts of [[FILL IN: county and state]].</p>

<h2>Changes</h2>
<p>We may change these terms. We will update the date at the top, and if a change is significant we will say so in the app. Using the app after a change means you accept it.</p>

<h2>Contact</h2>
<p>{EMAIL}</p>
"""

COOKIES = f"""
<h2>The short version</h2>
<p><strong>{NAME} does not set any cookies.</strong> It uses no analytics, advertising or tracking tools, and loads nothing from other companies' servers except our own database host. It does keep a few items in your browser's storage so the app works. They are listed below.</p>

<h2>What is stored in your browser</h2>
<div class="wrap" tabindex="0" role="region" aria-label="What is stored in your browser"><table>
<tr><th>Name</th><th>Type</th><th>What it holds</th><th>Why</th><th>How long</th></tr>
<tr><td><code>kord.auth</code></td><td>Local storage</td><td>Your sign-in session: access token, refresh token, account ID, email</td><td>Keeps you signed in. Strictly necessary</td><td>Until you sign out or delete your account</td></tr>
<tr><td><code>kord.prefs</code></td><td>Local storage</td><td>The school and tab you last used</td><td>Opens the app where you left it</td><td>Until you sign out or clear site data</td></tr>
<tr><td><code>kord.user</code></td><td>Local storage</td><td>Points, badges, streak, demo orders, the name typed on a demo order, an optional profile picture, items you reported or marked "Looks right", and a random device ID</td><td>Runs the rewards and demo-order features on your device, and counts restaurant views once per day when you are signed out</td><td>Until you clear site data</td></tr>
<tr><td><code>kord.reloaded</code></td><td>Session storage</td><td>The version number last reloaded to</td><td>Stops the app reloading twice after an update</td><td>Until you close the tab</td></tr>
<tr><td><code>kord-v3</code></td><td>Cache storage (service worker)</td><td>Copies of the app's own files</td><td>Lets the app open when the connection drops</td><td>Until the next update or you clear site data</td></tr>
</table></div>
<p>The names start with "kord" because that was the app's working name.</p>

<h2>Why there is no cookie banner</h2>
<p>Consent banners are for cookies and similar storage that are not needed to provide the service, such as analytics and advertising. Everything above is used only to run features you asked for, on your own device, and none of it is shared with advertisers or used to track you across sites. If we ever add analytics or advertising, we will ask first.</p>

<h2>Other sites</h2>
<p>Links to restaurants, Google Maps and other sites open those sites, which may set their own cookies. Our database host, Supabase, receives requests from the app but the app does not use cookies with it.</p>

<h2>Clearing it</h2>
<p>Sign out to remove your session. To remove everything, clear this site's data in your browser settings.</p>
"""

RULES = f"""
<p>These rules cover everything you post on {NAME}: ratings, comments, photos and posts on The Wire. You agree to them before your first post. They are part of the <a href="terms.html">Terms of Service</a>.</p>
<h2>The rules</h2>
<ol>
<li><strong>Be honest.</strong> Rate and review only food you actually ate, at places you actually went.</li>
<li><strong>Be kind.</strong> No harassment, hate, threats or bullying, including of restaurant staff.</li>
<li><strong>Keep it clean.</strong> Nothing sexual, violent or illegal.</li>
<li><strong>No spam, ads or fake reviews.</strong> Do not post for a restaurant you own, work for or are paid by without saying so, and do not accept anything in exchange for a rating.</li>
<li><strong>Only post photos you took yourself,</strong> with no people in them unless they said yes.</li>
<li><strong>No private information</strong> about anyone.</li>
</ol>
<h2>Reporting and blocking</h2>
<p>Every comment, photo and post has a Report link, and every dish and deal page has "Report a problem". Something you report is hidden for you at once and is reviewed by us. A comment or post is hidden for everyone after three members report it, and a photo after two, until we review it. You can block any member from their page or from one of their posts; you will stop seeing their posts and they can no longer follow you.</p>
<h2>What happens when rules are broken</h2>
<p>We may hide or remove anything that breaks these rules and may suspend or remove accounts that keep breaking them.</p>
<h2>Contact</h2>
<p>{EMAIL}</p>
"""

COPYRIGHT = f"""
<h2>Report something in the app</h2>
<p>The fastest way to report a comment, photo or post is the <strong>Report</strong> link beside it. To report a dish, a deal, its ratings or a member, use "Report a problem" on that page. Reports go to the people who run {NAME}.</p>

<h2>Report by email</h2>
<p>You can also write to {EMAIL}. Tell us what it is, where it is (the school, restaurant and dish, or the member's name) and what is wrong with it. Use this for anything urgent, such as threats or private information.</p>

<h2>Copyright complaints (DMCA notices)</h2>
<p>If you believe something on {NAME} copies your work without permission, send a notice to our copyright contact:</p>
<p>[[FILL IN: name of the designated copyright agent]]<br>[[FILL IN: postal address for copyright notices]]<br>[[FILL IN: email address for copyright notices]]<br>[[FILL IN: phone number, if you want to list one]]</p>
<p>A notice should include:</p>
<ol>
<li>your name and contact details;</li>
<li>the work you say was copied;</li>
<li>where the copy is on {NAME}, clearly enough for us to find it;</li>
<li>a statement that you believe in good faith the use is not authorised by the owner, its agent or the law;</li>
<li>a statement, under penalty of perjury, that the notice is accurate and that you are the owner or are authorised to act for the owner;</li>
<li>your physical or electronic signature.</li>
</ol>
<p>When we receive a complete notice we remove or disable the material and tell the member who posted it, where we can. That member may send a counter-notice if they believe the removal was a mistake. We may remove the accounts of members who repeatedly post infringing material.</p>

<h2>If you run a restaurant</h2>
<p>Menus, prices and deals on {NAME} are collected from your own public pages. If a listing is wrong or out of date, or you would like your restaurant removed, write to {EMAIL} and we will fix or remove it.</p>

<h2>Photo credits</h2>
<p>Photos marked "Example photo" are public-domain or Creative Commons Attribution works from Wikimedia Commons. Each one's author, licence and source is listed in the app under You, then Sources and credits.</p>
"""

ABOUT = f"""
<h2>What this is</h2>
<p>{NAME} collects food deals and menus near Ohio University, Miami University and The Ohio State University, and lets students rate dishes out of 10, comment, post and add photos. It is a student-built project.</p>

<h2>Who runs it</h2>
<p>Legal name: {WHO}<br>
Type of business: [[FILL IN: for example sole proprietor or LLC, and the state it is registered in, if any]]<br>
Location: [[FILL IN: city and state]]<br>
Mailing address: [[FILL IN: mailing address, or remove this line if you do not want to publish one]]</p>

<h2>Contact</h2>
<p>General questions, corrections and privacy requests: {EMAIL}<br>
Copyright notices: see <a href="copyright.html">Copyright and Reporting</a>.</p>

<h2>What it is not</h2>
<p>{NAME} is independent. It is not affiliated with, sponsored by or endorsed by Ohio University, Miami University, The Ohio State University or any restaurant listed. Ordering in the app is a demonstration: no payment is taken and no order is sent to a restaurant.</p>

<h2>Where the information comes from</h2>
<p>Deals link to the page they came from. Menus, ingredients, choices and add-on prices were read from each restaurant's own menu. Details change, so confirm with the restaurant. The full list of sources and photo credits is in the app under You, then Sources and credits.</p>
"""

if __name__ == "__main__":
    open(os.path.join(ROOT, "legal.css"), "w").write(CSS)
    for fname, title, body in [("privacy.html", "Privacy Policy", PRIVACY), ("terms.html", "Terms of Service", TERMS), ("cookies.html", "Cookie Policy", COOKIES),
                               ("rules.html", "Community Rules", RULES), ("copyright.html", "Copyright and Reporting", COPYRIGHT), ("about.html", "About and Contact", ABOUT)]:
        page(fname, title, body)
    print("wrote", len(PAGES), "pages and legal.css")
