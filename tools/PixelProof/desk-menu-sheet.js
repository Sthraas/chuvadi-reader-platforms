// TESTING ONLY (never shipped). AT-50 (D-245): Arrange's desk ⋯ menu on the phone and tablet is a bottom sheet with
// every item reachable (scrolled into view inside it, on screen, not covered) and 44 px tall; desktop keeps its menu.
// Usage: node desk-menu-sheet.js <port> <phone|tablet|desktop> <portrait|landscape> <out-folder>
//   (preview started with CHVD_FF=<shell> and a file on Arrange's shelf and desk)
const { chromium } = require('playwright');
const [port, ff, orient, out] = process.argv.slice(2);
const sizes = { phone: [412, 915], tablet: [800, 1280], desktop: [1440, 900] };
let [w, h] = sizes[ff]; if (orient === 'landscape' && ff !== 'desktop') [w, h] = [h, w];
const base = `http://127.0.0.1:${port}`;
(async () => {
  const b = await chromium.launch();
  const touch = ff !== 'desktop';
  const p = await b.newPage({ viewport: { width: w, height: h }, hasTouch: touch, isMobile: ff === 'phone' });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.goto(base + '/bench', { waitUntil: 'networkidle' }); await p.waitForTimeout(2500);
  const more = p.locator('.desk-more').first();
  await more.scrollIntoViewIfNeeded();
  if (touch) await more.tap(); else await more.click();
  await p.waitForTimeout(700);
  const sheet = await p.locator('.ph-sheet').count();
  const items = await p.$$eval('.desk-menu > button, .desk-menu > select', els => els.map((e, i) => i));
  let reachable = 0, small = 0; const missed = [];
  for (const i of items) {
    const r = await p.evaluate(i => {
      const e = document.querySelectorAll('.desk-menu > button, .desk-menu > select')[i];
      e.scrollIntoView({ block: 'nearest' });
      const q = e.getBoundingClientRect(); const cx = q.left + q.width / 2, cy = q.top + q.height / 2;
      const top = document.elementFromPoint(cx, cy);
      const on = q.top >= 0 && q.bottom <= innerHeight + 0.5 && q.left >= 0 && q.right <= innerWidth + 0.5 && !!top && (e === top || e.contains(top));
      return { text: (e.innerText || e.title || '').trim().slice(0, 28), h: +q.height.toFixed(1), on };
    }, i);
    await p.waitForTimeout(40);
    if (r.on) reachable++; else missed.push(r.text);
    if (r.h < 44) small++;
  }
  await p.evaluate(() => { const s = document.querySelector('.ph-sheet-body'); if (s) s.scrollTop = 0; });
  await p.screenshot({ path: `${out}/desk-menu-${ff}-${orient}.png` });
  const want44 = touch ? small === 0 : true;
  const ok = (touch ? sheet === 1 : sheet === 0) && items.length > 0 && reachable === items.length && want44 && errs.length === 0;
  console.log(`${ok ? 'PASS' : 'FAIL'} ${ff} ${orient} ${w}×${h}: ${touch ? (sheet ? 'a bottom sheet' : 'NO sheet') : (sheet ? 'a sheet (should be the menu)' : 'the desktop menu')}; ${reachable} of ${items.length} items reachable${touch ? `, ${items.length - small} at 44 px or more` : ''}${missed.length ? '; out of reach: ' + missed.join(', ') : ''}${errs.length ? '; page errors ' + errs.length : ''}`);
  await b.close();
})();
