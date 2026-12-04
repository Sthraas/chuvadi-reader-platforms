// TESTING ONLY (never shipped). PS13 "Ask" (D-239 1): Settings › Saving & files › Name new files offers -marked,
// (copy) and Ask. With Ask, Mark's Save as suggests the file's own name, and Save on it (the source itself) is refused
// with "Choose another name": nothing is written. Back on -marked, the same Save as writes name-edited.pdf.
// Usage: node ps13-ask.js <port> <letter.pdf>   (desktop preview started with CHVD_PICK_SAVE_DIR = the letter's folder)
const { chromium } = require('playwright');
const fs = require('fs'); const path = require('path');
const [port, LETTER] = process.argv.slice(2);
const base = `http://127.0.0.1:${port}`;
let fail = 0;
const check = (ok, what, extra = '') => { if (!ok) fail++; console.log(`${ok ? 'PASS' : 'FAIL'}  ${what}${extra ? '  ' + extra : ''}`); };
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  const naming = async label => {
    await p.goto(base + '/settings?section=saving', { waitUntil: 'networkidle' }); await p.waitForTimeout(1200);
    const row = p.locator('.set-row, .setting-row, [class*=row]', { hasText: 'Name new files' }).last();
    await row.locator('button', { hasText: label }).first().click(); await p.waitForTimeout(600);
    return { options: await row.locator('button').allTextContents(), hint: (await row.innerText()).replace(/\s+/g, ' ') };
  };
  const bytes = () => fs.readFileSync(LETTER);
  const original = bytes();

  let s = await naming('Ask');
  check(JSON.stringify(s.options.map(x => x.trim()).filter(x => ['-marked', '(copy)', 'Ask'].includes(x))) === JSON.stringify(['-marked', '(copy)', 'Ask']), 'Name new files offers -marked, (copy) and Ask', JSON.stringify(s.options));
  check(/file's own name/.test(s.hint), 'Ask says the dialog offers the file\'s own name', s.hint);
  await p.screenshot({ path: 'ps13-ask-setting.png' });

  const markAndSaveAs = async () => {
    await fetch(base + '/__preview/open?path=' + encodeURIComponent(LETTER), { method: 'POST' });
    await p.goto(base + '/reader', { waitUntil: 'networkidle' }); await p.waitForFunction(() => document.querySelectorAll('.rdesk .rpage svg').length > 0, null, { timeout: 30000 });
    await p.waitForTimeout(800);
    await p.locator('.rdesk').click({ position: { x: 20, y: 20 } }).catch(() => { }); await p.keyboard.press('2'); await p.waitForTimeout(1200);
    await p.click('button[aria-label="Rectangle"]'); await p.waitForTimeout(250);
    await p.mouse.move(600, 300); await p.mouse.down(); await p.mouse.move(700, 380, { steps: 5 }); await p.mouse.up(); await p.waitForTimeout(500);
    await p.keyboard.press('Control+Shift+S'); await p.waitForTimeout(2500);
    return p.evaluate(() => document.body.innerText);
  };
  let text = await markAndSaveAs();
  check(/Choose another name/.test(text), 'Ask: Save on the suggested name (the file itself) is refused with "Choose another name"');
  check(Buffer.compare(original, bytes()) === 0, 'and the file itself is unchanged');
  await p.screenshot({ path: 'ps13-ask-refused.png' });

  await naming('-marked');
  const edited = path.join(path.dirname(LETTER), path.basename(LETTER, '.pdf') + '-edited.pdf');
  if (fs.existsSync(edited)) fs.unlinkSync(edited);
  text = await markAndSaveAs();
  check(fs.existsSync(edited) && /Saved →/.test(text), '-marked: the same Save as writes ' + path.basename(edited));
  check(Buffer.compare(original, bytes()) === 0, 'and the file itself is still unchanged');
  check(errs.length === 0, 'no script errors', errs.join(' | '));
  console.log(fail === 0 ? 'ALL PASS' : `${fail} FAILED`); await b.close(); process.exit(fail ? 1 : 0);
})();
