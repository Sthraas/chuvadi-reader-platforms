// TESTING ONLY. BUG-25: three made-up files into Arrange at once, then the shelf scrolled end to end; browser memory by process. NOTEXT=1 hides the thumbnails' text.
const { chromium } = require('playwright');
const fs = require('fs'); const { execSync } = require('child_process');
const [port, serverPid] = process.argv.slice(2);
const rssOf = pid => { try { return Math.round(parseInt(fs.readFileSync(`/proc/${pid}/status`, 'utf8').match(/VmRSS:\s+(\d+)/)[1]) / 1024); } catch { return 0; } };
const chromeTree = () => { // every chromium process: type and RSS MB
  const out = execSync("ps -eo pid,rss,args | grep -E 'chrome|headless_shell' | grep -v grep || true").toString().trim().split('\n').filter(Boolean);
  const t = {}; for (const l of out) { const m = l.trim().match(/^(\d+)\s+(\d+)\s+(.*)$/); if (!m) continue; const ty = (m[3].match(/--type=([\w-]+)/) || [, 'browser'])[1]; t[ty] = (t[ty] || 0) + Math.round(m[2] / 1024); }
  return t; };
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  const cdp = await p.context().newCDPSession(p); await cdp.send('Performance.enable');
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  const snap = async label => {
    const m = Object.fromEntries((await cdp.send('Performance.getMetrics')).metrics.map(x => [x.name, x.value]));
    const d = await p.evaluate(() => {
      const imgs = [...document.querySelectorAll('img')]; let dataKB = 0, decodedPx = 0;
      for (const i of imgs) { if (i.src.startsWith('data:')) dataKB += i.src.length / 1024; if (i.complete) decodedPx += i.naturalWidth * i.naturalHeight; }
      const svgs = [...document.querySelectorAll('svg')]; let svgKB = 0; for (const s of svgs) svgKB += s.outerHTML.length / 1024;
      return { shelfPlaces: document.querySelectorAll('.shelf-pg').length, shelfDrawn: document.querySelectorAll('.shelf-pg .thumb').length, deskPlaces: document.querySelectorAll('.bpage[data-bench-id]').length, deskDrawn: [...document.querySelectorAll('.bpage[data-bench-id]')].filter(e => e.querySelector('img, svg[viewBox]:not([viewBox^="0 0 24"]):not([viewBox^="0 0 16"])')).length,
        imgs: imgs.length, imgDataMB: +(dataKB / 1024).toFixed(1), decodedMPx: +(decodedPx / 1e6).toFixed(1), svgs: svgs.length, svgMarkupMB: +(svgKB / 1024).toFixed(1) };
    });
    console.log(label.padEnd(28), JSON.stringify({ chromeMB: chromeTree(), jsHeapMB: Math.round(m.JSHeapUsedSize / 1048576), domNodes: m.Nodes, ...d, appServerMB: rssOf(serverPid) }));
  };
  await p.goto(`http://127.0.0.1:${port}/bench`, { waitUntil: 'networkidle' }); await p.waitForTimeout(3000);
  if (process.env.NOTEXT) await p.addStyleTag({ content: '.thumb svg text, .bthumb svg text { display:none }' });
  await snap('empty Arrange');
  const W = (process.env.FILES_DIR || __dirname + '/fixtures/out') + '/';
  const t0 = Date.now();
  const res = await Promise.all(['F02-made-up-500p.pdf', 'made-up-text-40p.pdf', 'made-up-images-12p.pdf'].map(f => fetch(`http://127.0.0.1:${port}/__preview/arrange?path=` + encodeURIComponent(W + f), { method: 'POST' }).then(r => r.status)));
  console.log('three files dropped at once:', res, (Date.now() - t0) + ' ms');
  for (const s of [2, 10, 30]) { await p.waitForTimeout(s === 2 ? 2000 : (s === 10 ? 8000 : 20000)); await snap(`${s}s after fetching 3 files`); }
  // scroll the shelf end to end, as a person looking through it
  for (let i = 0; i < 200; i++) { const done = await p.evaluate(() => { const s = document.querySelector('.bench-shelf .shelf-scroll, .bench-shelf [class*=scroll], .bench-shelf'); const el = [...document.querySelectorAll('.bench-shelf *')].find(e => e.scrollHeight > e.clientHeight + 20 && getComputedStyle(e).overflowY !== 'visible') || s; el.scrollTop += el.clientHeight * 0.9; return el.scrollTop + el.clientHeight >= el.scrollHeight - 2; }); await p.waitForTimeout(150); if (done) break; }
  await p.waitForTimeout(5000); await snap('shelf scrolled to the end');
  await cdp.send('HeapProfiler.collectGarbage'); await p.waitForTimeout(2000); await snap('after a garbage collect');
  console.log('page errors', errs.length, errs.slice(0, 2));
  await b.close();
})();
