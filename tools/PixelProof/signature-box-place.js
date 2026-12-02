// TESTING ONLY. D-228 proof, part 1. Preview with: CHVD_FF=desktop CHVD_SIGBOX=1 CHVD_PFX=<made-up-test.pfx> CHVD_IMAGE=<made-up-scribble.png>
// CHVD_OPEN=<made-up-letter.pdf> TZ=Asia/Kolkata on port 5330 (files: fixtures/make-signature-box-files.py). Screenshots go beside this script.
// TESTING ONLY. D-228 proofs: place, fill, picture, drag, resize, sign, re-sign over it, turn the box off.
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  const shot = async n => { await p.waitForTimeout(700); await p.screenshot({ path: __dirname + '/' + n + '.png' }); };
  await p.goto('http://127.0.0.1:5330/', { waitUntil: 'networkidle' }); await p.waitForTimeout(2500);
  await p.click('text=made-up-let'); await p.waitForTimeout(1500);
  await p.click('text=Protect'); await p.waitForTimeout(800);
  await p.click('button:has-text("Sign with certificate"), [title^="Sign with certificate"]'); await p.waitForTimeout(2000);
  await p.click('button:has-text("Choose certificate")'); await p.waitForTimeout(500);
  await p.fill('input[placeholder="Certificate password"]', 'pw');
  await p.fill('input[placeholder="Reason (optional)"]', 'Approved');
  await p.fill('input[placeholder="Location (optional)"]', 'Pune'); await p.waitForTimeout(500);
  await p.check('label:has-text("Add the reason line") input'); await p.check('label:has-text("Add the place line") input');
  await p.click('button:has-text("Add a signature picture")'); await p.waitForTimeout(800);
  await shot('s2-filled-default-spot');
  // drag the box up to the "Signed:" line, then make it a little smaller
  const box = await p.$('.sb-box'); const bb = await box.boundingBox();
  const page = await p.$('.sb-layer'); const pb = await page.boundingBox();
  await p.mouse.move(bb.x + 30, bb.y + 20); await p.mouse.down();
  await p.mouse.move(pb.x + pb.width * 0.20, pb.y + pb.height * 0.73, { steps: 12 }); await p.mouse.up(); await p.waitForTimeout(400);
  const r = await (await p.$('.sb-resize')).boundingBox();
  await p.mouse.move(r.x + 5, r.y + 5); await p.mouse.down(); await p.mouse.move(r.x - 40, r.y - 8, { steps: 8 }); await p.mouse.up();
  await shot('s3-moved-and-resized');
  await p.click('button:has-text("Save signed copy")'); await p.waitForTimeout(4000);
  await shot('s4-signed-copy-opened');
  console.log('tabs:', await p.$$eval('.rtab, [role=tab]', e => e.map(x => x.innerText.trim()).join(' | ')));
  console.log('errors', errs, 'notes', await p.$$eval('.toast, .notify, [role=status]', e => e.map(x => x.innerText).join(' / ')));
  await b.close();
})();
