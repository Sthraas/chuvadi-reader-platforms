// TESTING ONLY (never shipped). AR59: an error inside a page (here Arrange's "Add a file", with the preview's picker
// made to fail by CHVD_PICK_FAILS=1) replaces only that page with a plain message; the side bar still works, "Go back
// to Home" leaves it, and Arrange opens again afterwards. Before, Blazor's red strip came and nothing answered.
// Usage: node page-fails.js <port>
const { chromium } = require('playwright');
const [port] = process.argv.slice(2);
const base = `http://127.0.0.1:${port}`;
let fail = 0;
const check = (ok, what, extra = '') => { if (!ok) fail++; console.log(`${ok ? 'PASS' : 'FAIL'}  ${what}${extra ? '  ' + extra : ''}`); };
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  await p.goto(base + '/bench', { waitUntil: 'networkidle' }); await p.waitForTimeout(1500);
  await p.locator('.bt-fetch, .shelf-add').first().click(); await p.waitForTimeout(1500);
  const red = await p.evaluate(() => { const e = document.getElementById('blazor-error-ui'); return !!e && getComputedStyle(e).display !== 'none'; });
  check(!red, "Blazor's red strip doesn't come");
  const msg = await p.evaluate(() => document.querySelector('.pagefail')?.innerText.replace(/\s+/g, ' ').trim() ?? null);
  check(msg && msg.includes('Something went wrong on this page.') && msg.includes('error log'), 'the page says what happened, plainly', msg);
  const side = await p.evaluate(() => document.querySelectorAll('.lb-btn').length);
  check(side > 3, 'the side bar is still there', side);
  await p.locator('.pagefail-btn').click(); await p.waitForTimeout(1200);
  check(new URL(p.url()).pathname === '/', 'Go back to Home goes Home', p.url());
  check(await p.locator('.pagefail').count() === 0, 'and the message is gone');
  await p.goto(base + '/bench', { waitUntil: 'networkidle' }); await p.waitForTimeout(1200);
  check(await p.locator('.bench-shelf').count() === 1 && await p.locator('.pagefail').count() === 0, 'Arrange opens again afterwards');
  console.log(fail ? `${fail} FAILED` : 'ALL PASS'); await b.close(); process.exit(fail ? 1 : 0);
})();
