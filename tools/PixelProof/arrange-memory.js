// TESTING ONLY (never shipped). D-226 (BUG-25): three text-dense files on Arrange's shelf, every shelf page scrolled
// into view so each draws its thumbnail; reports the page's DOM nodes, its script heap, its HTML size, and the
// renderer's own memory (Chromium's private bytes for the tab), so the raster thumbnails can be set against the SVG ones.
// Usage: node arrange-memory.js <port> <a.pdf> <b.pdf> <c.pdf>
const { chromium } = require('playwright');
const [port, ...files] = process.argv.slice(2);
const base = `http://127.0.0.1:${port}`;
(async () => {
  for (const f of files) await fetch(base + '/__preview/arrange?path=' + encodeURIComponent(f), { method: 'POST' });
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  const cdp = await p.context().newCDPSession(p);
  await cdp.send('Performance.enable');
  const t0 = Date.now();
  await p.goto(base + '/bench', { waitUntil: 'networkidle' }); await p.waitForTimeout(2000);
  // Largest shelf size, then scroll the shelf through so every page asks for its thumbnail.
  for (let i = 0; i < 3; i++) { const z = p.locator('button[aria-label="Larger shelf pages"], [title="Larger shelf pages"]'); if (await z.count()) await z.first().click().catch(() => {}); }
  const total = await p.evaluate(() => document.querySelectorAll('.shelf-pg').length);
  for (let k = 0; k < 60; k++) {
    await p.evaluate(() => { const s = document.querySelector('.bench-shelf'); if (s) s.scrollTop += 500; });
    await p.waitForTimeout(250);
    const drawn = await p.evaluate(() => document.querySelectorAll('.shelf-pg .thumb').length);
    if (drawn >= total) break;
  }
  await p.waitForTimeout(3000);
  const drawn = await p.evaluate(() => document.querySelectorAll('.shelf-pg .thumb').length);
  const html = await p.evaluate(() => document.documentElement.outerHTML.length);
  const textNodes = await p.evaluate(() => document.querySelectorAll('.bench-shelf text, .bench-shelf tspan').length);
  await cdp.send('HeapProfiler.collectGarbage');
  const m = Object.fromEntries((await cdp.send('Performance.getMetrics')).metrics.map(x => [x.name, x.value]));
  const pmem = await cdp.send('Memory.getDOMCounters').catch(() => ({}));
  const sys = await b.newBrowserCDPSession().then(s => s.send('SystemInfo.getProcessInfo')).catch(() => null);
  const renderer = sys ? sys.processInfo.filter(x => x.type === 'renderer').reduce((a, x) => a + (x.privateMemorySize || 0), 0) : null;
  console.log(JSON.stringify({ shelfPages: total, drawn, seconds: Math.round((Date.now() - t0) / 1000), domNodes: m.Nodes, svgTextNodes: textNodes,
    jsHeapMB: Math.round(m.JSHeapUsedSize / 1048576), htmlMB: +(html / 1048576).toFixed(2), documents: pmem.documents, rendererPrivateMB: renderer ? Math.round(renderer / 1048576) : null, errors: errs.length }));
  await b.close();
})();
