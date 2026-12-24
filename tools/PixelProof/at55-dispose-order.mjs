// TESTING ONLY (never shipped). AT-55, the order a shell switch can bring: the new Reader's desk is set up, then the
// old Reader's dispose arrives. The old desk's dispose must leave the new desk working (it still reports scrolling),
// and the old desk, out of the page, must not read as scrolled to the top.
import pw from 'playwright';   // node tools/PixelProof/at55-dispose-order.mjs src/ChuvadiReader.Ui/wwwroot/js/reader.js
import http from 'node:http';
import fs from 'node:fs';
const js = fs.readFileSync(process.argv[2], 'utf8');
const pages = Array.from({ length: 8 }, (_, i) => `<div class="rpage-wrap" data-page="${i}" style="height:600px"><div class="rpage"><svg width="10" height="10"></svg></div></div>`).join('');
const html = `<!doctype html><html><body style="margin:0"><div id="a" class="rdesk" style="height:400px;overflow:auto">${pages}</div>
<script type="module">import * as r from '/reader.js'; window.r = r; window.ready = true;</script></body></html>`;
const server = http.createServer((q, s) => { if (q.url === '/reader.js') { s.writeHead(200, { 'content-type': 'text/javascript' }); s.end(js); } else { s.writeHead(200, { 'content-type': 'text/html' }); s.end(html); } }).listen(0);
const url = `http://127.0.0.1:${server.address().port}/`;
const b = await pw.chromium.launch(); const p = await b.newPage(); await p.goto(url); await p.waitForFunction(() => window.ready);
const out = await p.evaluate(async pagesHtml => {
  const calls = [];
  const ref = name => ({ invokeMethodAsync: (m, ...a) => { calls.push({ ref: name, m, a }); return Promise.resolve(); } });
  const a = document.getElementById('a');
  window.r.init(a, ref('old'), false);
  a.scrollTop = 1800; await new Promise(r => setTimeout(r, 400));
  // The shell switches: the old desk leaves the page, the new one comes in and is set up first.
  a.remove();
  const n = document.createElement('div'); n.id = 'b'; n.className = 'rdesk'; n.style.cssText = 'height:400px;overflow:auto'; n.innerHTML = pagesHtml;
  document.body.appendChild(n);
  window.r.init(n, ref('new'), false);
  const oldTop = window.r.getScrollTop(a);
  window.r.dispose(a);                                    // the old Reader's dispose, arriving late
  calls.length = 0;
  n.dispatchEvent(new WheelEvent('wheel', { deltaY: 1 })); n.scrollTop = 2400; await new Promise(r => setTimeout(r, 600));
  const reported = calls.filter(c => c.ref === 'new' && c.m === 'OnScroll').map(c => c.a);
  window.r.dispose(n);                                     // its own dispose still tears down
  calls.length = 0; n.scrollTop = 600; await new Promise(r => setTimeout(r, 600));
  return { oldTop, reported, afterOwn: calls.filter(c => c.m === 'OnScroll').length };
}, pages);
await b.close(); server.close();
const ok1 = out.reported.length > 0 && out.reported.at(-1)[0] === 2400 && out.reported.at(-1)[1] === 4;
console.log(`${ok1 ? 'PASS' : 'FAIL'}  the old desk's late dispose leaves the new desk reporting its place  ${JSON.stringify(out.reported)}`);
console.log(`${out.oldTop === -1 ? 'PASS' : 'FAIL'}  the old desk, out of the page, reads -1 (not the top)  ${out.oldTop}`);
console.log(`${out.afterOwn === 0 ? 'PASS' : 'FAIL'}  a desk's own dispose still tears it down  ${out.afterOwn}`);
process.exit(ok1 && out.oldTop === -1 && out.afterOwn === 0 ? 0 : 1);
