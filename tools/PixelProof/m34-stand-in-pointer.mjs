// M-34 (macOS 26, rail-open path) proof: replays Mac Test's event log from run 49232918547 against the real shell.js
// in Chromium. An Accessibility press brings a touch on the icon, a stand-in mouse pointer at 0,0 that takes capture,
// then a pointerless click. The stand-in must not open the rail, must not keep capture, and the rail must be closed
// once the click has acted. A real mouse still opens the rail and keeps it open through its own click. M-30's
// 15-Intel shape (a touch capture at 0,0 on a rail) is let go too.
import pw from 'playwright';   // node tools/PixelProof/m34-stand-in-pointer.mjs src/ChuvadiReader.Ui/wwwroot/js
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
const root = process.argv[2];
const page = `<!doctype html><html><body>
<div class="srail srail-tools" id="rail"><button class="rb" id="rect">Rectangle</button></div>
<div id="page" style="width:400px;height:300px">page</div>
<script type="module">
import { watchRails } from '/shell.js';
watchRails();
window.released = []; window.tool = null;
const real = Element.prototype.releasePointerCapture;
Element.prototype.releasePointerCapture = function (id) { window.released.push(id); try { real.call(this, id); } catch {} };
document.getElementById('rect').addEventListener('click', () => { window.tool = 'rect'; });
window.ready = true;
</script></body></html>`;
const server = http.createServer((req, res) => {
  if (req.url === '/shell.js') { res.writeHead(200, { 'content-type': 'text/javascript' }); res.end(fs.readFileSync(path.join(root, 'shell.js'))); }
  else { res.writeHead(200, { 'content-type': 'text/html' }); res.end(page); }
}).listen(0);
const url = `http://127.0.0.1:${server.address().port}/`;
const b = await pw.chromium.launch(); const p = await b.newPage(); await p.goto(url); await p.waitForFunction(() => window.ready);
const run = steps => p.evaluate(async steps => {
  const seen = [];
  for (const [type, sel, init] of steps) {
    document.querySelector(sel).dispatchEvent(new PointerEvent(type, { bubbles: true, cancelable: true, composed: true, ...(init || {}) }));
    await new Promise(r => setTimeout(r, 5));
    seen.push(`${type}:${document.getElementById('rail').classList.contains('open') ? 'open' : 'shut'}`);
  }
  await new Promise(r => setTimeout(r, 20));
  const out = { seen, open: document.getElementById('rail').classList.contains('open'), released: [...window.released], tool: window.tool };
  window.released = []; window.tool = null; document.getElementById('rail').classList.remove('open');
  return out;
}, steps);
let ok = true; const check = (name, cond, r) => { console.log(name, JSON.stringify(r), cond ? 'PASS' : 'FAIL'); ok &&= cond; };
// macOS 26, run 49232918547: touch on the icon, stand-in mouse at 0,0 (over + capture), pointerless click; no pointerout ever.
// Lines 2-13 of the log (screenshots/M-34-c622-eventlog-macos26-rail-stays-open.png); touchstart/touchend and the
// mouse events with no pointer type do not reach watchRails and are left out.
const press = await run([
  ['pointerover', '#rect', { pointerType: 'touch', pointerId: 1, clientX: 1015, clientY: 169 }],
  ['pointerdown', '#rect', { pointerType: 'touch', pointerId: 1, clientX: 1015, clientY: 169 }],
  ['pointerover', '#rect', { pointerType: 'mouse', pointerId: 1, clientX: 0, clientY: 0 }],
  ['gotpointercapture', '#rect', { pointerType: 'mouse', pointerId: 1, clientX: 0, clientY: 0 }],
  ['pointerup', '#rect', { pointerType: 'touch', pointerId: 1, clientX: 1015, clientY: 169 }],
  ['pointerout', '#rect', { pointerType: 'touch', pointerId: 1, clientX: 1015, clientY: 169 }],
  ['click', '#rect', { pointerId: -1, pointerType: '', clientX: 850, clientY: 169 }],
]);
check('macOS 26 press', !press.open && press.released.includes(1) && press.tool === 'rect' && !press.seen.slice(0, 6).some(s => s.endsWith('open')), press);
await p.waitForTimeout(400);
// M-30, 15-Intel (run 49253385084's working press): a mouse already pressed, the touch pointer taking capture at 0,0,
// one click with the touch's id. The capture is let go; the click still acts.
const intel = await run([
  ['pointerover', '#rect', { pointerType: 'mouse', pointerId: 1, clientX: 30, clientY: 20, movementX: 2, buttons: 1 }],
  ['gotpointercapture', '#rect', { pointerType: 'touch', pointerId: 7, clientX: 0, clientY: 0 }],
  ['click', '#rect', { pointerType: 'mouse', pointerId: 7, clientX: 30, clientY: 20 }],
]);
check('15-Intel M-30', intel.released.includes(7) && intel.tool === 'rect', intel);
await p.waitForTimeout(450);   // past the M-30 twin-click window, so the next case's click is its own
// A real touch that takes capture where it landed keeps it.
const tap = await run([['gotpointercapture', '#rect', { pointerType: 'touch', pointerId: 9, clientX: 30, clientY: 20 }]]);
check('real touch  ', tap.released.length === 0, tap);
// A still mouse at 0,0 with no touch just before it is a real mouse: it opens the rail and keeps capture.
const still = await run([
  ['pointerover', '#rect', { pointerType: 'mouse', pointerId: 1, clientX: 0, clientY: 0 }],
  ['gotpointercapture', '#rect', { pointerType: 'mouse', pointerId: 1, clientX: 0, clientY: 0 }],
]);
check('still mouse ', still.open, still);   // opens; a capture at 0,0 on the rail is let go either way (M-30)
// A real mouse: hover opens, its own click acts and the rail stays out under it; nothing is released.
const mouse = await run([
  ['pointerover', '#rect', { pointerType: 'mouse', pointerId: 1, clientX: 30, clientY: 20, movementX: 3 }],
  ['click', '#rect', { pointerId: 1, pointerType: 'mouse', clientX: 30, clientY: 20 }],
]);
check('real mouse  ', mouse.open && mouse.released.length === 0 && mouse.tool === 'rect', mouse);
// A real mouse at the very corner (0,0) still opens the rail when it moves.
const corner = await run([['pointerover', '#rect', { pointerType: 'mouse', pointerId: 1, clientX: 0, clientY: 0, movementX: -2, movementY: -1 }]]);
check('mouse corner', corner.open, corner);
// A keyboard press (no stand-in before it) leaves a hover-opened rail alone.
const keys = await run([
  ['pointerover', '#rect', { pointerType: 'mouse', pointerId: 1, clientX: 30, clientY: 20, movementX: 3 }],
  ['click', '#rect', { pointerId: -1, pointerType: '' }],
]);
check('keyboard    ', keys.open && keys.tool === 'rect', keys);
await b.close(); server.close();
console.log(ok ? 'ALL PASS' : 'SOME FAIL'); process.exit(ok ? 0 : 1);
