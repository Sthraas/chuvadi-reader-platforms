// TESTING ONLY (never shipped). AT-47 and AT-48: Arrange's touch targets on the tablet and the phone.
//   tablet: landscape Arrange, every shelf tool ("Collapse all", "Interleave", ...) at least 44 px tall.
//   phone:  the shelf's Press card: Close, Light / Balanced / Strong, "change…" (the folder) and Press → at least 44 px.
// Usage: node touch-targets.js <port> tablet|phone <out-folder>   (preview started with CHVD_FF=tablet|phone and a file on the shelf)
const { chromium } = require('playwright');
const [port, ff, out] = process.argv.slice(2);
const base = `http://127.0.0.1:${port}`;
const viewport = ff === 'phone' ? { width: 412, height: 915 } : { width: 1280, height: 800 };
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport, hasTouch: true, isMobile: ff === 'phone' });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.goto(base + '/bench', { waitUntil: 'networkidle' }); await p.waitForTimeout(2500);
  const measure = sel => p.$$eval(sel, els => els.filter(e => e.offsetParent !== null).map(e => {
    const r = e.getBoundingClientRect();
    return { text: (e.textContent || e.getAttribute('aria-label') || e.title || '').trim().slice(0, 24), w: +r.width.toFixed(1), h: +r.height.toFixed(1) };
  }));
  const rows = [];
  if (ff === 'tablet') {
    for (const m of await measure('.shelf-tool')) rows.push({ what: 'shelf tool', ...m });
  } else {
    await p.locator('.bench-shelf').first().tap({ position: { x: 200, y: 12 } });   // the peek: a tap opens the Shelf
    await p.waitForTimeout(800);
    await p.screenshot({ path: `${out}/touch-phone-shelf.png` });
    await p.locator('button[title="Press"]').first().click({ timeout: 5000 });
    await p.waitForTimeout(800);
    for (const [what, sel] of [['close', '.modal-h button'], ['strength', '.modal .seg button'], ['folder', '.modal .folder-row .link'], ['foot', '.modal-foot button']]) {
      for (const m of await measure(sel)) rows.push({ what, ...m });
    }
  }
  await p.screenshot({ path: `${out}/touch-${ff}.png` });
  let fails = 0;
  for (const r of rows) { const ok = r.h >= 44; if (!ok) fails++; console.log(`${ok ? 'PASS' : 'FAIL'} ${ff} ${r.what} "${r.text}" ${r.w} × ${r.h}`); }
  if (!rows.length) { fails++; console.log(`FAIL ${ff}: nothing to measure`); }
  console.log(`${ff}: ${rows.length - fails} of ${rows.length} at least 44 px; page errors ${errs.length}`);
  await b.close();
})();
