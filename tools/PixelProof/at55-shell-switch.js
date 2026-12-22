// TESTING ONLY (never shipped). AT-55: the window crosses 600 dp (a fold, split screen, a small tablet rotating) and the
// shell switches phone <-> tablet in the same process. The reading place must stay where it was, and the new shell's
// desk must still follow scrolling (its page box changes, the pages that come into view are drawn).
// Usage: CHVD_FF=phone dotnet ChuvadiReader.MobileUi.Preview.dll --urls http://127.0.0.1:<port>   then   node at55-shell-switch.js <port> [rounds]
const { chromium } = require('playwright');
const [port, roundsArg] = process.argv.slice(2);
const rounds = Number(roundsArg || 10);
const base = `http://127.0.0.1:${port}`;
let fail = 0;
const check = (ok, what, extra = '') => { if (!ok) fail++; console.log(`${ok ? 'PASS' : 'FAIL'}  ${what}${extra ? '  ' + extra : ''}`); };
const setFf = ff => fetch(`${base}/__preview/form-factor?ff=${ff}`, { method: 'POST' }).then(r => r.json());
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 412, height: 915 }, hasTouch: true, isMobile: true });
  await p.goto(base + '/reader', { waitUntil: 'networkidle' }); await p.waitForTimeout(3000);
  await p.waitForFunction(() => document.querySelectorAll('.rdesk .rpage svg').length > 0, null, { timeout: 30000 });
  // The page whose box holds the desk's middle line, counted from 1.
  const place = () => p.evaluate(() => {
    const d = document.querySelector('.rdesk'); if (!d) return { page: 0, pages: 0, top: -1 };
    const r = d.getBoundingClientRect(), mid = r.top + r.height / 2;
    const wraps = [...d.querySelectorAll('.rpage-wrap')];
    const i = wraps.findIndex(w => { const b = w.getBoundingClientRect(); return b.top <= mid && b.bottom >= mid; });
    return { page: i + 1, pages: wraps.length, top: Math.round(d.scrollTop), shell: document.documentElement.getAttribute('data-shell') };
  });
  // Scrolls as a person does: the desk hears input first (a wheel), so the view isn't pulled back to the last jump's target.
  const toPage = n => p.evaluate(n => { const d = document.querySelector('.rdesk'); d.dispatchEvent(new WheelEvent('wheel', { deltaY: 1 })); const w = d.querySelectorAll('.rpage-wrap')[n - 1]; d.scrollTop = w.offsetTop - 20; }, n);
  const start = await place();
  console.log('  document', JSON.stringify(start));
  if (start.pages < 6) { console.log('SETUP FAIL: the preview document needs 6 pages or more'); await b.close(); process.exit(2); }
  for (let t = 0; t < 5 && (await place()).page !== 5; t++) { await toPage(5); await p.waitForTimeout(1500); }   // after the first fit
  check((await place()).page === 5, 'setup: the desk is on page 5', JSON.stringify(await place()));
  let ff = 'phone';
  for (let i = 1; i <= rounds; i++) {
    const before = await place();
    ff = ff === 'phone' ? 'tablet' : 'phone';
    await p.setViewportSize(ff === 'tablet' ? { width: 800, height: 915 } : { width: 412, height: 915 });
    await setFf(ff);
    await p.waitForFunction(ff => document.documentElement.getAttribute('data-shell') === ff, ff, { timeout: 10000 }).catch(() => {});
    await p.waitForTimeout(1500);
    const after = await place();
    check(after.shell === ff && after.page === before.page, `switch ${i} to ${ff}: the place stays`, `${JSON.stringify(before)} -> ${JSON.stringify(after)}`);
    // The new desk still follows scrolling: a page further on comes into view, is drawn, and stays the place.
    const target = before.page === 5 ? 6 : 5;
    await toPage(target); await p.waitForTimeout(1500);
    const moved = await place();
    const drawn = await p.evaluate(n => !!document.querySelectorAll('.rdesk .rpage-wrap')[n - 1]?.querySelector('.rpage svg'), target);
    check(moved.page === target && drawn, `switch ${i}: the new desk follows scrolling and draws page ${target}`, JSON.stringify(moved));
  }
  // HO16 still holds: Home and back to the Reader (a new Reader in the same shell) comes back to the same place.
  const before = await place();
  await p.evaluate(() => Blazor.navigateTo('/')); await p.waitForTimeout(1500);
  await p.evaluate(() => Blazor.navigateTo('/reader')); await p.waitForTimeout(2500);
  const back = await place();
  check(back.page === before.page && Math.abs(back.top - before.top) <= 2, 'Home and back keeps the place (HO16)', `${JSON.stringify(before)} -> ${JSON.stringify(back)}`);
  console.log(fail ? `${fail} FAILED` : 'ALL PASS'); await b.close(); process.exit(fail ? 1 : 0);
})();
