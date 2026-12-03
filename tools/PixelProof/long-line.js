// TESTING ONLY (never shipped). CR21: a 50 MB text file of one line opens in the Reader; reports how long until it is
// shown, the page's DOM size and the renderer process's memory, and whether the page still answers.
// Usage: node long-line.js <port> <file>
const { chromium } = require('playwright');
const { execSync } = require('child_process');
const [port, file] = process.argv.slice(2);
const base = `http://127.0.0.1:${port}`;
const rendererMB = () => { try { return Math.round(execSync("ps -eo rss,args | grep -- '--type=renderer' | grep -v grep | awk '{s+=$1} END {print s}'").toString() / 1024); } catch { return null; } };
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  await p.goto(base + '/', { waitUntil: 'networkidle' });
  const t0 = Date.now();
  await fetch(base + '/__preview/open?path=' + encodeURIComponent(file), { method: 'POST' });
  await p.goto(base + '/reader', { waitUntil: 'domcontentloaded' });
  let shown = null, peak = 0;
  for (let i = 0; i < 120; i++) {
    const m = rendererMB(); if (m > peak) peak = m;
    const ok = await Promise.race([p.evaluate(() => document.querySelectorAll('.sl-ln').length), new Promise(r => setTimeout(() => r(-1), 4000))]);
    if (ok > 0) { shown = Math.round((Date.now() - t0) / 100) / 10; break; }
    await new Promise(r => setTimeout(r, 500));
  }
  await new Promise(r => setTimeout(r, 2000));
  const answers = await Promise.race([p.evaluate(() => ({ rows: document.querySelectorAll('.sl-ln').length, chars: document.querySelector('.sl-scroll')?.innerText.length ?? 0, counter: document.querySelector('.pgbox, .sb-counter, [class*=counter]')?.innerText ?? null })), new Promise(r => setTimeout(() => r(null), 8000))]);
  const m = rendererMB(); if (m > peak) peak = m;
  console.log(JSON.stringify({ shownAfterSeconds: shown, pageAnswers: !!answers, ...(answers || {}), rendererMB: m, rendererPeakMB: peak }));
  await b.close();
})();
