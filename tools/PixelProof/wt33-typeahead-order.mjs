// WT-33 proof: Ctrl K, then "layer" typed with the field arriving while the keys come; the letters keep their order.
import pw from 'playwright';   // node tools/PixelProof/wt33-typeahead-order.mjs src/ChuvadiReader.Ui/wwwroot/js/shell.js
import http from 'node:http';
import fs from 'node:fs';
const js = fs.readFileSync(process.argv[2], 'utf8');
const html = `<!doctype html><html><body><div id="page">page</div><script type="module">
import * as s from '/shell.js';
window.opened = 0;
s.init({ invokeMethodAsync: (name, c) => { if (name === 'OnShellKey' && c === 'Ctrl K') { window.opened++;
  setTimeout(() => { const i = document.createElement('input'); i.id = 'bar'; document.body.appendChild(i); i.focus(); }, window.fieldDelay); } return Promise.resolve(); } });
window.ready = true;</script></body></html>`;
const server = http.createServer((q, r) => { if (q.url === '/shell.js') { r.writeHead(200, { 'content-type': 'text/javascript' }); r.end(js); } else { r.writeHead(200, { 'content-type': 'text/html' }); r.end(html); } }).listen(0);
const url = `http://127.0.0.1:${server.address().port}/`;
const results = {};
for (const [name, bt] of [['chromium', pw.chromium], ['webkit', pw.webkit], ['firefox', pw.firefox]]) {
  let b; try { b = await bt.launch(); } catch { results[name] = 'not installed'; continue; }
  let ok = 0, bad = [];
  for (let i = 0; i < 20; i++) {
    const p = await b.newPage(); await p.goto(url); await p.waitForFunction(() => window.ready);
    await p.evaluate(d => window.fieldDelay = d, 40 + (i % 5) * 15);   // the field arrives part-way through the word
    await p.click('#page'); await p.keyboard.press('Control+k');
    for (const ch of 'layer') { await p.keyboard.type(ch); await p.waitForTimeout(12); }
    await p.waitForTimeout(250);
    const v = await p.evaluate(() => document.getElementById('bar')?.value ?? null);
    if (v === 'layer') ok++; else bad.push(v);
    await p.close();
  }
  results[name] = `${ok}/20` + (bad.length ? ' ' + JSON.stringify(bad.slice(0, 4)) : '');
  await b.close();
}
server.close();
console.log(JSON.stringify(results));
