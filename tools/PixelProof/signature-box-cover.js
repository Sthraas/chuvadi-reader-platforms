// TESTING ONLY. D-228 proof, part 2: run after part 1 with CHVD_OPEN="<made-up-turned.pdf>;<the signed copy, renamed signed-once.pdf>".
// TESTING ONLY. D-228 proofs: a second signature's box over the first is named (not blocked); the box turned off.
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  const shot = async n => { await p.waitForTimeout(700); await p.screenshot({ path: __dirname + '/' + n + '.png' }); };
  await p.goto('http://127.0.0.1:5330/', { waitUntil: 'networkidle' }); await p.waitForTimeout(2500);
  await p.click('text=signed-on'); await p.waitForTimeout(1500);
  await p.click('text=Protect'); await p.waitForTimeout(800);
  await p.click('button:has-text("Sign with certificate"), [title^="Sign with certificate"]'); await p.waitForTimeout(2000);
  await p.click('button:has-text("Choose certificate")'); await p.fill('input[placeholder="Certificate password"]', 'pw'); await p.waitForTimeout(500);
  await shot('s6-second-signature-default-spot');
  const box = await p.$('.sb-box'); const bb = await box.boundingBox();
  const lay = await (await p.$('.sb-layer')).boundingBox();
  await p.mouse.move(bb.x + 30, bb.y + 20); await p.mouse.down();
  await p.mouse.move(lay.x + lay.width * 0.10, lay.y + lay.height * 0.70, { steps: 12 }); await p.mouse.up();
  await shot('s7-covers-earlier-box-warning');
  console.log('warning:', await p.$$eval('.sb-warn', e => e.map(x => x.innerText)));
  await p.click('button:has-text("Don\'t show a box on the page")'); await shot('s8-box-turned-off');
  console.log('boxes after off:', await p.$$eval('.sb-box', e => e.length));
  await p.click('button:has-text("Show a box on the page")'); await p.waitForTimeout(800);
  console.log('boxes after on:', await p.$$eval('.sb-box', e => e.length));
  // the turned page
  await p.click('text=made-up-tur'); await p.waitForTimeout(1500);
  await p.click('text=Protect'); await p.waitForTimeout(600);
  const open = await p.$$('.sb-box'); if (open.length === 0) { await p.click('button:has-text("Sign with certificate"), [title^="Sign with certificate"]'); await p.waitForTimeout(1500); }
  await shot('s9-turned-page-box');
  console.log('errors', errs);
  await b.close();
})();
