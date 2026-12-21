// M-30 (D-248 a) proof: replays Mac Test's 15-Intel event log (run 49157078211) and the macOS 26 log against the
// real shell.js, in Chromium, WebKit and Firefox. Counts how many clicks reach a toggle.
import pw from 'playwright'; const { chromium, webkit, firefox } = pw;   // node tools/PixelProof/m30-rail-twin-click.mjs src/ChuvadiReader.Ui/wwwroot/js
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
const root = process.argv[2];
const page = `<!doctype html><html><body>
<div class="srail srail-view" id="rail"><button class="rb" id="eye">eye</button><button class="rb" id="zoom">zoom</button></div>
<div id="page" style="width:400px;height:300px">page</div>
<script type="module">
import { watchRails } from '/shell.js';
watchRails();
window.toggled = 0; window.zooms = 0; window.on = false;
document.getElementById('eye').addEventListener('click', () => { window.on = !window.on; window.toggled++; });
document.getElementById('zoom').addEventListener('click', () => { window.zooms++; });
window.ready = true;
</script></body></html>`;
const server = http.createServer((req, res) => {
  if (req.url === '/shell.js') { res.writeHead(200, { 'content-type': 'text/javascript' }); res.end(fs.readFileSync(path.join(root, 'shell.js'))); }
  else { res.writeHead(200, { 'content-type': 'text/html' }); res.end(page); }
}).listen(0);
const url = `http://127.0.0.1:${server.address().port}/`;
async function replay(p, steps) {
  return p.evaluate(steps => {
    const out = [];
    for (const [type, sel, init] of steps) {
      const el = document.querySelector(sel);
      const ctor = type.startsWith('pointer') || type === 'click' || type === 'gotpointercapture' ? PointerEvent : (type.startsWith('touch') ? Event : MouseEvent);
      el.dispatchEvent(new ctor(type, { bubbles: true, cancelable: true, composed: true, ...(init || {}) }));
      out.push(`${type}${init && init.pointerType ? ' ' + init.pointerType + ' ' + init.pointerId : ''} open=${document.getElementById('rail').classList.contains('open')}`);
    }
    return { out, toggled: window.toggled, on: window.on, zooms: window.zooms, open: document.getElementById('rail').classList.contains('open') };
  }, steps);
}
const T = { pointerType: 'touch', pointerId: 161222398 }, M1 = { pointerType: 'mouse', pointerId: 1 }, MT = { pointerType: 'mouse', pointerId: 161222398 };
// The miss on 15-Intel (P26 first click), as logged.
const intelMiss = [['pointerover', '#eye', T], ['pointerdown', '#eye', T], ['touchstart', '#eye'], ['mouseover', '#eye'], ['mousedown', '#eye'],
  ['pointerup', '#eye', T], ['pointerout', '#eye', { ...T, relatedTarget: null }], ['touchend', '#eye'], ['pointerup', '#eye', M1], ['mouseup', '#eye'],
  ['click', '#eye', M1], ['mousedown', '#eye'], ['mouseup', '#eye'], ['click', '#eye', MT]];
// A working click on the same VM (bisect v7): one click.
const intelWorks = [['pointerdown', '#eye', M1], ['pointerover', '#eye', T], ['pointerdown', '#eye', T], ['touchstart', '#eye'], ['mouseup', '#eye'],
  ['pointerup', '#eye', T], ['pointerout', '#eye', T], ['touchend', '#eye'], ['mousedown', '#eye'], ['mouseup', '#eye'], ['click', '#eye', MT]];
// macOS 26 / 15: mouse only.
const mac26 = [['pointerover', '#eye', M1], ['mouseover', '#eye'], ['pointerdown', '#eye', M1], ['mousedown', '#eye'], ['pointerup', '#eye', M1], ['mouseup', '#eye'], ['click', '#eye', M1]];
let failed = 0;
const check = (name, ok, detail) => { console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${ok ? '' : ' — ' + detail}`); if (!ok) failed++; };
for (const [bname, b] of [['chromium', chromium], ['webkit', webkit], ['firefox', firefox]]) {
  let browser;
  try { browser = await b.launch(); } catch (e) { console.log(`SKIP ${bname}: ${e.message.split('\n')[0]}`); continue; }
  const run = async (steps, extra) => { const p = await browser.newPage(); await p.goto(url); await p.waitForFunction(() => window.ready); const r = await replay(p, steps); if (extra) Object.assign(r, await extra(p)); await p.close(); return r; };
  let r = await run(intelMiss);
  check(`${bname}: 15-Intel miss log → the toggle acts once and stays on`, r.toggled === 1 && r.on === true, JSON.stringify(r));
  check(`${bname}: 15-Intel miss log → a touch hover and lift leave the rail as it was (closed)`, r.out[0].endsWith('open=false') && r.out[6].endsWith('open=false'), r.out.join(' | '));
  r = await run(intelWorks);
  check(`${bname}: 15-Intel working log → one toggle`, r.toggled === 1 && r.on, JSON.stringify(r));
  r = await run(mac26);
  check(`${bname}: macOS 26 log → one toggle, the rail opens for the mouse`, r.toggled === 1 && r.on && r.out[0].endsWith('open=true'), JSON.stringify(r));
  // A real double-click (one pointer) still gives two clicks.
  r = await run([['click', '#zoom', M1], ['click', '#zoom', M1]]);
  check(`${bname}: a real double-click on Zoom in still zooms twice`, r.zooms === 2, JSON.stringify(r));
  // Keyboard clicks (no pointer type) are never twins.
  r = await run([['click', '#zoom', { pointerId: -1, pointerType: '' }], ['click', '#zoom', M1]]);
  check(`${bname}: a key press then a click both act`, r.zooms === 2, JSON.stringify(r));
  // A twin after 400 ms is a separate click.
  r = await run([], async p => p.evaluate(async () => {
    const z = document.getElementById('zoom');
    z.dispatchEvent(new PointerEvent('click', { bubbles: true, pointerId: 1, pointerType: 'mouse' }));
    await new Promise(res => setTimeout(res, 450));
    z.dispatchEvent(new PointerEvent('click', { bubbles: true, pointerId: 7, pointerType: 'touch' }));
    return { zooms: window.zooms };
  }));
  check(`${bname}: two pointers 450 ms apart both act`, r.zooms === 2, JSON.stringify(r));
  // The rail closes when the mouse leaves, and on a press outside; not on a touch lift.
  r = await run([['pointerover', '#eye', M1], ['pointerout', '#eye', { ...M1, relatedTarget: null }]]);
  check(`${bname}: the mouse leaving closes the rail`, r.open === false, JSON.stringify(r));
  r = await run([['pointerover', '#eye', M1], ['pointerout', '#eye', T], ['pointerdown', '#page', T]]);
  check(`${bname}: a touch lift keeps it; a press outside closes it`, r.out[1].endsWith('open=true') && r.open === false, r.out.join(' | '));
  await browser.close();
}
server.close();
console.log(failed ? `${failed} FAILED` : 'ALL PASS');
process.exit(failed ? 1 : 0);
