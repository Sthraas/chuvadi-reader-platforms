// M-36 proof: Ctrl F, then "page" typed while the Find box is drawn but not yet focused (the 15-Intel VM focused it
// more than 1.5 s later). The whole word reaches the box, in order. Real shell.js, Chromium; the page stands in for
// reader.js, which opens Find on Ctrl F and focuses the box after `delay`.
import pw from 'playwright';   // node tools/PixelProof/m36-find-typeahead.mjs src/ChuvadiReader.Ui/wwwroot/js/shell.js
import http from 'node:http';
import fs from 'node:fs';
const js = fs.readFileSync(process.argv[2], 'utf8');
const html = `<!doctype html><html><body><div class="rdesk" id="page" tabindex="0">page</div><script type="module">
import * as s from '/shell.js';
s.init({ invokeMethodAsync: () => Promise.resolve() });
window.pageKeys = '';
document.addEventListener('keydown', e => {
  if ((e.ctrlKey || e.metaKey) && e.key === 'f') { e.preventDefault();
    const i = document.createElement('input'); i.className = 'rfind-box'; i.id = 'find'; document.body.appendChild(i);   // drawn at once
    setTimeout(() => i.focus(), window.delay); return; }                                                                  // focused later
  if (e.key.length === 1 && !(document.activeElement && document.activeElement.tagName === 'INPUT')) window.pageKeys += e.key;   // what the page would take as one-key commands
});
window.ready = true;</script></body></html>`;
const server = http.createServer((q, r) => { if (q.url === '/shell.js') { r.writeHead(200, { 'content-type': 'text/javascript' }); r.end(js); } else { r.writeHead(200, { 'content-type': 'text/html' }); r.end(html); } }).listen(0);
const url = `http://127.0.0.1:${server.address().port}/`;
const b = await pw.chromium.launch();
let ok = true;
for (const [delay, startAfter] of [[30, 0], [400, 100], [1700, 1500], [2400, 300], [2400, 2000]]) {
  const p = await b.newPage(); await p.goto(url); await p.waitForFunction(() => window.ready);
  await p.evaluate(d => window.delay = d, delay);
  await p.focus('#page'); await p.keyboard.press('Control+f'); await p.waitForTimeout(startAfter);
  for (const ch of 'page') { await p.keyboard.type(ch); await p.waitForTimeout(80); }   // NEW-4's four key presses, 80 ms apart
  await p.waitForTimeout(Math.max(0, delay - startAfter) + 300);
  const r = await p.evaluate(() => ({ box: document.getElementById('find')?.value, pageKeys: window.pageKeys }));
  const pass = r.box === 'page' && r.pageKeys === '';
  ok &&= pass; console.log(`focus after ${delay} ms, typing from ${startAfter} ms`, JSON.stringify(r), pass ? 'PASS' : 'FAIL');
  await p.close();
}
// Typing after the box has the focus is unchanged.
{
  const p = await b.newPage(); await p.goto(url); await p.waitForFunction(() => window.ready);
  await p.evaluate(() => window.delay = 20); await p.focus('#page'); await p.keyboard.press('Control+f'); await p.waitForTimeout(200);
  await p.keyboard.type('zephyrine', { delay: 30 }); await p.waitForTimeout(100);
  const v = await p.evaluate(() => document.getElementById('find').value);
  ok &&= v === 'zephyrine'; console.log('typing after focus', JSON.stringify(v), v === 'zephyrine' ? 'PASS' : 'FAIL');
  await p.close();
}
await b.close(); server.close();
console.log(ok ? 'ALL PASS' : 'SOME FAIL'); process.exit(ok ? 0 : 1);
