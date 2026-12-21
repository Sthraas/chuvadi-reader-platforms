// TESTING ONLY (never shipped). NEW-4 (Windows Test re-test, 2 Dec): with a Mark text box focused, Ctrl+Shift+S still
// saves as a new PDF, and Escape lets go of the box (it stays on the page, selected; the page's keys work again).
// Usage: node textbox-keys.js <port>
const { chromium } = require('playwright');
const [port] = process.argv.slice(2);
let fail = 0;
const check = (ok, what, extra = '') => { if (!ok) fail++; console.log(`${ok ? 'PASS' : 'FAIL'}  ${what}${extra ? '  ' + extra : ''}`); };
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  await p.goto(`http://127.0.0.1:${port}/reader`, { waitUntil: 'networkidle' });
  await p.waitForFunction(() => document.querySelectorAll('.rdesk .rpage svg').length > 0, null, { timeout: 30000 });
  await p.keyboard.press('2'); await p.waitForTimeout(900);
  await p.keyboard.press('t'); await p.waitForTimeout(300);
  const r = await p.evaluate(() => { const e = document.querySelector('.mk-layer').getBoundingClientRect(); return { x: e.left, y: e.top, w: e.width }; });
  await p.mouse.click(r.x + r.w * 0.3, r.y + 200); await p.waitForTimeout(700);
  await p.keyboard.type('Escape test'); await p.waitForTimeout(400);
  const focused = () => p.evaluate(() => document.activeElement?.classList.contains('mk-ta') ?? false);
  check(await focused(), 'the new text box has the keys', await p.evaluate(() => document.querySelector('.mk-text.sel .mk-ta')?.value));
  await p.keyboard.press('Escape'); await p.waitForTimeout(400);
  check(!(await focused()), 'Escape lets go of the box');
  check(await p.locator('.mk-ta').count() === 1 && await p.evaluate(() => document.querySelector('.mk-ta').value) === 'Escape test', 'the box and its text stay');
  await p.locator('.mk-ta').click(); await p.waitForTimeout(300);
  await p.keyboard.type(' and save'); await p.waitForTimeout(300);
  check(await focused(), 'typing in the box again');
  await p.keyboard.press('Control+Shift+S'); await p.waitForTimeout(4000);
  const status = await p.evaluate(() => document.querySelector('.fc-status')?.innerText ?? '');
  check(/^Saved → /.test(status), 'Ctrl+Shift+S in the box saves as a new PDF', status);
  console.log(fail ? `${fail} FAILED` : 'ALL PASS'); await b.close(); process.exit(fail ? 1 : 0);
})();
