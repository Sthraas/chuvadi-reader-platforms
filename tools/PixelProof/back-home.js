// TESTING ONLY (never shipped). D-234 (AT-40) and AT-44: Back, as the Android host raises it. With Find open in the
// Reader, the first Back closes the Find bar; the next goes Home; on Home, Back answers "leave" (the host then asks
// about unsaved work and leaves). From a Settings section, Back goes to Settings.
// Usage: node back-home.js <port>
const { chromium } = require('playwright');
const [port] = process.argv.slice(2);
const base = `http://127.0.0.1:${port}`;
let fail = 0;
const check = (ok, what, extra = '') => { if (!ok) fail++; console.log(`${ok ? 'PASS' : 'FAIL'}  ${what}${extra ? '  ' + extra : ''}`); };
const back = () => fetch(base + '/__preview/back', { method: 'POST' }).then(r => r.json()).then(j => { if (j.took === 'leave') console.log('  handlers', JSON.stringify(j)); return j.took; });
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 412, height: 915 }, hasTouch: true, isMobile: true });
  const path = () => new URL(p.url()).pathname;
  await p.goto(base + '/reader', { waitUntil: 'networkidle' });
  await p.waitForFunction(() => document.querySelectorAll('.rdesk .rpage svg').length > 0, null, { timeout: 30000 });
  await fetch(base + '/__preview/find?q=patient', { method: 'POST' }); await p.waitForTimeout(1200);
  const findOpen = () => p.evaluate(() => !!document.querySelector('.rfind, .findbar, [class*="find-bar"]'));
  check(await findOpen(), 'Find is open in the Reader');
  let t = await back(); await p.waitForTimeout(800);
  check(t === 'back' && !(await findOpen()) && path() === '/reader', 'AT-44: the first Back closes the Find bar and stays in the Reader', `${t} ${path()}`);
  t = await back(); await p.waitForTimeout(1000);
  check(t === 'home' && path() === '/', 'AT-40: the next Back goes Home', `${t} ${path()}`);
  t = await back(); await p.waitForTimeout(500);
  check(t === 'leave' && path() === '/', 'AT-40: Back on Home leaves (the host asks about unsaved work first)', `${t} ${path()}`);
  await p.goto(base + '/settings?section=about', { waitUntil: 'networkidle' }); await p.waitForTimeout(3000);   // the new connection's layout listens
  t = await back(); await p.waitForTimeout(800);
  check(t === 'home' && path() === '/settings' && !p.url().includes('section='), 'a Settings section goes back to the Settings list', `${t} ${p.url()}`);
  t = await back(); await p.waitForTimeout(800);
  check(t === 'home' && path() === '/', 'and the Settings list goes Home', `${t} ${path()}`);
  console.log(fail ? `${fail} FAILED` : 'ALL PASS'); await b.close(); process.exit(fail ? 1 : 0);
})();
