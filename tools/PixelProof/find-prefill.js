// TESTING ONLY (never shipped). RD39 (D-236): a word selected on the page fills Find when Find opens (Ctrl+F), and is
// looked for at once; with nothing selected the box keeps what it had.
// Usage: node find-prefill.js <port>
const { chromium } = require('playwright');
const [port] = process.argv.slice(2);
let fail = 0;
const check = (ok, what, extra = '') => { if (!ok) fail++; console.log(`${ok ? 'PASS' : 'FAIL'}  ${what}${extra ? '  ' + extra : ''}`); };
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  await p.goto(`http://127.0.0.1:${port}/reader`, { waitUntil: 'networkidle' });
  await p.waitForFunction(() => document.querySelectorAll('.rdesk .rpage svg text').length > 0, null, { timeout: 30000 }); await p.waitForTimeout(800);
  const word = await p.evaluate(() => {
    const t = [...document.querySelectorAll('.rdesk .rpage svg text')].find(e => /^[A-Za-z]{5,}/.test(e.textContent.trim()));
    if (!t) return null;
    const node = t.firstChild && t.firstChild.nodeType === 3 ? t.firstChild : t;
    const w = t.textContent.trim().match(/^[A-Za-z]+/)[0];
    const r = document.createRange(); const start = t.textContent.indexOf(w);
    r.setStart(node, start); r.setEnd(node, start + w.length);
    const s = window.getSelection(); s.removeAllRanges(); s.addRange(r);
    return w;
  });
  check(!!word, 'a word is selected on the page', word);
  await p.keyboard.press('Control+f'); await p.waitForTimeout(1500);
  const box = await p.evaluate(() => document.querySelector('.rfind-box')?.value ?? null);
  check(box === word, 'Ctrl+F: Find is filled with the selected word', JSON.stringify(box));
  const count = await p.evaluate(() => document.querySelector('.rfind')?.innerText.replace(/\s+/g, ' ') ?? '');
  check(/[1-9]\d*\s*\/\s*[1-9]\d*/.test(count), 'and it is looked for at once', count);
  console.log(fail ? `${fail} FAILED` : 'ALL PASS'); await b.close(); process.exit(fail ? 1 : 0);
})();
