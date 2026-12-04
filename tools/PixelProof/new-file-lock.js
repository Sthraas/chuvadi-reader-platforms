// TESTING ONLY (never shipped). D-223: (1) a new file from locked files' pages keeps their lock; when they are
// locked in different ways the person picks which, and Cancel or Esc writes nothing. (3) AR18: a desk whose
// numbering and footer both show the page number asks before Bind, every time, and each answer keeps what it says.
// Usage: node new-file-lock.js <port> <a.pdf locked "a-pw"> <b.pdf locked "b-pw", no printing> <plain.pdf>
// (desktop preview on <port>; qpdf and pdftotext check the written files.)
const { chromium } = require('playwright');
const { execFileSync, spawnSync } = require('child_process');
const fs = require('fs'), path = require('path'), os = require('os');
const [port, A, B, PLAIN, NOASSEMBLE] = process.argv.slice(2);
const base = `http://127.0.0.1:${port}`;
let fail = 0;
const check = (ok, what, extra = '') => { if (!ok) fail++; console.log(`${ok ? 'PASS' : 'FAIL'}  ${what}${extra ? '  ' + extra : ''}`); };
const post = (p) => fetch(base + p, { method: 'POST' }).then(r => r.text());
const saved = (name) => {   // the newest of that name among the preview's save folders
  const found = fs.readdirSync(os.tmpdir()).filter(d => d.startsWith('chvd-mobile-preview-'))
    .map(d => path.join(os.tmpdir(), d, name)).filter(f => name && fs.existsSync(f))
    .sort((a, b) => fs.statSync(b).mtimeMs - fs.statSync(a).mtimeMs);
  return found[0] || null;
};
const opens = (file, pw) => spawnSync('qpdf', [`--password=${pw}`, '--check', file]).status === 0;
const text = (file) => execFileSync('pdftotext', ['-layout', file, '-'], { stdio: ['ignore', 'pipe', 'ignore'] }).toString();
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  const choice = () => p.evaluate(() => { const c = document.querySelector('.choiceq'); return c ? { title: c.querySelector('.closeq-title').textContent.trim(), text: c.querySelector('.closeq-text').textContent.replace(/\s+/g, ' ').trim(), options: [...c.querySelectorAll('.choiceq-option')].map(x => ({ label: x.querySelector('b').textContent.trim(), detail: (x.querySelector('.choiceq-detail')?.textContent || '').trim() })), focus: document.activeElement && document.activeElement.textContent.trim() } : null; });
  const status = () => p.evaluate(() => document.body.innerText.match(/Saved → [^\n]*/)?.[0] || '');
  const continueOps = async () => { if (await p.locator('.pageopq').count()) { await p.locator('.pageopq button', { hasText: 'Continue' }).click(); await p.waitForTimeout(400); } };
  const waitChoice = () => p.waitForSelector('.choiceq', { timeout: 10000 }).catch(() => { });

  await post('/__preview/password?path=' + encodeURIComponent(A) + '&open=a-pw');
  await post('/__preview/password?path=' + encodeURIComponent(B) + '&open=b-pw');
  await post('/__preview/arrange?path=' + encodeURIComponent(A));
  await post('/__preview/arrange?path=' + encodeURIComponent(B));
  await p.goto(base + '/bench', { waitUntil: 'networkidle' }); await p.waitForSelector('.bt-bind', { timeout: 30000 }); await p.waitForTimeout(800);

  // (1) Two locks: asked which; Esc writes nothing.
  const combine = () => p.locator('button[aria-label="Combine into one"], button[title="Combine into one"]').first().click();
  await combine(); await p.waitForSelector('.pageopq', { timeout: 8000 }).catch(() => { }); await continueOps(); await waitChoice();
  let c = await choice();
  const an = path.basename(A), bn = path.basename(B);
  check(!!c && c.title === 'Which lock should the new file have?' && /locked in different ways/.test(c.text), 'two locks: the person is asked which the new file gets', c && c.title);
  check(!!c && c.options.length === 2 && c.options[0].label === `The lock of ${an}` && c.options[1].label === `The lock of ${bn}`, 'one option per lock, named by its file', c && JSON.stringify(c.options.map(o => o.label)));
  check(!!c && c.options[0].detail === 'Opens with its password; printing, copying, changes.' && c.options[1].detail === 'Opens with its password; no printing, copying, changes.', 'each says what it allows', c && JSON.stringify(c.options.map(o => o.detail)));
  check(!!c && c.focus === 'Cancel', 'the keyboard starts on Cancel', c && c.focus);
  await p.keyboard.press('Tab'); await p.waitForTimeout(150);
  check(await p.evaluate(() => !!document.activeElement.closest('.choiceq')), 'Tab stays inside the card');
  await p.screenshot({ path: 'lock-choice-card.png' });
  const before = await status(); await p.keyboard.press('Escape'); await p.waitForTimeout(900);
  check(!(await choice()) && (await status()) === before, 'Esc: nothing is combined');

  await combine(); await continueOps(); await waitChoice();
  check(!!(await choice()), 'asked again on the next Combine (the answer is for one operation)');
  await p.locator('.choiceq-option', { hasText: `The lock of ${bn}` }).click(); await p.waitForTimeout(3000);
  const st = await status(); const out = saved(((st.split('→ ')[1] || '').split(' · ')[0]).trim());
  check(/^Saved → \S+\.pdf · 2 desks combined/.test(st) && !!out, 'picking a lock combines the desks', st);
  if (out) {
    check(spawnSync('qpdf', ['--requires-password', out]).status === 0, 'the combined file needs a password');
    check(opens(out, 'b-pw') && !opens(out, 'a-pw'), 'it opens with the chosen lock\'s password, not the other');
    const enc = execFileSync('qpdf', ['--password=b-pw', '--show-encryption', out]).toString();
    check(/print low resolution: not allowed/.test(enc), 'and keeps that lock\'s permissions (no printing)', enc.split('\n').filter(l => /print/.test(l)).join('; '));
  }

  // (3) AR18 while headers and footers are held (D-225 (1)): a desk with numbering and a footer that shows the page
  // number is not asked about, the footer is left out (and said), the numbers are written.
  await post('/__preview/arrange?path=' + encodeURIComponent(PLAIN));
  await post('/__preview/desk-numbers');
  await p.goto(base + '/bench', { waitUntil: 'networkidle' }); await p.waitForSelector('.bt-bind', { timeout: 30000 }); await p.waitForTimeout(800);
  const nDesks = await p.locator('.bt-bind').count();
  const footBtn = p.locator('button[title="Headers and footers come back with the next update."]').last();
  check(await footBtn.count() > 0 && (await footBtn.getAttribute('aria-disabled')) === 'true', 'D-225 the desk\'s Footer button is greyed and says why');
  const msgsBefore = await p.evaluate(() => document.body.innerText);
  await footBtn.click({ force: true }); await p.waitForTimeout(600);   // a press reaches an aria-disabled button, as it does for a person
  check(!(await p.locator('.modal-scrim').count()) && /Headers and footers come back with the next update\./.test(await p.evaluate(() => document.body.innerText)), 'a press says it, and no editor opens');
  const boundAfter = async (click) => {
    await p.evaluate(() => { window.__lastStatus = document.body.innerText.match(/Saved → [^\n]*/g)?.join('|') || ''; });
    await click();
    await p.waitForFunction(() => { const m = document.body.innerText.match(/Saved → [^\n]*/g); return m && document.body.innerText.match(/Saved → [^\n]*/g).join('|') !== window.__lastStatus; }, null, { timeout: 15000 }).catch(() => { });
    await p.waitForTimeout(500);
    const st = await p.evaluate(() => document.body.innerText.match(/Saved → [^\n]*/)?.[0] || '');
    return saved(((st.split('→ ')[1] || '').split(' · ')[0]).trim());
  };
  const f = await boundAfter(async () => { await p.locator('.bt-bind').nth(nDesks - 1).click(); await p.waitForTimeout(400); await continueOps(); });
  check(!(await choice()), 'Bind does not ask about two page numbers (only the numbering is written)');
  check(/The header and footer were left out: they come back with the next update\./.test(await p.evaluate(() => document.body.innerText)), 'it says the header and footer were left out');
  const t = f ? text(f) : '';
  check(!!f && /NUM-1/.test(t) && !/Pg 1/.test(t) && !/Kept/.test(t) && /\S/.test(t.replace(/NUM-\d+/g, '')), 'the file has the page numbers and the page\'s own text, and no footer', JSON.stringify((t.match(/NUM-\d+|Pg \d+|Kept/g) || []).slice(0, 4)));

  // D-225 (2): a file whose permissions forbid assembling pages asks for its permissions password before anything.
  if (NOASSEMBLE) {
    await post('/__preview/arrange?path=' + encodeURIComponent(NOASSEMBLE));
    await p.goto(base + '/bench', { waitUntil: 'networkidle' }); await p.waitForSelector('.bt-bind', { timeout: 30000 }); await p.waitForTimeout(800);
    const last = (await p.locator('.bt-bind').count()) - 1;
    await p.locator('.bt-bind').nth(last).click(); await p.waitForSelector('.pwq', { timeout: 8000 }).catch(() => { });
    const pw = () => p.evaluate(() => { const c = document.querySelector('.pwq'); return c ? { title: c.querySelector('.closeq-title').textContent.trim(), text: c.querySelector('.closeq-text').textContent.trim(), err: c.querySelector('.closeq-err')?.textContent.trim() || null, focus: document.activeElement?.classList.contains('pwq-in') } : null; });
    let q = await pw();
    check(!!q && q.title === 'Permissions password' && /permissions don't allow taking its pages into a new file/.test(q.text) && !(await p.locator('.pageopq').count()), 'D-225 Bind on a file that forbids assembling asks for its permissions password first', q && q.text);
    check(!!q && q.focus, 'the keyboard starts in the field');
    await p.keyboard.type('wrong'); await p.keyboard.press('Enter'); await p.waitForTimeout(900);
    q = await pw();
    check(!!q && /isn't this file's permissions password/.test(q.err || ''), 'a wrong password asks again and says so', q && q.err);
    await p.fill('.pwq-in', 'own-n'); await p.keyboard.press('Enter'); await p.waitForTimeout(900);
    check(!(await pw()), 'the right one closes the card');
    if (await p.locator('.pageopq').count()) { await p.locator('.pageopq button', { hasText: 'Continue' }).click(); await p.waitForTimeout(600); }
    await p.waitForTimeout(2500);
    const st = await p.evaluate(() => document.body.innerText.match(/Saved → [^\n]*/)?.[0] || '');
    check(/^Saved → \S+\.pdf/.test(st), 'then the desk binds (D-232: Saved → its file)', st);
  }

  check(errs.length === 0, 'no script errors', errs.join(' | '));
  console.log(fail === 0 ? 'ALL PASS' : `${fail} FAILED`); await b.close(); process.exit(fail ? 1 : 0);
})();
