// TESTING ONLY (never shipped). M-30 (D-236, option 2): the View rail opens when the pointer comes onto it, a click on
// an item acts at once (the first click, no hover needed first), the rail closes when the pointer leaves, and a touch
// tap acts at once too.
// Usage: node rail-pointer.js <port>
const { chromium } = require('playwright');
const [port] = process.argv.slice(2);
let fail = 0;
const check = (ok, what, extra = '') => { if (!ok) fail++; console.log(`${ok ? 'PASS' : 'FAIL'}  ${what}${extra ? '  ' + extra : ''}`); };
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 900 }, hasTouch: true });
  await p.goto(`http://127.0.0.1:${port}/reader`, { waitUntil: 'networkidle' });
  await p.waitForFunction(() => document.querySelectorAll('.rdesk .rpage svg').length > 0, null, { timeout: 30000 }); await p.waitForTimeout(600);
  const rail = () => p.evaluate(() => { const r = document.querySelector('.srail-view'); return { open: r.classList.contains('open'), w: Math.round(r.getBoundingClientRect().width) }; });
  const zoom = () => p.evaluate(() => [...document.querySelectorAll('.srail-view .rtext')].map(e => e.textContent.trim()).find(t => /%$/.test(t)));
  const closed = await rail();
  check(!closed.open, 'the View rail starts closed', JSON.stringify(closed));
  const btn = p.locator('.srail-view .rb[aria-label^="Zoom in"], .srail-view .rb[title^="Zoom in"]').first();
  const box = await btn.boundingBox();
  await p.mouse.move(box.x + box.width / 2, box.y + box.height / 2); await p.waitForTimeout(400);
  const opened = await rail();
  check(opened.open && opened.w > closed.w, 'the pointer coming onto it opens it', JSON.stringify(opened));
  const z0 = await zoom();
  const nb = await btn.boundingBox();
  await p.mouse.click(nb.x + nb.width / 2, nb.y + nb.height / 2); await p.waitForTimeout(500);
  const z1 = await zoom();
  check(z0 !== z1, 'the first click on an item acts', `${z0} → ${z1}`);
  await p.mouse.move(400, 400); await p.waitForTimeout(500);
  check(!(await rail()).open, 'leaving closes it', JSON.stringify(await rail()));
  const tb = await btn.boundingBox();
  await p.touchscreen.tap(tb.x + tb.width / 2, tb.y + tb.height / 2); await p.waitForTimeout(600);
  const z2 = await zoom();
  check(z2 !== z1, 'a touch tap on an item acts at once', `${z1} → ${z2}`);
  console.log(fail ? `${fail} FAILED` : 'ALL PASS'); await b.close(); process.exit(fail ? 1 : 0);
})();
