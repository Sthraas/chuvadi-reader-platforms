"""D-266 (3) and (4) in Arrange on the portal (and the Windows profile).
(3) A saved template can be deleted from the desk menu after a second press (Delete / Keep); Keep keeps it; Delete
    removes it ("No templates yet"). In the phone and tablet sheet the template's rows and its delete button are
    finger-sized (44 px).
(4) The Crop card warns that cropped-out content stays in the file, and the warning is on screen on every profile.
    On a keyboard profile, R with no page selected turns nothing and says how to select.
Portal desktop, tablet, phone and Windows, three browsers. Run the preview first (test/serve.sh).
Usage: python bench_d266.py <tag>"""
import asyncio, os, sys, urllib.parse
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
PDF = os.path.abspath(os.path.join(HERE, '../../../tests/ChuvadiReader.Tests/Fixtures/Pdf/inherited-cropbox.pdf'))
PROF = [('portal-desktop', 5101, dict(viewport={'width': 1280, 'height': 900}), False),
        ('portal-tablet', 5103, dict(viewport={'width': 1024, 'height': 768}, has_touch=True), True),
        ('portal-phone', 5104, dict(viewport={'width': 390, 'height': 844}, has_touch=True), True),
        ('windows', 5102, dict(viewport={'width': 1280, 'height': 900}), False)]
ROWS = """() => { const r = [...document.querySelectorAll('.desk-menu-tplrow')].filter(e => e.getBoundingClientRect().height > 0);
 if (!r.length) return null; const row = r[0], x = row.querySelector('.desk-menu-tplx'), t = row.querySelector('.desk-menu-tpl');
 return {n: r.length, rowH: Math.round(row.getBoundingClientRect().height), xW: x ? Math.round(x.getBoundingClientRect().width) : 0,
         tplH: t ? Math.round(t.getBoundingClientRect().height) : 0}; }"""
CONFIRM = """() => { const a = document.querySelector('.desk-menu-tplask'); return a ? {ask: a.textContent.trim(),
 btns: [...document.querySelectorAll('.desk-menu-tplrow .desk-menu-tpldel')].map(b => b.textContent.trim())} : null; }"""
NOTE = "() => !!document.querySelector('.desk-menu-note') && document.querySelector('.desk-menu-note').textContent.includes('No templates yet')"
STATUS = "() => (document.querySelector('.bench-status')?.textContent || '').trim()"
WARN = """() => { const w = document.querySelector('.crop-modal .crop-warn'); if (!w) return null; const r = w.getBoundingClientRect();
 return {text: w.textContent.trim(), inView: r.top >= 0 && r.bottom <= innerHeight + 0.5 && r.width > 0}; }"""
ROT = "() => [...document.querySelectorAll('.bench-desks .desk .bthumb')].map(t => getComputedStyle(t.querySelector('svg') || t).transform).join('|')"

async def menu(p, touch):
    m = p.locator('.desk-more').first
    if touch: await m.tap()
    else: await m.click()
    await p.wait_for_timeout(800)

async def press(p, loc, touch):
    if touch: await loc.tap()
    else: await loc.click()
    await p.wait_for_timeout(700)

async def close_menu(p):
    await p.keyboard.press('Escape'); await p.wait_for_timeout(400)
    if await p.locator('.ph-sheet:has(.desk-menu-sheet)').count():
        await p.mouse.click(5, 5); await p.wait_for_timeout(500)

async def run(tag):
    bad = 0
    async with async_playwright() as pw:
        for bn in (os.environ.get('BROWSERS') or 'chromium firefox webkit').split():
            b = await getattr(pw, bn).launch()
            for prof, port, kw, touch in [x for x in PROF if not os.environ.get('PROFS') or x[0] in os.environ['PROFS'].split()]:
                ctx = await b.new_context(**kw); p = await ctx.new_page(); errs = []; r = {}; info = {}
                p.on('pageerror', lambda e: errs.append(str(e)[:100]))
                await p.goto(f'http://127.0.0.1:{port}/_preview/arrange?path=' + urllib.parse.quote(PDF)); await p.wait_for_timeout(3500)
                # (3) save a template, then Keep, then Delete
                await menu(p, touch)
                await press(p, p.locator('.desk-menu button', has_text='Save as template').first, touch)
                r['saved'] = 'Saved desk settings as template' in await p.evaluate(STATUS)
                await close_menu(p); await menu(p, touch)
                rows = await p.evaluate(ROWS); info['rows'] = rows
                r['row'] = bool(rows)
                if rows and touch: r['finger44'] = rows['tplH'] >= 44 and rows['xW'] >= 44
                if rows:
                    await press(p, p.locator('.desk-menu-tplx').first, touch)
                    c = await p.evaluate(CONFIRM) or {}; info['confirm'] = c
                    r['asks'] = c.get('ask', '').startswith('Delete "') and c.get('btns') == ['Delete', 'Keep']
                    await press(p, p.locator('.desk-menu-tpldel', has_text='Keep').first, touch)
                    r['keepKeeps'] = (await p.evaluate(ROWS) or {}).get('n') == rows['n'] and not await p.evaluate(CONFIRM)
                    await press(p, p.locator('.desk-menu-tplx').first, touch)
                    await press(p, p.locator('.desk-menu-tpldel', has_text='Delete').first, touch)
                    r['deleted'] = 'Deleted template' in await p.evaluate(STATUS)
                    await close_menu(p); await menu(p, touch)
                    r['gone'] = await p.evaluate(NOTE)
                await close_menu(p)
                # (4) R with nothing selected (keyboard profiles)
                if not touch:
                    # make the desk the active one (click a page), then clear the selection
                    await p.locator('.bench-desks .desk .bpage-num').first.click(); await p.wait_for_timeout(400)
                    await p.keyboard.press('Escape'); await p.wait_for_timeout(400)
                    info['selAfterEsc'] = await p.locator('.bench-desks .bpage.sel').count()
                    before = await p.evaluate(ROT)
                    await p.keyboard.press('r'); await p.wait_for_timeout(700)
                    st = await p.evaluate(STATUS); info['r'] = st
                    r['rTurnsNothing'] = await p.evaluate(ROT) == before and st.startswith('Select the pages to turn first')
                # (4) the Crop card's warning, on screen
                if touch:
                    await p.locator('.bench-desks .desk .bpage-num').first.tap(force=True); await p.wait_for_timeout(600)
                    # (WebKit's forced tap can land on the tile's own Crop button and open the card straight away)
                    if not await p.locator('.crop-modal').count():
                        await menu(p, touch)
                        crop = p.locator('.desk-menu button', has_text='Crop this page').first
                        if await crop.count(): await press(p, crop, touch)
                else:
                    await p.locator('.bench-desks .desk .bpage').first.hover(); await p.wait_for_timeout(300)
                    await p.locator('button[title="Crop this page"]').first.click(force=True); await p.wait_for_timeout(900)
                w = await p.evaluate(WARN) or {}; info['warn'] = w.get('inView')
                r['cropWarns'] = 'hidden, not removed' in w.get('text', '') and 'Redact' in w.get('text', '') and w.get('inView') is True
                ok = all(r.values()) and not errs; bad += 0 if ok else 1
                print(tag, bn, prof, 'OK' if ok else 'FAIL', {k: v for k, v in r.items() if not v} or 'all', info, 'errors', errs); sys.stdout.flush()
                if not ok: await p.screenshot(path=f'/home/claude/wk/d266-{tag}-{bn}-{prof}.png')
                await ctx.close()
            await b.close()
    print(tag, 'problems:', bad)
asyncio.run(run(sys.argv[1] if len(sys.argv) > 1 else 'run'))
