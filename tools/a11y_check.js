// Accessibility check: runs axe-core (WCAG 2.0/2.1/2.2 A and AA rules) on every screen of the app and each legal page.
//   node tools/a11y_check.js <path to axe.min.js> <out.json> [base url]
// Needs the local web server (python3 -m http.server 8765) and, for the signed-out screens, the mock server on 8799.
const { chromium } = require('playwright');
const fs = require('fs');

const axeSrc = fs.readFileSync(process.argv[2], 'utf8');
const out = process.argv[3];
const base = process.argv[4] || 'http://localhost:8765/';
const TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];

(async () => {
  const browser = await chromium.launch();
  const results = {};
  const scan = async (p, name) => {
    await p.addScriptTag({ content: axeSrc });
    const r = await p.evaluate(async (tags) => {
      const res = await axe.run(document, { runOnly: { type: 'tag', values: tags } });
      return { violations: res.violations.map((v) => ({ id: v.id, impact: v.impact, help: v.help, nodes: v.nodes.length, sample: v.nodes.slice(0, 2).map((n) => n.html.slice(0, 140)) })), passes: res.passes.length };
    }, TAGS);
    results[name] = r;
    console.log(name.padEnd(22), 'violations:', String(r.violations.length).padStart(2), '| elements:', String(r.violations.reduce((a, v) => a + v.nodes, 0)).padStart(3), '| rules passed:', r.passes, r.violations.length ? '| ' + r.violations.map((v) => v.id + '(' + v.nodes + ')').join(', ') : '');
  };
  const page = async () => (await browser.newContext({ viewport: { width: 400, height: 860 } })).newPage();

  // signed-out screens (shared-server mode, served by the mock)
  let p = await page();
  await p.goto(base + 'index.html?day=Wed&server=' + encodeURIComponent('http://localhost:8799'));
  await p.waitForSelector('.welcome'); await scan(p, 'welcome');
  await p.click('[data-auth="up"] >> nth=0'); await p.waitForSelector('#auEmail'); await p.waitForTimeout(400); await scan(p, 'sign-up form');
  await p.click('#sheetBody [data-auth="in"]'); await p.waitForSelector('#auPass'); await p.waitForTimeout(300); await scan(p, 'sign-in form');
  await p.close();

  // the app itself (local mode: no account needed)
  p = await page();
  await p.goto(base + 'index.html?day=Wed&server=off'); await p.waitForSelector('.tile'); await scan(p, 'school picker');
  await p.click('[data-town="athens"]'); await p.waitForTimeout(900); await scan(p, 'deals');
  await p.click('.dcard.hero'); await p.waitForSelector('#menuBox'); await p.waitForTimeout(2200); await scan(p, 'restaurant');
  await p.click('.featured [data-dish]'); await p.waitForSelector('.itemview'); await p.waitForTimeout(500);
  const rt = await p.$('#rateToggle'); if (rt) await rt.click(); await p.waitForTimeout(300); await scan(p, 'dish and rating');
  const ch = p.locator('[data-choice]').first(); if (await ch.count()) await ch.click();
  await p.click('#addCart'); await p.waitForTimeout(600); await p.click('#cartBtn'); await p.waitForTimeout(400); await scan(p, 'checkout');
  await p.click('#placeOrder'); await p.waitForTimeout(500); await scan(p, 'order placed');
  await p.click('#doneBtn');
  for (const t of ['places', 'best', 'wire', 'you']) { await p.click(`[data-tab="${t}"]`); await p.waitForTimeout(700); await scan(p, t + ' tab'); }
  await p.close();

  for (const f of ['privacy.html', 'terms.html', 'rules.html', 'cookies.html', 'copyright.html', 'about.html']) {
    p = await page();
    const r = await p.goto(base + f).catch(() => null);
    if (r && r.ok()) await scan(p, f); else console.log(f.padEnd(22), 'not present');
    await p.close();
  }
  const total = Object.values(results).reduce((a, r) => a + r.violations.length, 0), nodes = Object.values(results).reduce((a, r) => a + r.violations.reduce((x, v) => x + v.nodes, 0), 0);
  console.log('TOTAL', Object.keys(results).length, 'screens |', total, 'rule violations |', nodes, 'failing elements');
  fs.writeFileSync(out, JSON.stringify({ total, nodes, results }, null, 1));
  await browser.close();
})();
