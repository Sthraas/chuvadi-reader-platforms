"""D-206 / D-227: a bench session goes out as a file and comes back the same.
Per browser: on portal desktop, portal tablet and Windows, put a PDF's pages on a desk in Arrange, add a second desk,
Save session… (rail "Session…" → Save session…: one new .chuvadi-session in PREVIEW_SAVE_DIR), then in a fresh tab
(an empty bench) Open session… and compare the desks (name and page count of each) with what was saved.
Portal phone: a fresh tab opens the newest session from its ⋮ sheet ("Open session…", D-227) and must show the same desks.
Run the preview first (test/serve.sh with PREVIEW_SAVE_DIR). Usage: python session_roundtrip.py <tag>"""
import asyncio, glob, os, sys, urllib.parse
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
PDF = os.path.abspath(os.path.join(HERE, '../../../tests/ChuvadiReader.Tests/Fixtures/Pdf/inherited-cropbox.pdf'))
SAVED = os.environ.get('PREVIEW_SAVE_DIR', '/home/claude/wk/saved')
PROF = [('portal-desktop', 5101, dict(viewport={'width': 1280, 'height': 900}), False),
        ('portal-tablet', 5103, dict(viewport={'width': 1024, 'height': 768}, has_touch=True), True),
        ('windows', 5102, dict(viewport={'width': 1280, 'height': 900}), False)]
DESKS = """() => [...document.querySelectorAll('.bench-desks .desk')].map(d =>
  ((d.querySelector('.desk-name')?.value ?? d.querySelector('.desk-name')?.innerText ?? '') + ' | ' + (d.querySelector('.desk-count')?.innerText ?? '')).trim())"""

async def press(p, loc, touch):
    if touch: await loc.tap()
    else: await loc.click()

async def page(b, port, kw, path):
    ctx = await b.new_context(**kw); p = await ctx.new_page(); errs = []
    p.on('pageerror', lambda e: errs.append(str(e)[:100]))
    await p.goto(f'http://127.0.0.1:{port}{path}'); await p.wait_for_timeout(3500)
    return ctx, p, errs

async def run(tag):
    bad = 0
    async with async_playwright() as pw:
        for bn in ('chromium', 'firefox', 'webkit'):
            b = await getattr(pw, bn).launch(); saved = None
            for prof, port, kw, touch in PROF:
                r = {}
                ctx, p, errs = await page(b, port, kw, '/_preview/arrange?path=' + urllib.parse.quote(PDF))
                await press(p, p.locator('.desk-add').first, touch); await p.wait_for_timeout(800)
                saved = await p.evaluate(DESKS); r['twoDesks'] = len(saved) == 2
                before = set(glob.glob(os.path.join(SAVED, '*.chuvadi-session')))
                await press(p, p.locator('.rb[aria-label="Session…"]').first, touch); await p.wait_for_timeout(400)
                await press(p, p.locator('.bench-sessionpop .pop-item:has-text("Save session")'), touch); await p.wait_for_timeout(2000)
                new = set(glob.glob(os.path.join(SAVED, '*.chuvadi-session'))) - before
                r['savedFile'] = len(new) == 1
                await ctx.close()
                ctx, p, errs2 = await page(b, port, kw, '/bench'); errs += errs2
                r['freshIsDifferent'] = await p.evaluate(DESKS) != saved
                await press(p, p.locator('.rb[aria-label="Session…"]').first, touch); await p.wait_for_timeout(400)
                await press(p, p.locator('.bench-sessionpop .pop-item:has-text("Open session")'), touch); await p.wait_for_timeout(3000)
                back = await p.evaluate(DESKS); r['sameDesks'] = back == saved
                ok = all(r.values()) and not errs; bad += 0 if ok else 1
                print(tag, bn, prof, 'OK' if ok else 'FAIL', r, saved, '->', back, 'errors', errs); sys.stdout.flush()
                if not ok: await p.screenshot(path=f'/home/claude/wk/session-{tag}-{bn}-{prof}.png')
                await ctx.close()
            # the phone opens the newest session (the Windows profile's, saved just above) from its ⋮ sheet
            ctx, p, errs = await page(b, 5104, dict(viewport={'width': 390, 'height': 844}, has_touch=True), '/bench')
            r = {'freshIsDifferent': await p.evaluate(DESKS) != saved}
            await p.locator('.ph-ib[aria-label="More"]').first.tap(); await p.wait_for_timeout(600)
            await p.locator('.ph-sheet .ph-row:has-text("Open session")').tap(); await p.wait_for_timeout(3000)
            back = await p.evaluate(DESKS); r['sameDesks'] = back == saved
            ok = all(r.values()) and not errs; bad += 0 if ok else 1
            print(tag, bn, 'portal-phone', 'OK' if ok else 'FAIL', r, saved, '->', back, 'errors', errs); sys.stdout.flush()
            if not ok: await p.screenshot(path=f'/home/claude/wk/session-{tag}-{bn}-portal-phone.png')
            await ctx.close(); await b.close()
    print(tag, 'problems:', bad)
asyncio.run(run(sys.argv[1] if len(sys.argv) > 1 else 'run'))
