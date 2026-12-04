// TESTING ONLY (never shipped). VW19: clicking a date cell, the value bar shows the date as its format writes it, not
// Excel's serial number; a plain number still shows as stored.
// Usage: node date-value-bar.js <port> <dates.xlsx>
const { chromium } = require('playwright');
const [port, file] = process.argv.slice(2);
const base = `http://127.0.0.1:${port}`;
let fail = 0;
const check = (ok, what, extra = '') => { if (!ok) fail++; console.log(`${ok ? 'PASS' : 'FAIL'}  ${what}${extra ? '  ' + extra : ''}`); };
(async () => {
  await fetch(base + '/__preview/open?path=' + encodeURIComponent(file), { method: 'POST' });
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  await p.goto(base + '/reader', { waitUntil: 'networkidle' });
  await p.waitForSelector('.xv-cell[data-a="A3"]', { timeout: 30000 }); await p.waitForTimeout(800);
  const bar = async a => { await p.locator(`.xv-cell[data-a="${a}"]`).click(); await p.waitForTimeout(300); return p.evaluate(() => document.querySelector('.xv-val-text')?.textContent); };
  const a3 = await bar('A3'), a8 = await bar('A8'), b3 = await bar('B3');
  check(a3 === '12/01/2026', 'A3 (dd/mm/yyyy) shows as a date', a3);
  check(a8 === 'Monday, January 12, 2026', 'A8 (dddd, mmmm d, yyyy) shows as a date', a8);
  check(b3 === 'dd/mm/yyyy', 'a text cell shows as stored', b3);
  console.log(fail ? `${fail} FAILED` : 'ALL PASS'); await b.close(); process.exit(fail ? 1 : 0);
})();
