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
