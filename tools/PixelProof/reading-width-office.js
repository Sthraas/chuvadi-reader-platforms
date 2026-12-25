// TESTING ONLY (never shipped). D-264 (3), D-265 (W-A, X-A): the Reading width buttons work in the Word and Excel
// viewers. Word: Narrow ~600 px, Normal the file's page width (794 px portrait), Wide the window less its margins; the
// text reflows. Excel: Narrow fits the used columns to the window (>= 40 px each, long text wraps), Normal the file's
// widths, Wide each column fitted to its longest value; "File's own sizes" puts Normal back.
// Usage: a preview on <port> with CHVD_OPEN=<discharge.docx> or <realistic.xlsx> (the file opened last is in front);
//        node reading-width-office.js <port> <desktop|phone|tablet>   (checks whichever viewer is in front)
const { chromium } = require('playwright');
const [port, ff] = process.argv.slice(2);
let fail = 0;
const check = (ok, what, extra = '') => { if (!ok) fail++; console.log(`${ok ? 'PASS' : 'FAIL'}  ${what}${extra ? '  ' + extra : ''}`); };
const sizes = { desktop: { width: 1280, height: 800 }, tablet: { width: 820, height: 1180, hasTouch: true, isMobile: true }, phone: { width: 412, height: 915, hasTouch: true, isMobile: true } };
(async () => {
  const b = await chromium.launch();
  const v = sizes[ff];
  const p = await b.newPage({ viewport: { width: v.width, height: v.height }, hasTouch: !!v.hasTouch, isMobile: !!v.isMobile });
  await p.goto(`http://127.0.0.1:${port}/reader`, { waitUntil: 'networkidle' }); await p.waitForTimeout(2000);
  // Tabs: the desktop's tab strip; the phone's tab sheet (its title); the tablet has neither, so Ctrl+Tab steps to it.
  const activeName = () => p.evaluate(() => (document.querySelector('.rtab.active .rtab-name')?.textContent || document.querySelector('.ph-title')?.getAttribute('aria-label') || document.title || '').trim());
  const tab = async name => {
    const exact = new RegExp('^' + name.replace('.', '\\.') + '$');
    if (ff === 'desktop') {
      const t = p.locator('.rtab-name').filter({ hasText: exact }).first();
      if (!(await t.count())) return false;
      await t.click(); await p.waitForTimeout(1500); return true;
    }
    if (ff === 'phone') {
      await p.locator('.ph-title').click(); await p.waitForTimeout(600);
      const row = p.locator('.ph-tab-b').filter({ hasText: name }).first();
      if (!(await row.count())) return false;
      await row.click(); await p.waitForTimeout(1500); return true;
    }
    for (let i = 0; i < 4; i++) {
      const has = await p.evaluate(n => name === 'discharge.docx' ? !!document.querySelector('.dv-sheet') : !!document.querySelector('.xv-gridwrap'), name);
      if (has) return true;
      await p.keyboard.press('Control+Shift+Tab'); await p.waitForTimeout(1500);
    }
    return false;
  };
  // The width: the rail's buttons on desktop and tablet; the View card's segment where the rail isn't shown.
  const setWidth = async w => {
    const label = { narrow: 'Narrow column', normal: 'Normal width', wide: 'Wide' }[w];
    const rail = p.locator(`button.rb[aria-label="${label}"]`);
    if (await rail.count() && await rail.first().isVisible()) { await rail.first().click(); await p.waitForTimeout(1200); return; }
    const seg = () => p.locator('.fc-seg button:visible', { hasText: new RegExp('^' + w + '$') }).first();
    if (!(await seg().count())) {
      if (ff === 'phone') {
        await p.locator('button[aria-label=More]').click(); await p.waitForTimeout(600);
        await p.locator('.ph-row', { hasText: /^View/ }).first().click(); await p.waitForTimeout(600);
        await p.waitForTimeout(600); await p.locator('.ph-row', { hasText: 'View options' }).first().click({ force: true }); await p.waitForTimeout(900);
      } else {
        await p.locator('button.rb[aria-label="View"]:visible').first().click(); await p.waitForTimeout(800);
      }
    }
    await seg().click(); await p.waitForTimeout(1200);
  };
  const sheetW = () => p.evaluate(() => { const e = document.querySelector('.dv-sheet'); const s = document.querySelector('.dv-stage'); return e ? { w: Math.round(e.getBoundingClientRect().width), stage: Math.round(s.getBoundingClientRect().width) } : null; });

  // ── Excel ──
  if (await p.evaluate(() => !!document.querySelector('.xv-gridwrap'))) {
    const grid = () => p.evaluate(() => {
      const wrap = document.querySelector('.xv-gridwrap'); const canvas = document.querySelector('.xv-canvas');
      const cols = [...document.querySelectorAll('.xv-top .xv-colhdr')].map(h => ({ c: h.textContent.trim(), w: Math.round(h.getBoundingClientRect().width) }));
      return { wrapW: Math.round(wrap.getBoundingClientRect().width), canvasW: Math.round(canvas.getBoundingClientRect().width), cols, wraps: document.querySelectorAll('.xv-t.wrap').length,
        reset: !!document.querySelector('.xv-resetsizes'), used: +canvas.dataset.usedW, room: +canvas.dataset.room };
    });
    await setWidth('normal'); const n = await grid();
    await setWidth('narrow'); const nwFull = await grid();
    // A sheet that already fits its window is left as it is; a narrower window makes Narrow fit it (and shows that a
    // window change fits it again).
    if (ff === 'desktop') { await p.setViewportSize({ width: 760, height: 800 }); await p.waitForTimeout(1500); }
    const nw = await grid();
    if (ff === 'desktop') {
      check(JSON.stringify(nwFull.cols.slice(0, 8)) === JSON.stringify(n.cols.slice(0, 8)), 'Excel Narrow at 1280 px: the used columns already fit, so they are left as they are');
      await setWidth('normal'); const n760 = await grid(); await setWidth('narrow');
      const nw760 = await grid();
      check(nw760.canvasW < n760.canvasW, 'Excel Narrow at 760 px: the sheet takes less room than Normal at the same width', `${nw760.canvasW} < ${n760.canvasW}`);
      await p.setViewportSize({ width: 1280, height: 800 }); await p.waitForTimeout(1500);
    }
    await setWidth('wide'); const wd = await grid();
    console.log('excel', JSON.stringify({ n: { wrapW: n.wrapW, canvasW: n.canvasW, wraps: n.wraps, cols: n.cols.slice(0, 6) }, nw: { canvasW: nw.canvasW, wraps: nw.wraps, cols: nw.cols.slice(0, 6) }, wd: { canvasW: wd.canvasW, cols: wd.cols.slice(0, 6) } }));
    const w = (g, c) => (g.cols.find(x => x.c === c) || {}).w || 0;
    check(!n.reset, 'Excel Normal: no "File\'s own sizes" (nothing changed)');
    check(w(nw, 'A') <= w(n, 'A') && nw.cols.every(c => c.w >= 39 || c.w === 0), 'Excel Narrow: columns no wider than the file\'s, none under 40 px', JSON.stringify(nw.cols.slice(0, 6)));
    check(nw.used <= nw.room + 1 || nw.cols.every(c => c.w <= 41), `Excel Narrow on the ${ff}: the used columns fit the grid's room (or are all at the 40 px floor)`, `used ${nw.used} room ${nw.room}`);
    if (n.used > n.room + 1) check(nw.used < n.used, `Excel Narrow on the ${ff}: narrower than Normal where Normal didn't fit`, `${nw.used} < ${n.used}`);
    check(nw.reset, 'Excel Narrow offers "File\'s own sizes"');
    check(wd.cols.every((c, i) => c.w >= (n.cols[i] || { w: 0 }).w - 1), 'Excel Wide: no column narrower than the file\'s');
    check(wd.canvasW >= n.canvasW, 'Excel Wide: the sheet is at least as wide as at Normal', `${wd.canvasW} >= ${n.canvasW}`);
    await p.screenshot({ path: `/tmp/pp/width-excel-wide-${ff}.png` });
    await setWidth('narrow'); await p.screenshot({ path: `/tmp/pp/width-excel-narrow-${ff}.png` });
    // On the phone the View card sits over the sheet's bar: close it first, as a person would.
    if (await p.locator('.fcard-x:visible').count()) { await p.locator('.fcard-x:visible').first().click(); await p.waitForTimeout(500); }
    await p.locator('.xv-resetsizes').click(); await p.waitForTimeout(1200);
    const back = await grid();
    check(JSON.stringify(back.cols.slice(0, 8)) === JSON.stringify(n.cols.slice(0, 8)) && !back.reset, '"File\'s own sizes" puts Normal back', JSON.stringify(back.cols.slice(0, 4)));
    const normalOn = await p.evaluate(() => { const r = document.querySelector('button.rb[aria-label="Normal width"]'); return r ? r.classList.contains('on') : null; });
    if (normalOn !== null) check(normalOn, 'and the rail shows Normal width');
  }
  // ── Word ──
  if (await p.evaluate(() => !!document.querySelector('.dv-sheet'))) {
    await setWidth('normal'); const n = await sheetW();
    await setWidth('narrow'); const nw = await sheetW();
    await setWidth('wide'); const wd = await sheetW();
    console.log('word', JSON.stringify({ n, nw, wd }));
    if (ff === 'desktop') {
      check(n && n.w === 794, 'Word Normal is the file\'s page width (794 px A4)', JSON.stringify(n));
      check(nw && nw.w === 600, 'Word Narrow is a 600 px column', JSON.stringify(nw));
      check(wd && wd.w >= wd.stage - 60 && wd.w > 794, 'Word Wide is the window less its margins', JSON.stringify(wd));
    } else {
      check(n && nw && wd && wd.w <= wd.stage && nw.w <= n.w && n.w <= wd.w, `Word on the ${ff}: Narrow <= Normal <= Wide and all fit`, JSON.stringify({ n, nw, wd }));
    }
    await p.screenshot({ path: `/tmp/pp/width-word-${ff}.png` });
    await setWidth('normal');
  }

  console.log(fail ? `${fail} FAILED` : 'ALL PASS'); await b.close(); process.exit(fail ? 1 : 0);
})();
