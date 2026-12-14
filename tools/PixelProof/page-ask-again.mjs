// Mac's "page never drawn after ten files" proof: the first RenderPage for page 0 is lost on the way; the page must
// still be drawn. A page that never draws is asked for at most 1 + 3 times.
import pw from 'playwright';   // node tools/PixelProof/page-ask-again.mjs src/ChuvadiReader.Ui/wwwroot/js/reader.js
import http from 'node:http';
import fs from 'node:fs';
const js = fs.readFileSync(process.argv[2], 'utf8');
const pages = [0, 1, 2].map(n => `<div class="rpage-wrap" data-page="${n}" style="height:300px"><div class="rpage"><div class="rpage-load">page ${n + 1}</div></div></div>`).join('');
const html = `<!doctype html><html><body><div id="desk" style="height:600px;overflow:auto">${pages}</div><script type="module">
import * as r from '/reader.js';
window.calls = { 0: 0, 1: 0, 2: 0 };
const desk = document.getElementById('desk');
r.init(desk, { invokeMethodAsync: (m, n) => {
  if (m !== 'RenderPage') return Promise.resolve();
  window.calls[n]++;
  const lost = n === 0 && window.calls[0] === 1;      // the first ask for page 1 is lost
  const never = n === 2;                              // page 3 never draws (a damaged page)
  if (!lost && !never) { const w = desk.querySelector('[data-page="' + n + '"] .rpage'); w.innerHTML = '<svg width="10" height="10"></svg>'; }
  return Promise.resolve(); } }, true);
window.ready = true;</script></body></html>`;
const server = http.createServer((q, s) => { if (q.url === '/reader.js') { s.writeHead(200, { 'content-type': 'text/javascript' }); s.end(js); } else { s.writeHead(200, { 'content-type': 'text/html' }); s.end(html); } }).listen(0);
const b = await pw.chromium.launch(); const p = await b.newPage(); await p.goto(`http://127.0.0.1:${server.address().port}/`); await p.waitForFunction(() => window.ready);
await p.waitForTimeout(7000);
const r = await p.evaluate(() => ({ drawn0: !!document.querySelector('[data-page="0"] svg'), calls: window.calls }));
await b.close(); server.close();
console.log(JSON.stringify(r), r.drawn0 && r.calls[2] <= 4 ? 'PASS' : 'FAIL');
