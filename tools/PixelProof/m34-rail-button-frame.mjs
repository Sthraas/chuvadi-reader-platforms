// M-34 proof: a collapsed rail button's box (what accessibility reports) must sit inside the rail.
import pw from 'playwright';   // node tools/PixelProof/m34-rail-button-frame.mjs src/ChuvadiReader.Ui/wwwroot/css/shell.css
import fs from 'node:fs';
const css = fs.readFileSync(process.argv[2], 'utf8');
const html = `<!doctype html><html><head><style>:root{--sh-tools:62px;--sh-view:46px;--chvd-base:0s;--chvd-quick:0s}${css}</style></head><body>
<div class="mview" style="position:relative;width:900px;height:500px">
<div class="srail srail-tools" id="tools"><button class="rb" id="rect"><span class="cv-icon" style="width:18px;height:18px;display:inline-block"></span><span class="rb-l">Rectangle</span><span class="rb-k">R</span></button></div>
<div class="srail srail-view" id="view"><button class="rb" id="zoom"><span class="cv-icon" style="width:18px;height:18px;display:inline-block"></span><span class="rb-l">Zoom out</span></button></div>
</div></body></html>`;
const b = await pw.chromium.launch(); const p = await b.newPage(); await p.setContent(html);
const m = () => p.evaluate(() => { const r = id => document.getElementById(id).getBoundingClientRect(); const R = r('tools'), B = r('rect'), V = r('view'), Z = r('zoom');
  return { rail: [Math.round(R.left), Math.round(R.right)], button: [Math.round(B.left), Math.round(B.right)], vrail: [Math.round(V.left), Math.round(V.right)], vbutton: [Math.round(Z.left), Math.round(Z.right)],
    contentRight: Math.round(Math.max(...[...document.querySelectorAll('#rect *')].map(e => e.getBoundingClientRect().right))), centreHits: document.elementFromPoint(B.left + B.width / 2, B.top + B.height / 2)?.closest('.srail')?.id, labelShown: getComputedStyle(document.querySelector('#rect .rb-l')).opacity }; });
const closed = await m();
await p.evaluate(() => document.getElementById('tools').classList.add('open'));
const open = await m();
await b.close();
const inside = x => x.button[0] >= x.rail[0] && x.button[1] <= x.rail[1] && x.contentRight <= x.rail[1] && x.vbutton[0] >= x.vrail[0] && x.vbutton[1] <= x.vrail[1];
console.log('collapsed', JSON.stringify(closed), inside(closed) && closed.centreHits === 'tools' ? 'PASS' : 'FAIL');
console.log('open     ', JSON.stringify(open), inside(open) && open.labelShown === '1' && open.button[1] - open.button[0] > 150 ? 'PASS' : 'FAIL');
