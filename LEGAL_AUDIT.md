# Legal and accessibility audit

Branch `legal-hardening`. Written by an AI assistant, not a lawyer. The legal pages are drafts.
The app is shown to users as "Delicious Deals" (renamed from KORD on 2026-12-05); the repository, storage keys and database keep the old name.

## Phase 1: Inventory (taken before any change)

### 1.1 Personal data

| Data | Where it comes from | Where it is kept | Who can see it |
| --- | --- | --- | --- |
| Email, password | Sign-up form | Supabase Auth (`auth.users`); password stored hashed by Supabase | Admins can search accounts by email in the dashboard; never shown to other users |
| Display name | Sign-up form | `profiles.username` | Public |
| School | Chosen after sign-in | `profiles.town`, and `kord.prefs` on the phone | Stored on the profile; not shown on member pages |
| Dish ratings (1 to 10) | Rating buttons | `ratings` (account id, school, restaurant, dish, score, times) | Scores are public as averages; each member's rated restaurants and top dishes are public on their member page |
| Comments | Comment box | `comments` (account id, display name, text, time) | Public |
| Dish photos, post photos, restaurant cover photos | File picker | Supabase Storage bucket `dish-photos`, in a folder named after the account id | Public by link |
| Photo metadata (EXIF, GPS) | The photo file | Not kept: every upload is redrawn on a canvas in the browser and re-encoded as JPEG, which drops all metadata (verified in Phase 9) | Nobody |
| Wire posts | Post box | `posts` | Public to the school; hidden from and to blocked accounts |
| Follows, blocks | Member pages | `follows`, `blocks` | Follower and following counts are public; who blocked whom is not |
| Reports | Report links | `comment_reports`, `photo_reports`, `post_reports` | Admins |
| Rating timestamps | Each new rating | `vote_log` (12-hour limit) | Nobody; the member sees their own count |
| Restaurant views | Opening a restaurant | `place_views` (account id, or a random device id when signed out; one row per day) | Admin totals only |
| Order and website taps | Order online / Website buttons | `order_clicks` (random device id, school, restaurant) | Admin totals only |
| Perk unlocks and redemptions | Perk buttons | `perk_unlocks` | Admin totals; the member |
| Community-rules acceptance time | First post | `profiles.rules_accepted_at` | Nobody |
| IP address, user agent | Every request | Not stored by the app. Seen and logged by Supabase, GitHub Pages and (before this audit) Google Fonts under their own policies | Those providers |
| Points, badges, streak, demo orders, profile picture, name for an order | Using the app | `kord.user` in the browser's localStorage only | Stays on the phone |
| Sign-in session | Signing in | `kord.auth` in localStorage (access token, refresh token, account id, email) | Stays on the phone |

Browser storage: `kord.prefs`, `kord.user`, `kord.auth` (localStorage), `kord.reloaded` (sessionStorage, self-update guard), and the service worker cache `kord-v3`. **No cookies are set by the app** (`document.cookie` is never used; Supabase is called with a bearer token, not cookies).

### 1.2 Supabase tables and Row Level Security

RLS is ON for every table. Phones never write to tables directly; they read a few views and call functions that check `auth.uid()`.

| Table | Holds | Policies |
| --- | --- | --- |
| `ratings`, `comments`, `comment_reports`, `order_clicks` | see above | none (no direct access) |
| `photos`, `photo_reports`, `photo_likes` | dish photos and their reports and "Looks right" taps | none |
| `profiles` | one row per account | select allowed, but only columns `id, username, town, created_at` are granted; `is_admin` and `rules_accepted_at` are not readable |
| `settings`, `vote_log`, `place_views`, `perk_unlocks`, `admin_log` | settings, limits, counts | none |
| `feature_flags`, `merch`, `place_photos` | public configuration | select for everyone |
| `perks` | deals unlocked by rating | select for live rows only |
| `posts`, `post_reports`, `follows`, `blocks`, `notifications` | community | none |
| Storage `dish-photos` | image files | public read by link; signed-in accounts may add, list and delete only inside their own folder; JPEG only, 1.5 MB |

Findings:
- **No `service_role` key anywhere in the repository.** The client uses the publishable key only.
- Public views (`dish_scores`, `dish_comments`, `dish_photos`, `place_standings`) run with the owner's rights on purpose, to publish aggregates from private tables. Supabase's linter reports this as "security definer view". It is intended; each view exposes only non-identifying columns.
- **Gap:** a member could not delete their own comment or dish photo (only posts and ratings). Fixed in Phase 2.
- **Gap:** `log_order` and `log_view` accept calls from signed-out visitors with no rate limit, so view and click counts can be inflated. Low risk; noted.
- `username_taken` lets anyone test whether a display name exists. Low risk; display names are public anyway.
- Email confirmation is currently switched OFF in the Supabase dashboard (owner's choice for friend testing). Anyone can register with an email they do not own.

### 1.3 Third-party requests

| Request | Purpose | Data it receives | Cookies |
| --- | --- | --- | --- |
| `kordready2006.github.io` (GitHub Pages) | Serves the site | IP address, user agent | none set |
| `rclzmnmbostubsbztcmm.supabase.co` (Supabase) | Accounts, ratings, comments, photos | Everything in 1.1, IP address | none (bearer tokens) |
| `fonts.googleapis.com`, `fonts.gstatic.com` (Google Fonts) | Web fonts | IP address, user agent, referring page | none, but Google logs the request. **Removed in Phase 3 (fonts are now self-hosted)** |
| `maps.googleapis.com` Street View | Storefront pictures | Would send the restaurant address and visitor IP to Google | Not active: no key is configured, so no request is made |

No analytics, no advertising or social pixels, no iframes, no embedded maps or video, no CDN-hosted scripts. Links that leave the site (restaurant websites, ordering pages, Google Maps and Google Search links, Wikimedia source pages, school websites in data) are plain links; nothing loads from them until tapped. Outbound restaurant links carry `utm_source=kord&utm_medium=app&utm_campaign=deals`.

### 1.4 Forms

| Form | Fields | Sent to |
| --- | --- | --- |
| Create account | display name, email, password | Supabase Auth `signup` |
| Sign in | email, password | Supabase Auth `token` |
| Forgot password | email | Supabase Auth `recover` (Supabase sends the email) |
| Set new password | password | Supabase Auth `user` |
| Delete account | the word DELETE | `my_photo_paths`, Storage delete, `delete_account` |
| Rate a dish | score | `rate_dish` |
| Comment | text | `add_comment` |
| Add a photo (dish, post, restaurant cover) | image file | Storage upload, then `add_photo` / `add_post` / `admin_set_place_photo` |
| Wire post | text, optional photo | `add_post` |
| Report, block, follow, "Looks right" | none | the matching function |
| Demo order (options, quantity, note, name, pickup time) | text and choices | nowhere: kept in the browser only |
| Search boxes (deals, restaurants, menu), add-a-dish | text | nowhere: used in the browser only |
| Admin forms (perks, merch, switches, vote limit, find user) | text | `admin_*` functions, which check the admin flag in the database |

### 1.5 Images, logos and icons

| Set | Count | Source | Used by the app? |
| --- | --- | --- | --- |
| `stock/` | 174 | Wikimedia Commons, public domain / CC0 / CC BY only (no BY-SA, NC or ND). Title, author, licence and source page in `data/stock_photos.json`, shown under Sources and credits | Yes, labelled "Example photo" |
| `icons/` | 4 | Drawn for this project (letters DD on a coloured square) | Yes |
| Emoji tiles | n/a | System emoji font | Yes |
| User uploads | varies | Members and admins | Yes |
| `photos/` | 341 | **Scraped from restaurant websites** | No (rights switch is off), but **published in the public repository** |
| `logos/spots/` | 618 | **Scraped restaurant logos** | No, but published in the repository |
| `logos/schools/` | 15 | **University logos** | No, but published in the repository |

### 1.6 Money, payments, deals and promotions

- **No real payments.** "Demo order" builds an order in the browser, shows tax (7.25%) and a "service fee" ($0.50 under $10, otherwise $1.00), and never charges or sends anything. It is labelled demo at each step.
- "Delicious Deals Plus, $3.99 a month" is a demo switch that charges nothing.
- Points, levels, badges and two "rewards" (fee waiver, $1 off) exist only in the browser and apply only to demo orders.
- Perks: admin-created offers that unlock after a number of ratings and can be redeemed once. None exist yet.
- Merch: a list of items with outside "View" links. None exist yet.
- Deals: 89 restaurant deals at three schools, each with a source link; some with a source date.

---

# Results

## 1. What changed, by phase

**Phase 2: data minimisation and security**
- Sign-up now has two boxes, both unticked by default and both required: "I am 13 or older" and "I agree to the Terms of Service and Privacy Policy" (with links). The answer is recorded on the profile with a timestamp. Accounts made before this change are asked once, on their next visit, and cannot continue until they answer.
- Members can delete their own comments and dish photos (they could already delete posts and remove ratings). The photo file is removed from storage as well.
- A member's school is no longer readable through the public key.
- Order-button taps are counted with a fresh random ID each time, so they cannot be linked to a phone or to each other.
- Photo metadata: no change was needed. Every upload path (dish photo, post photo, restaurant cover, profile picture) already redraws the image on a canvas and uploads the re-encoded copy, which carries no EXIF or GPS data.
- Account deletion already existed; it now also clears reports the member filed.
- Collected fields were already minimal (display name, email, password). Nothing was removed.

**Phase 3: cookies, analytics, embeds**
- Fonts are now served from `fonts/` on the site. The app no longer contacts Google Fonts. Verified: a full click-through contacts only the site's own host (and Supabase when signed in).
- No analytics, pixels, embeds or iframes existed. Nothing to remove. No consent banner added (reasoning in section 4).

**Phase 4: legal pages** (generated by `tools/legal_pages.py`, so header, footer and placeholders stay in sync)
- `privacy.html`, `terms.html`, `rules.html` rewritten; `cookies.html`, `copyright.html`, `about.html` added; shared `legal.css`.
- Footer with all six links on every screen of the app and on every legal page, plus a not-affiliated notice.
- No refund policy: see section 4b.
- My earlier drafts showed a Gmail address as the contact. I replaced it with a placeholder so you choose which address is public.

**Phase 5: user content and honesty**
- Report links: comments, photos and posts already had them. Added "Report a problem with this dish/deal or its ratings" on every dish and deal page and "Report" on member pages, writing to a new `reports` table, with an admin queue and "Mark as handled".
- Unsupported claims rewritten (list in section 3).
- Every deal now shows when it was collected, its source, the date printed on that source if any, and a warning when the source is more than a year old.
- `tools/demo_votes.py` (the script that wrote fake ratings) removed from the repository.

**Phase 6: images**
- Removed from the project: 341 scraped restaurant photos (`photos/`), 618 scraped restaurant logos (`logos/spots/`) and 15 university logos (`logos/schools/`). None were shown by the app, so no in-app swap was needed.
- The 174 stock photos were re-checked: all are public domain, CC0 or CC BY from Wikimedia Commons, each with author, licence and source, credited in the app.

**Phase 7: accessibility**
- Photo-upload controls were `<label>`s that a keyboard could not reach; they are now real buttons.
- Sheets behave as dialogs: the page behind is made inert, focus moves into the dialog, Tab stays inside, Escape closes, focus returns to what opened it.
- Keyboard focus is kept when a screen redraws, and screens are no longer redrawn when nothing changed.
- "Skip to content" link; stronger focus ring; 24px minimum targets on small links; 1-to-10 buttons announce "your score" and wrap on narrow screens.
- Alt text on photos ("Example photo of this kind of food, not from X", "Student photo of Y at X", "Photo of X").
- Locked badges were 2.06:1 contrast; now 6.8:1 with the word "Locked".
- Error messages are focused and announced; required fields are marked.
- Scrollable tables on the legal pages are keyboard-focusable regions.

**Database scripts added** (you run these; I cannot): `server/stage5.sql`, `server/remove_demo_data.sql`.

## 2. Placeholders to fill in

Edit the two constants at the top of `tools/legal_pages.py` (`WHO`, `EMAIL`) and the other markers in that file, then run `python3 tools/legal_pages.py`. The rendered locations:

| File:line | Placeholder |
| --- | --- |
| privacy.html:19, terms.html:18, about.html:22 | legal name of the person or company that runs Delicious Deals |
| privacy.html:19 and :63, terms.html:69, rules.html:33, copyright.html:22 and :39, about.html:28 | contact email address |
| privacy.html:48 | region of the Supabase project |
| privacy.html:55 | backup retention for your Supabase plan |
| terms.html:60 | liability cap and exact wording (lawyer) |
| terms.html:63 | governing-law state (probably Ohio); county and state for disputes |
| copyright.html:26 | designated copyright agent: name, postal address, email, optional phone |
| about.html:23 | type of business and state of registration |
| about.html:24 | city and state |
| about.html:25 | mailing address (or delete the line) |

Placeholders are highlighted in yellow on the pages so they cannot be missed.

## 3. Fake reviews, unsupported claims and risky images

**Fake ratings and comments (HIGH, still live until you act).** The database holds **5,157 ratings and 398 comments written by a script**, not by students, across all 15 original schools. The comments are signed "Demo"; the ratings look like real votes and feed the public scores and standings. I cannot delete rows from the repository. Run `server/remove_demo_data.sql` in the Supabase SQL Editor. It prints counts first and deletes only rows whose account ID starts with `dede0000`, the `zz-test` set-up rows, and three hidden test photos. Seven real accounts have signed up since; their content is untouched.

**Claims rewritten in the app**

| Before | After | Why |
| --- | --- | --- |
| "Every bar, pizza shop and taco spot near your school runs deals for students... We dug them all up" | "Plenty of bars, pizza shops and taco spots near campus run cheap deals... We collect the ones we can find" | Claimed completeness |
| "Is your school here? Then there is a deal near you today." | "Tap in to see what is on today." | Promised a deal every day |
| "Earn free stuff: your ratings unlock perks at places around campus" | "Unlock perks: ratings count toward perks when a restaurant offers one" | No perk exists yet |
| "No card, no catch. Takes 20 seconds." | "No card needed." | Unsupported |
| "Student favorite" label on some restaurants | removed | Set by hand during research, not by votes |
| "Popular near campus / Local favorites in ..." | "Local spots near campus / Independent places in ..." | Not based on any data |
| "Full meal under $8" | "Under $8" | "Full meal" was inferred from wording |
| "Full meals for $9 or less" | "Menu items priced at $9 or less... prices can change" | Same |

No "#1", "trusted by", "guaranteed" or user-count claims were found. The numbers on the welcome screen (campuses, places, deals) are computed from the data.

**Deals with old sources** (still shown, now with a warning; verify or remove):
Courtside Pizza "$1 pizza slices" (source dated 2021); North End "$5 guacamole, queso and salsa trio" (2021), "$5.95 Bobcat Burrito" and "$6.95 quesabirria" (2024-12); Stephen's On Court "75-cent wings on Wing It Wednesday" (2024-04); Adriatico's "Monday and Tuesday night pizza special" (2023-10); Forno "Half-off happy hour pizzas" (2024-04). 33 of 89 deals come from pages with no date at all. Researchers also noticed Condado's and Bodega's sites no longer match their listed deals.

**University names and marks.** The app names Ohio University, Miami University and The Ohio State University and uses their colours and initials on tiles. No logos are shown. A not-affiliated notice is now in every footer, the Terms and the About page. Colours plus initials are low risk but are still each school's identity; "THE Ohio State University" in particular is an aggressively protected mark. A lawyer should confirm naming a school this way is fine.

**Images.** Scraped restaurant photos, restaurant logos and university logos were removed from this branch (see section 8 about git history). Remaining risk: member uploads, which you do not pre-screen.

## 4. Cookie consent decision

**No banner is needed for the app as it stands.**
- The app sets **zero cookies**. It keeps four browser-storage items and a file cache (listed in `cookies.html`).
- `kord.auth` (sign-in session) is strictly necessary. `kord.prefs` and `kord.user` store features the user asked for (their school, points, demo orders) and never leave the device. Nothing is used for advertising, analytics across sites or profiling.
- EU ePrivacy Directive art. 5(3) requires consent for storing or reading information on a device unless it is strictly necessary for a service the user requested. That covers localStorage as well as cookies. The session clearly qualifies; the preference and rewards storage is the debatable part, and regulators generally treat user-interface preferences as exempt. If you ever target EU users, have this confirmed.
- US state privacy laws (California and others) regulate "sale" and "sharing" for advertising and require opt-outs for those. None happens here.
- **What would change the answer:** adding Google Analytics, a Meta pixel, ads, embedded YouTube or maps, or turning on Google Street View (each picture request sends the visitor's IP address to Google; at minimum disclose it, and in the EU put it behind a click).
- First-party counting that does exist: restaurant views (once per account or device per day) and order-button taps (unlinkable). Both are disclosed in the Privacy Policy.

### 4b. Why there is no refund policy
The app takes no payments. "Demo order" and the "Plus" membership charge nothing and send nothing to a restaurant, and say so on screen. A refund policy becomes necessary the day you take real money: paid orders, a real subscription or selling merch yourself. At that point you also need a payment processor's terms, sales-tax handling and an auto-renewal disclosure for any subscription.

## 5. Accessibility results

**axe-core 4.x, WCAG 2.0/2.1/2.2 A and AA rules** (`tools/a11y_check.js`)

| | Screens | Rule violations | Failing elements |
| --- | --- | --- | --- |
| Before | 16 | 5 | 35 (one issue repeated: day buttons whose spoken name did not contain their visible text) |
| After | 19 (three new legal pages) | **0** | **0** |

Screens: welcome, sign-up, sign-in, school picker, deals, restaurant, dish and rating, checkout, order placed, the four other tabs, and each legal page.

**Checks axe cannot do** (`tools/a11y_extra.js`, all passing; the keyboard run was repeated six times)
- Contrast: 1,957 pieces of text on 21 screens measured against the colour actually painted behind them; 0 below 4.5:1 (3:1 for large text). First run found 5 (locked badges at 2.06:1), now fixed.
- Reflow: no sideways scrolling at 400px or 320px wide. First run found 3 screens overflowing at 320px, now fixed.
- Keyboard only: skip link is the first stop; sign-up completed with Tab, typing, Space on both checkboxes and Enter; the missing-age error is focused and announced; school, deal, "Order this deal", flavor choice (Space), "Rate it", score 8 (Enter, announced as "your score"), photo upload through the file picker, comment, delete-own-comment, report form (arrow keys for the reason), Escape returning focus to the opening card, tab bar, sign out, sign in with a wrong password (text error) then the right one.
- Dialogs: page behind is inert; 40 Tab presses stay inside.
- Reduced motion: the sheet animation is off when the system asks for it.

**Not covered, be honest about it**
- No test with a real screen reader (VoiceOver, TalkBack, NVDA). Automated tools catch roughly a third to a half of WCAG issues.
- Text placed over photos (price tags, "Example photo" labels) was excluded from the contrast script; those sit on solid chips, checked by eye only.
- User-written content cannot be checked: a member's photo gets a generic description ("Student photo of X at Y"), not one of what is in the picture.
- Emoji tiles are decorative and hidden from assistive tech.
- Restaurant menus contain abbreviations and all-caps names copied from the source.
- "200% zoom" was tested as narrow viewports, not with browser zoom on a desktop.

## 6. Remaining risks

**High**
1. **Fake ratings and comments are public right now.** Run `server/remove_demo_data.sql`. The FTC's rule on fake reviews (16 CFR Part 465, in force since October 2024) bars creating or disseminating fake consumer reviews, with civil penalties per violation.
2. **Legal pages have unfilled placeholders and no lawyer has read them.** Do not launch with yellow markers showing.
3. **Email verification is off.** Anyone can sign up as someone else's address, and the age and terms record is tied to an unverified email. Turn it back on once you have an email sender that can handle the volume.
4. **Member photos are published without review.** Two reports hide a photo, and you have an admin queue, but illegal or abusive images would be live until then. Check the queue daily, or switch to approve-before-publish.

**Medium**
5. **Menu, price and ingredient data copied from restaurants.** Facts such as prices are not copyrightable, but descriptions are creative text, and some site terms forbid scraping. Ingredient lists also carry allergy risk; the Terms now say not to rely on them. Offer restaurants a removal route (added to the Copyright page).
6. **Stale deals.** A student who shows up for a deal that ended may complain to you or the restaurant. Seven deals have sources more than a year old.
7. **No DMCA agent registered.** Without registration you do not get the safe harbour for member uploads.
8. **Defamation and reviews.** Section 230 shields you for what members write, not for what you write yourself (deal summaries, restaurant blurbs, labels). Keep your own text factual.
9. **University names and colours** (see section 3).
10. **Ohio breach notification** would apply only to narrow data types (see section 7), but a leak of emails and password hashes is still reputationally serious. Supabase holds the data; you hold the duty.
11. **The public repository's history still contains the scraped photos and logos** and the Supabase project address and publishable key (the key is meant to be public; the images are the issue).

**Low**
12. View and click counters can be inflated by anyone; no rate limit.
13. Demo ordering shows prices, tax and a "service fee". It is labelled demo at each step, but someone could still misunderstand. Remove it or keep the labels prominent.
14. Accessibility lawsuits under ADA Title III target websites of all sizes; the automated results are clean but untested with real assistive technology.
15. `username_taken` reveals whether a display name exists.

## 7. Laws that plausibly apply (not legal advice; verify each)

I checked the two Ohio statutes at codes.ohio.gov on 2026-12-07. The rest is from general knowledge and should be confirmed.

- **Ohio breach notification, ORC 1349.19** (https://codes.ohio.gov/ohio-revised-code/section-1349.19). Confirmed in the text: notice to affected Ohio residents "in the most expedient time possible but not later than forty-five days" after discovery; if more than 1,000 residents are affected, also notify the nationwide consumer reporting agencies; the attorney general can investigate and sue. As I read it, "personal information" there means a name combined with a Social Security number, driver's licence or state ID number, or a financial account number with its access code, when not encrypted. This app holds none of those, so the statute may not be triggered by a leak of emails and password hashes. A lawyer should confirm, and notifying users anyway is the decent course.
- **Ohio Data Protection Act, ORC 1354.02** (https://codes.ohio.gov/ohio-revised-code/section-1354.02). Confirmed: a business that maintains a written cybersecurity programme conforming to a recognised framework gets an affirmative defence to certain tort claims after a breach.
- **Ohio comprehensive privacy law:** as far as I know Ohio has not enacted one. Check for new legislation.
- **CCPA/CPRA (California):** applies to for-profit businesses meeting a threshold: roughly $25 million annual revenue (indexed upward), or personal information of 100,000 or more California consumers or households, or half of revenue from selling or sharing personal information. This app meets none. https://oag.ca.gov/privacy/ccpa
- **GDPR:** applies to organisations outside the EU only if they offer goods or services to people in the EU or monitor their behaviour (art. 3(2)). An Ohio campus app does not target the EU; an occasional EU visitor does not trigger it by itself. https://gdpr-info.eu/art-3-gdpr/
- **COPPA:** covers services directed to children under 13 or with actual knowledge of collecting from them. The app is for college students and now asks for 13+ confirmation. A checkbox is a neutral screen, not proof. https://www.ftc.gov/legal-library/browse/rules/childrens-online-privacy-protection-rule-coppa
- **CAN-SPAM:** covers commercial email. Verification and password-reset emails are transactional and exempt from most of it. If you ever email deals or promotions you need a physical postal address and a working unsubscribe in every message. https://www.ftc.gov/business-guidance/resources/can-spam-act-compliance-guide-business
- **Section 230 (47 U.S.C. § 230):** you are generally not treated as the publisher of what members post, and you can moderate in good faith without losing that. It does not cover your own content, federal criminal law or intellectual property claims. https://www.law.cornell.edu/uscode/text/47/230
- **DMCA safe harbour (17 U.S.C. § 512):** protection from copyright damages for member uploads requires a registered agent, a posted policy, acting on notices and a repeat-infringer policy. Registration is online for a small fee and must be renewed every three years. https://www.copyright.gov/dmca-directory/
- **FTC rule on fake reviews, 16 CFR Part 465:** https://www.ftc.gov/legal-library/browse/rules/rule-consumer-reviews-testimonials
- **FTC Act section 5 and Ohio's Consumer Sales Practices Act (ORC 1345):** deceptive claims. Why the marketing copy was toned down.
- **ADA Title III:** courts are split on websites without a physical location, but demand letters are common. WCAG 2.1 AA is the usual benchmark.
- **Open-source licences:** nothing third-party is copied into the shipped app. The two fonts are SIL OFL 1.1 (bundling allowed; licence note in `fonts/README.md`). Stock photos carry their own CC BY credits. Playwright and axe-core are development tools and are not shipped. Capacitor appears in `package.json` for a future iPhone build (MIT).
- **Restaurant menus and scraping:** prices and dish names are facts; descriptions and photos can be copyrighted; some sites' terms prohibit automated collection. Risk is mainly a takedown request.

## 8. For a lawyer before launch
1. All three policies, especially the content licence, the limitation of liability, governing law and whether a class-action or arbitration clause is wanted.
2. Whether "13 or older" is the right floor, given bars and alcohol are listed, or whether it should be 18.
3. Use of the three universities' names and colours.
4. Republishing restaurant menus, descriptions and deals without permission.
5. Whether the checkbox flow forms an enforceable agreement in your state.
6. What entity should own this (the About page asks for one) and whether you need insurance.
7. Breach response plan and whether ORC 1349.19 reaches your data.
8. Anything involving real payments before you switch demo ordering on.

## 9. What I could not do from the repository
- **Run SQL.** `server/stage5.sql` (own-content deletion, age and terms record, reports table, school no longer public) and `server/remove_demo_data.sql`. Until stage 5 runs: Delete links on comments and photos do not appear, the report-a-problem form cannot save, and existing accounts are not asked to confirm age and terms. Nothing breaks in the meantime.
- **Supabase dashboard:** turn email confirmation back on; connect an email sender; look up the project region and backup retention for the Privacy Policy; delete the two test folders in Storage.
- **Register a DMCA agent** with the U.S. Copyright Office.
- **Fill in the placeholders** (section 2).
- **Purge the scraped images from git history.** They are deleted on this branch but remain in earlier commits of a public repository. Removing them needs a history rewrite and force-push (or a fresh repository), which changes every commit and should be your decision.
- **Deploy.** This branch is not the one GitHub Pages publishes from. The site builds (195 files) and passes every test locally. Merging `legal-hardening` into the publishing branch puts it live.
- **Test with a real screen reader and with real students.**
- **Delete real users' content.** None was deleted. Nothing posted by the seven real accounts was reviewed; I have no access to read it.
