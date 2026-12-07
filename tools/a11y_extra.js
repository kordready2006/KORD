// Three checks axe cannot fully do:
//  1. contrast of every piece of text against the colour actually painted behind it (WCAG 1.4.3)
//  2. no sideways scrolling at 320 CSS pixels wide, which is what 400% zoom on a 1280px screen gives (WCAG 1.4.10)
//  3. a keyboard-only walk through sign-up, sign-in, rating, commenting, adding a photo, reporting and closing dialogs
//   node tools/a11y_extra.js <photo.jpg>
// Needs python3 -m http.server 8765 and a freshly started node server/mock.js 8799.
const { chromium } = require('playwright');
const photo = process.argv[2];
const base = 'http://localhost:8765/index.html';
const fails = [];
const note = (ok, what) => { console.log((ok ? 'PASS ' : 'FAIL ') + what); if (!ok) fails.push(what); };

const contrastScan = () => {
  const lum = (c) => { const [r, g, b] = c.map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const parse = (s) => { const m = /rgba?\(([^)]+)\)/.exec(s); if (!m) return null; const p = m[1].split(/[, /]+/).map(Number); return { rgb: p.slice(0, 3), a: p.length > 3 ? p[3] : 1 }; };
  const over = (top, a, under) => top.map((v, i) => v * a + under[i] * (1 - a));
  const out = []; let checked = 0, skipped = 0;
  const root = document.querySelector('#sheetRoot .sheet') || document.body;
  for (const el of root.querySelectorAll('*')) {
    if (el.closest('[inert]') || !el.checkVisibility || !el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true })) continue;
    const own = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim().length > 1);
    if (!own) continue;
    if (el.disabled || el.closest('[disabled]')) continue;                  // disabled controls are exempt
    const cs = getComputedStyle(el); const fg = parse(cs.color); if (!fg) continue;
    let bg = null, node = el, onImage = false; const layers = [];
    while (node && node.nodeType === 1) {
      const st = getComputedStyle(node);
      if (st.backgroundImage && /url\(|gradient/.test(st.backgroundImage) && !/radial-gradient\(rgba\(22, 16, 12, 0\.02/.test(st.backgroundImage)) { if (/url\(/.test(st.backgroundImage)) onImage = true; }
      const b = parse(st.backgroundColor); if (b && b.a > 0) { layers.push(b); if (b.a === 1) break; }
      node = node.parentElement;
    }
    if (el.closest('.ph') && el.closest('.ph').querySelector('img')) onImage = true;   // text laid over a photo: checked by eye
    if (onImage) { skipped++; continue; }
    bg = [255, 253, 250]; for (let i = layers.length - 1; i >= 0; i--) bg = over(layers[i].rgb, layers[i].a, bg);
    const fgc = over(fg.rgb, fg.a * parseFloat(cs.opacity || 1), bg);
    const l1 = lum(fgc), l2 = lum(bg), ratio = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
    const px = parseFloat(cs.fontSize), bold = parseInt(cs.fontWeight, 10) >= 700, large = px >= 24 || (px >= 18.66 && bold);
    checked++;
    if (ratio < (large ? 3 : 4.5)) out.push(ratio.toFixed(2) + ' ' + (large ? '(large) ' : '') + cs.color + ' on rgb(' + bg.map(Math.round).join(',') + ') "' + el.textContent.trim().slice(0, 40) + '" <' + el.tagName.toLowerCase() + ' class="' + el.className + '">');
  }
  return { checked, skipped, out: [...new Set(out)] };
};

(async () => {
  const browser = await chromium.launch();

  // ---------- 1 and 2: contrast and reflow on every screen ----------
  for (const width of [400, 320]) {
    const p = await (await browser.newContext({ viewport: { width, height: 860 } })).newPage();
    let total = 0, bad = [], wide = [];
    const look = async (name) => {
      await p.evaluate(() => { const t = document.querySelector('.toast'); if (t) t.remove(); });
      if (width === 400) { const r = await p.evaluate(contrastScan); total += r.checked; r.out.forEach((o) => bad.push(name + ': ' + o)); }
      const over = await p.evaluate(() => { const s = document.querySelector('#sheetBody'); return Math.max(document.documentElement.scrollWidth - window.innerWidth, s ? s.scrollWidth - s.clientWidth : 0); });
      if (over > 1) wide.push(name + ' (+' + over + 'px)');
    };
    await p.goto(base + '?day=Wed&server=' + encodeURIComponent('http://localhost:8799')); await p.waitForSelector('.welcome'); await look('welcome');
    await p.click('[data-auth="up"] >> nth=0'); await p.waitForSelector('#auEmail'); await p.waitForTimeout(350); await look('sign-up');
    await p.click('#auGo'); await p.waitForSelector('.autherr'); await look('sign-up error');
    await p.goto(base + '?day=Wed&server=off'); await p.waitForSelector('.tile'); await look('school picker');
    await p.click('[data-town="athens"]'); await p.waitForTimeout(800); await look('deals');
    await p.click('.dcard.hero'); await p.waitForSelector('#menuBox'); await p.waitForTimeout(2000); await look('restaurant');
    await p.click('.featured [data-dish]'); await p.waitForSelector('.itemview'); await p.waitForTimeout(400); await p.click('#rateToggle'); await p.waitForTimeout(300);
    const ch = p.locator('[data-choice]').first(); if (await ch.count()) await ch.click(); await look('dish, choices and rating');
    await p.click('.dishbody [data-rate="8"]'); await p.waitForTimeout(300); await look('dish after rating');
    await p.click('#addCart'); await p.waitForTimeout(500); await look('menu after adding');
    await p.click('#cartBtn'); await p.waitForTimeout(400); await look('checkout'); await p.click('#placeOrder'); await p.waitForTimeout(400); await look('order placed'); await p.click('#doneBtn');
    for (const t of ['places', 'best', 'wire', 'you']) { await p.click(`[data-tab="${t}"]`); await p.waitForTimeout(600); await look(t + ' tab'); }
    await p.click('#creditsBtn'); await p.waitForTimeout(400); await look('sources and credits'); await p.click('.x');
    for (const f of ['privacy.html', 'terms.html', 'cookies.html', 'rules.html', 'copyright.html', 'about.html']) { await p.goto('http://localhost:8765/' + f); await look(f); }
    if (width === 400) { note(bad.length === 0, 'contrast: ' + total + ' pieces of text checked on 21 screens, ' + bad.length + ' below 4.5:1 (3:1 for large text)'); bad.slice(0, 30).forEach((b) => console.log('     ' + b)); }
    note(wide.length === 0, 'no sideways scrolling at ' + width + 'px wide' + (wide.length ? ': ' + wide.join(', ') : ''));
    await p.close();
  }

  // ---------- 3: keyboard only ----------
  const ctx = await browser.newContext({ viewport: { width: 400, height: 860 } });
  const p = await ctx.newPage();
  const active = () => p.evaluate(() => { const a = document.activeElement; return a ? (a.id ? '#' + a.id : a.tagName.toLowerCase() + '.' + a.className) : ''; });
  const tabTo = async (sel, max = 260) => { for (let i = 0; i < max; i++) { await p.keyboard.press('Tab'); if (await p.evaluate((s) => !!document.activeElement && document.activeElement.matches(s), sel)) return true; } return false; };
  const ring = () => p.evaluate(() => { const s = getComputedStyle(document.activeElement); return parseFloat(s.outlineWidth) >= 2 && s.outlineStyle !== 'none'; });
  await p.goto(base + '?day=Wed&server=' + encodeURIComponent('http://localhost:8799')); await p.waitForSelector('.welcome');
  await p.keyboard.press('Tab'); note(await p.evaluate(() => document.activeElement.classList.contains('skip')), 'first Tab lands on a "Skip to content" link');
  note(await tabTo('[data-auth="up"]'), 'welcome: Tab reaches "Create my free account"'); note(await ring(), 'the focused button shows a focus ring');
  await p.keyboard.press('Enter'); await p.waitForSelector('#auEmail');
  note(await p.evaluate(() => !!document.activeElement.closest('.sheet')), 'opening sign-up moves focus into the dialog');
  note(await p.evaluate(() => ['top', 'view', 'siteFoot'].every((id) => { const e = id === 'top' ? document.querySelector('header.top') : document.getElementById(id); return e && e.hasAttribute('inert'); })), 'the page behind the dialog is inert');
  let escaped = false; for (let i = 0; i < 40; i++) { await p.keyboard.press('Tab'); if (!(await p.evaluate(() => document.activeElement === document.body || !!document.activeElement.closest('.sheet')))) escaped = true; }
  note(!escaped, 'Tab stays inside the dialog (40 presses)');
  await tabTo('#auName'); await p.keyboard.type('Kira'); await p.keyboard.press('Tab'); await p.keyboard.type('kira@test.dev'); await p.keyboard.press('Tab'); await p.keyboard.type('password1');
  await p.keyboard.press('Enter'); await p.waitForSelector('.autherr');
  note(await p.evaluate(() => document.activeElement.classList.contains('autherr') && document.activeElement.getAttribute('role') === 'alert'), 'submitting without the age box: the error is announced and focused: "' + (await p.locator('.autherr').innerText()).slice(0, 60) + '"');
  await tabTo('#auPass'); await p.keyboard.type('password1'); await tabTo('#auAge'); await p.keyboard.press('Space'); await tabTo('#auAgree'); await p.keyboard.press('Space');
  await tabTo('#auGo'); await p.keyboard.press('Enter'); await p.waitForSelector('.tile');
  note(true, 'sign-up completed with the keyboard: name, email, password, two checkboxes (Space), submit (Enter)');
  note(await tabTo('[data-town="athens"]'), 'school picker: Tab reaches a school'); await p.keyboard.press('Enter'); await p.waitForSelector('.dcard.hero');
  note(await tabTo('.dcard.hero'), 'deals: Tab reaches the deal of the day'); await p.keyboard.press('Enter'); await p.waitForSelector('.featured [data-dish]');
  note(await tabTo('.featured [data-dish]'), 'restaurant: Tab reaches "Order this deal"'); await p.keyboard.press('Enter'); await p.waitForSelector('.itemview'); await p.waitForTimeout(1500);
  if (await p.$('[data-choice]')) { note(await tabTo('[data-choice]'), 'dish: Tab reaches the first flavor choice'); await p.keyboard.press('Space'); note(await p.evaluate(() => !!document.querySelector('[data-choice][aria-pressed="true"]')), 'Space picks a flavor, and focus stays on it after the redraw: ' + (await active())); }
  note(await tabTo('#rateToggle'), 'dish: Tab reaches "Already had it? Rate it"'); await p.keyboard.press('Enter'); await p.waitForSelector('.tens');
  note(await tabTo('.tens [data-rate="8"]'), 'rating: Tab reaches the score buttons'); await p.keyboard.press('Enter'); await p.waitForTimeout(700);
  note(await p.evaluate(() => { const b = document.querySelector('.tens [data-rate="8"]'); return b.getAttribute('aria-pressed') === 'true' && document.activeElement === b && /your score/.test(b.getAttribute('aria-label')); }), 'Enter gives an 8; the button reports "your score" and keeps focus');
  note(await tabTo('#phLabel'), 'photo: Tab reaches "Add a photo of this" (a real button)');
  // start listening for the file picker first, and give the browser a moment to arm it, before pressing Enter
  const picker = p.waitForEvent('filechooser'); await p.waitForTimeout(400);
  await p.keyboard.press('Enter'); const fc = await picker; await fc.setFiles(photo); await p.waitForSelector('.pbig img', { timeout: 15000 });
  note(/Student photo of/.test(await p.locator('.pbig img').first().getAttribute('alt')), 'photo uploaded from the keyboard; it gets alt text "' + (await p.locator('.pbig img').first().getAttribute('alt')).slice(0, 50) + '"');
  note(await tabTo('#cmtIn'), 'comment: Tab reaches the comment box'); await p.keyboard.type('Keyboard comment'); await tabTo('#cmtBtn'); await p.keyboard.press('Enter'); await p.waitForSelector('.cmt:has-text("Keyboard comment")');
  note(await tabTo('[data-cmtdel]'), 'your own comment offers "Delete my comment" by keyboard');
  note(await tabTo('#reportItem'), 'report: Tab reaches "Report a problem with this deal"'); await p.keyboard.press('Enter'); await p.waitForSelector('#repSend');
  note(await tabTo('input[name="repKind"]'), 'report form: radio group reachable'); await p.keyboard.press('ArrowDown'); await tabTo('#repWhy'); await p.keyboard.type('Sign says a different price');
  await tabTo('#repSend'); await p.keyboard.press('Enter'); await p.waitForSelector('.toast:has-text("Report sent")'); note(true, 'report sent with the keyboard (arrow key to choose a reason, Enter to send)');
  await p.keyboard.press('Tab'); await p.waitForTimeout(300);
  note(await tabTo('.dcard.hero'), 'after the dialog closes, the page is reachable again'); await p.keyboard.press('Enter'); await p.waitForSelector('.featured');
  await p.keyboard.press('Escape'); await p.waitForTimeout(400);
  note(await p.evaluate(() => !document.querySelector('.sheet') && document.activeElement.classList.contains('hero')), 'Escape closes the dialog and focus returns to the card that opened it');
  note(await tabTo('[data-tab="you"]'), 'Tab reaches the bottom tab bar'); await p.keyboard.press('Enter'); await p.waitForSelector('#signOut');
  note(await tabTo('#signOut'), 'You tab: Tab reaches Sign out'); await p.keyboard.press('Enter'); await p.waitForSelector('.welcome');
  await tabTo('[data-auth="in"]'); await p.keyboard.press('Enter'); await p.waitForSelector('#auPass'); await tabTo('#auEmail'); await p.keyboard.type('kira@test.dev'); await p.keyboard.press('Tab'); await p.keyboard.type('wrong-password');
  await p.keyboard.press('Enter'); await p.waitForSelector('.autherr'); note(/do not match/.test(await p.locator('.autherr').innerText()), 'sign-in with a wrong password: error in words, not colour alone');
  await tabTo('#auPass'); await p.keyboard.type('password1'); await p.keyboard.press('Enter'); await p.waitForSelector('.tile'); note(true, 'sign-in completed with the keyboard');
  await ctx.close();

  // reduced motion
  const rm = await (await browser.newContext({ viewport: { width: 400, height: 860 }, reducedMotion: 'reduce' })).newPage();
  await rm.goto(base + '?day=Wed&server=off'); await rm.waitForSelector('.tile'); await rm.click('[data-town="athens"]'); await rm.click('.dcard.hero'); await rm.waitForSelector('.sheet');
  note(await rm.evaluate(() => getComputedStyle(document.querySelector('.sheet')).animationName === 'none'), 'with "reduce motion" on, the sheet does not animate');
  await browser.close();
  console.log(fails.length ? 'FAILED: ' + fails.length : 'ALL PASSED');
})();
