"""Patch 44 piece 13 (M-30, M-31, D-248 (a)) on the portal: the side rails with a mouse and with a finger.
Opens a PDF; on each profile that shows rails (portal desktop, portal tablet, Windows):
 - mouse profiles: hovering the view rail opens it; a click on "Two-page" acts once and stays; moving away closes it;
 - touch profile (portal tablet): a tap on "Two-page" acts once and stays; a tap doesn't leave the rail open;
 - every profile: Enter on "Single page" (keyboard) acts once and stays.
Portal phone has no side rails (hidden by design); it is reported, not checked.
Run the preview first (test/serve.sh). Usage: python rails.py <tag> [pdf] -> one line per browser/profile."""
import asyncio, os, sys, urllib.parse
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
PDF = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, '../../../tests/ChuvadiReader.Tests/Fixtures/Pdf/inherited-cropbox.pdf'))
PROF = [('portal-desktop', 5101, dict(viewport={'width': 1280, 'height': 900}), 'mouse'),
        ('portal-tablet', 5103, dict(viewport={'width': 1024, 'height': 768}, has_touch=True), 'touch'),
        ('portal-phone', 5104, dict(viewport={'width': 390, 'height': 844}, has_touch=True), None),
        ('windows', 5102, dict(viewport={'width': 1280, 'height': 900}), 'mouse')]
PRESSED = "n => { const b=[...document.querySelectorAll('.srail-view button')].find(x=>(x.getAttribute('aria-label')||x.title||'').startsWith(n)); return b ? b.getAttribute('aria-pressed') : 'missing'; }"
OPEN = "() => !!document.querySelector('.srail-view.open')"
async def run(tag):
    bad = 0
    async with async_playwright() as pw:
        for bn in ('chromium', 'firefox', 'webkit'):
            b = await getattr(pw, bn).launch()
            for prof, port, kw, how in PROF:
                p = await (await b.new_context(**kw)).new_page(); errs = []
                p.on('pageerror', lambda e: errs.append(str(e)[:100]))
                await p.goto(f'http://127.0.0.1:{port}/_preview/open?path=' + urllib.parse.quote(PDF))
                await p.wait_for_timeout(4000)
                rail = p.locator('.srail-view')
                if how is None:
                    w = await p.evaluate("() => Math.round(document.querySelector('.srail-view')?.getBoundingClientRect().width || 0)")
                    print(tag, bn, prof, 'no side rails (width', w, ')', 'errors', errs); await p.context.close(); continue
                two = rail.locator('button[aria-label^="Two-page"], button[title^="Two-page"]').first
                one = rail.locator('button[aria-label^="Single page"], button[title^="Single page"]').first
                r = {}
                if how == 'mouse':
                    await rail.hover(); await p.wait_for_timeout(300); r['hoverOpens'] = await p.evaluate(OPEN)
                    await two.click(); await p.wait_for_timeout(700); r['clickOnce'] = await p.evaluate(PRESSED, 'Two-page') == 'true'
                    await p.mouse.move(640, 450); await p.mouse.move(700, 500); await p.wait_for_timeout(300)
                    r['leaveCloses'] = not await p.evaluate(OPEN)
                else:
                    await two.tap(); await p.wait_for_timeout(700); r['tapOnce'] = await p.evaluate(PRESSED, 'Two-page') == 'true'
                    r['tapLeavesClosed'] = not await p.evaluate(OPEN)
                await one.focus(); await p.keyboard.press('Enter'); await p.wait_for_timeout(700)
                r['enterOnce'] = await p.evaluate(PRESSED, 'Single page') == 'true'
                ok = all(r.values()) and not errs; bad += 0 if ok else 1
                print(tag, bn, prof, 'OK' if ok else 'FAIL', r, 'errors', errs); sys.stdout.flush()
                if not ok: await p.screenshot(path=f'/home/claude/wk/rails-{tag}-{bn}-{prof}.png')
                await p.context.close()
            await b.close()
    print(tag, 'problems:', bad)
asyncio.run(run(sys.argv[1] if len(sys.argv) > 1 else 'run'))
