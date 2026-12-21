// TESTING ONLY (never shipped). B-38: Mark on a file whose permissions forbid changes asks for the permissions
// password, and the field takes typing. B-39: Save as from a locked file whose permissions password wasn't given
// shows, on its own line, that the copy's permissions password is new.
// Usage: node locked-mark.js <port> <restricted.pdf (owner "chuvadi-owner")> <locked-changes-allowed.pdf>
// (desktop preview on <port>).
const { chromium } = require('playwright');
const [port, RESTRICTED, ALLOWED] = process.argv.slice(2);
const base = `http://127.0.0.1:${port}`;
let fail = 0;
const check = (ok, what, extra = '') => { if (!ok) fail++; console.log(`${ok ? 'PASS' : 'FAIL'}  ${what}${extra ? '  ' + extra : ''}`); };
const post = (path) => fetch(base + path, { method: 'POST' }).then(r => r.text());
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  for (const f of [RESTRICTED, ALLOWED]) await post('/__preview/open?path=' + encodeURIComponent(f));
  await p.goto(base + '/reader', { waitUntil: 'networkidle' });
  const name = f => f.split('/').pop();
  const sw = async f => { await p.locator('.rtab', { hasText: name(f) }).first().click(); await p.waitForFunction(() => document.querySelectorAll('.rdesk .rpage svg').length > 0, null, { timeout: 30000 }); await p.waitForTimeout(700); };
  const lockCard = () => p.evaluate(() => { const c = [...document.querySelectorAll('.fcard, .float-card, [class*="fcard"]')].find(e => /Permissions password|Open password/.test(e.textContent)); return c ? { text: c.textContent.replace(/\s+/g, ' ').trim(), value: c.querySelector('input[type=password]')?.value ?? null, err: c.querySelector('.fc-status.err')?.textContent.trim() || null } : null; });
  const markOn = () => p.evaluate(() => !!document.querySelector('button[aria-label="Rectangle"]'));
  const shellMode = () => p.evaluate(() => (document.querySelector('.lb-mode.on')?.getAttribute('title') || '').replace(/ \(.*$/, ''));

  // ── B-38 ──
  await sw(RESTRICTED);
  await p.keyboard.press('2'); await p.waitForTimeout(1200);
  let c = await lockCard();
  check(!!c && /Permissions password/.test(c.text), 'Mark on a file that forbids changes asks for the permissions password', c && c.text.slice(0, 90));
  check(!(await markOn()) && (await shellMode()) === 'Read', 'and Mark is not on yet: the shell says Read (it said Mark, so each render asked again and emptied the field)', await shellMode());
  await p.click('.fcards input[type=password]');
  await p.keyboard.type('abc', { delay: 120 }); await p.waitForTimeout(800);
  c = await lockCard();
  check(!!c && c.value === 'abc', 'B-38 the field keeps what is typed', c && JSON.stringify(c.value));
  await p.keyboard.press('Enter'); await p.waitForTimeout(1200);
  c = await lockCard();
  check(!!c && !!c.err && c.value === 'abc', 'a wrong password says so and keeps the card and the field', c && `${c.err} / ${c.value}`);
  await p.fill('.fcards input[type=password]', 'chuvadi-owner'); await p.keyboard.press('Enter'); await p.waitForTimeout(1500);
  check(!(await lockCard()) && (await markOn()), 'the right password closes the card and Mark is on');
  check((await shellMode()) === 'Mark', 'the shell shows Mark', await shellMode());

  // ── B-39 ──
  await sw(ALLOWED);
  if (!(await markOn())) { await p.keyboard.press('2'); await p.waitForTimeout(1000); }
  check(!(await lockCard()) && (await markOn()), 'a locked file that allows changes goes straight into Mark');
  await p.click('button[aria-label="Rectangle"]'); await p.waitForTimeout(250);
  await p.mouse.move(600, 300); await p.mouse.down(); await p.mouse.move(700, 380, { steps: 5 }); await p.mouse.up(); await p.waitForTimeout(500);
  await p.mouse.click(650, 300); await p.waitForTimeout(400);   // the mark stays selected, as a person leaves it
  await p.keyboard.press('Control+Shift+S'); await p.waitForTimeout(2500);
  const card = await p.evaluate(() => { const c = [...document.querySelectorAll('.fcards *')].find(e => e.classList?.contains('fc-savenote')); const st = [...document.querySelectorAll('.fcards .fc-status')].map(e => e.textContent.trim()); return { note: c ? c.textContent.trim() : null, size: c ? getComputedStyle(c).fontSize : null, visible: c ? c.getBoundingClientRect().height > 0 : false, status: st }; });
  check(card.status.some(s => /^Saved →/.test(s)), 'B-39 Save as shows "Saved →"', JSON.stringify(card.status));
  check(card.visible && /permissions password is new, and no one holds it/.test(card.note || ''), 'B-39 and, on its own line, that the copy\'s permissions password is new', card.note);
  check(card.size === '12px', 'in body type, not the 11 px status line', card.size);
  await p.screenshot({ path: 'b39-note.png' });

  check(errs.length === 0, 'no script errors', errs.join(' | '));
  console.log(fail === 0 ? 'ALL PASS' : `${fail} FAILED`); await b.close(); process.exit(fail ? 1 : 0);
})();
