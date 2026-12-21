// AT-37 proof: Find's jump to the only match must land even when the smooth scroll is cut short (a fling on a
// touch screen). Replays: the match on page 3, the view swiped to page 6, Enter, and the scroll interrupted.
import pw from 'playwright';   // node tools/PixelProof/at37-find-lands.mjs src/ChuvadiReader.Ui/wwwroot/js/reader.js
import http from 'node:http';
import fs from 'node:fs';
const js = fs.readFileSync(process.argv[2], 'utf8');
const pages = Array.from({ length: 8 }, (_, i) => `<div class="rpage-wrap" data-page="${i}" style="height:600px;position:relative;border:1px solid #ccc"><div class="rpage"><svg width="10" height="10"></svg></div>${i === 3 ? '<span class="rfind-hl cur" style="position:absolute;top:300px;left:40px;width:80px;height:16px;background:yellow"></span>' : ''}</div>`).join('');
const html = `<!doctype html><html><body style="margin:0"><div id="desk" style="height:400px;overflow:auto">${pages}</div>
<script type="module">import * as r from '/reader.js'; window.r = r; window.ready = true;</script></body></html>`;
const server = http.createServer((q, s) => { if (q.url === '/reader.js') { s.writeHead(200, { 'content-type': 'text/javascript' }); s.end(js); } else { s.writeHead(200, { 'content-type': 'text/html' }); s.end(html); } }).listen(0);
const url = `http://127.0.0.1:${server.address().port}/`;
const b = await pw.chromium.launch(); const p = await b.newPage(); await p.goto(url); await p.waitForFunction(() => window.ready);
const run = async interrupt => p.evaluate(async interrupt => {
  const desk = document.getElementById('desk');
  desk.scrollTop = 6 * 600;                                      // swiped away to page 6
  await new Promise(r => setTimeout(r, 100));
  const going = window.r.scrollToMatch(desk, 3);
  if (interrupt) { await new Promise(r => setTimeout(r, 60)); desk.scrollTo({ top: desk.scrollTop, behavior: 'auto' }); }   // the fling stops the smooth scroll where it is
  await going;
  await new Promise(r => setTimeout(r, 1500));
  const d = desk.getBoundingClientRect(), h = desk.querySelector('.rfind-hl.cur').getBoundingClientRect();
  return { inView: h.bottom > d.top && h.top < d.bottom, scrollTop: Math.round(desk.scrollTop) };
}, interrupt);
const plain = await run(false), cut = await run(true);
await b.close(); server.close();
console.log('uninterrupted', JSON.stringify(plain), plain.inView ? 'PASS' : 'FAIL');
console.log('interrupted  ', JSON.stringify(cut), cut.inView ? 'PASS' : 'FAIL');
