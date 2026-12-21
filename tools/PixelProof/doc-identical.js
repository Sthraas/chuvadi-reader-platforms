// TESTING ONLY (never shipped). Engine step 2: the same Word or Excel file shown by two previews (engine off on the
// first port, on on the second) is pixel-identical. Usage: node doc-identical.js <portA> <portB> <file> <out-prefix>
const { chromium } = require('playwright');
const [pa, pb, file, out] = process.argv.slice(2);
(async () => {
  const b = await chromium.launch();
  for (const [port, tag] of [[pa, 'off'], [pb, 'on']]) {
    await fetch(`http://127.0.0.1:${port}/__preview/open?path=` + encodeURIComponent(file), { method: 'POST' });
    const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
    await p.goto(`http://127.0.0.1:${port}/reader`, { waitUntil: 'networkidle' });
    await p.waitForSelector('.dv-page, .docx-page, .xv-canvas, .wv, .dxv, [class*="docx"]', { timeout: 30000 }).catch(() => {});
    await p.waitForTimeout(3000);
    await p.addStyleTag({ content: '.sb-clock, .statusbar time, [class*="clock"] { visibility: hidden !important; }' });
    await p.screenshot({ path: `${out}-${tag}.png` });
    console.log(tag, await p.evaluate(() => document.querySelector('.statusbar, .sbar, footer')?.innerText.replace(/\s+/g, ' ').slice(0, 120)));
    await p.close();
  }
  await b.close();
})();
