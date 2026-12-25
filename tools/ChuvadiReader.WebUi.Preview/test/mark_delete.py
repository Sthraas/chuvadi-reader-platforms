"""D-264 (1) on the portal (and the Windows profile): in Mark, Del or Backspace removes the selected mark, Ctrl+Z brings
it back, and never while the focus is in a text box (Backspace there edits its words). The browser's own Backspace
(back navigation in older browsers) must not fire: the page stays. Portal desktop, portal tablet and Windows, three
browsers (the phone's Mark has no keyboard). Run the preview first (test/serve.sh). Usage: python mark_delete.py <tag>"""
import asyncio, os, sys, urllib.parse
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
PDF = os.path.abspath(os.path.join(HERE, '../../../tests/ChuvadiReader.Tests/Fixtures/Pdf/inherited-cropbox.pdf'))
PROF = [('portal-desktop', 5101, dict(viewport={'width': 1440, 'height': 900})),
        ('portal-tablet', 5103, dict(viewport={'width': 1024, 'height': 768}, has_touch=True)),
        ('windows', 5102, dict(viewport={'width': 1440, 'height': 900}))]
SHAPES = "() => document.querySelectorAll('.mk-shape').length"
BOXES = "() => document.querySelectorAll('.mk-text').length"
SEL = "() => !!document.querySelector('.mk-layer .sel')"
LAYER = "() => { const e = document.querySelector('.mk-layer').getBoundingClientRect(); return {x: e.left, y: e.top, w: e.width, h: e.height}; }"

async def run(tag):
    bad = 0
    async with async_playwright() as pw:
        for bn in ('chromium', 'firefox', 'webkit'):
            b = await getattr(pw, bn).launch()
            for prof, port, kw in PROF:
                ctx = await b.new_context(**kw); p = await ctx.new_page(); errs = []; r = {}
                p.on('pageerror', lambda e: errs.append(str(e)[:100]))
                await p.goto(f'http://127.0.0.1:{port}/_preview/open?path=' + urllib.parse.quote(PDF)); await p.wait_for_timeout(4000)
                url0 = p.url
                await p.mouse.click(5, 450); await p.keyboard.press('2'); await p.wait_for_timeout(900)
                r['markOpen'] = await p.locator('.mk-layer').count() > 0
                if r['markOpen']:
                    L = await p.evaluate(LAYER); cx, cy = L['x'] + L['w'] * 0.4, L['y'] + min(L['h'] * 0.3, 250)
                    await p.locator('button[aria-label="Rectangle"]').first.click(); await p.wait_for_timeout(250)
                    await p.mouse.move(cx, cy); await p.mouse.down(); await p.mouse.move(cx + 100, cy + 80, steps=5); await p.mouse.up(); await p.wait_for_timeout(500)
                    await p.keyboard.press('Escape'); await p.wait_for_timeout(250)
                    r['drawn'] = await p.evaluate(SHAPES) == 1
                    await p.locator('.mk-shape').first.click(position={'x': 2, 'y': 2}); await p.wait_for_timeout(300)
                    r['selected'] = await p.evaluate(SEL)
                    await p.keyboard.press('Delete'); await p.wait_for_timeout(400)
                    r['deleteRemoves'] = await p.evaluate(SHAPES) == 0
                    await p.keyboard.press('Control+z'); await p.wait_for_timeout(400)
                    r['undoBack'] = await p.evaluate(SHAPES) == 1
                    await p.locator('.mk-shape').first.click(position={'x': 2, 'y': 2}); await p.wait_for_timeout(300)
                    await p.keyboard.press('Backspace'); await p.wait_for_timeout(600)
                    r['backspaceRemoves'] = await p.evaluate(SHAPES) == 0
                    r['pageStays'] = p.url == url0
                    await p.keyboard.press('Control+z'); await p.wait_for_timeout(400)
                    # a text box being typed in: Backspace and Delete edit its words; the box stays
                    await p.keyboard.press('t'); await p.wait_for_timeout(300)
                    await p.mouse.click(L['x'] + L['w'] * 0.3, cy + 160); await p.wait_for_timeout(700)
                    await p.keyboard.type('Hello'); await p.wait_for_timeout(300)
                    await p.keyboard.press('Backspace'); await p.keyboard.press('Delete'); await p.wait_for_timeout(400)
                    val = await p.evaluate("() => document.querySelector('.mk-ta')?.value")
                    r['textBoxEdits'] = await p.evaluate(BOXES) == 1 and val == 'Hell' and await p.evaluate(SHAPES) == 1
                    await p.keyboard.press('Escape'); await p.wait_for_timeout(400)
                    await p.keyboard.press('Delete'); await p.wait_for_timeout(400)
                    r['letGoDeleteRemovesBox'] = await p.evaluate(BOXES) == 0
                    await p.keyboard.press('Control+z'); await p.wait_for_timeout(400)
                    r['undoBoxBack'] = await p.evaluate(BOXES) == 1 and await p.evaluate("() => document.querySelector('.mk-ta')?.value") == 'Hell'
                ok = all(r.values()) and not errs; bad += 0 if ok else 1
                print(tag, bn, prof, 'OK' if ok else 'FAIL', r, 'errors', errs); sys.stdout.flush()
                if not ok: await p.screenshot(path=f'/home/claude/wk/mkdel-{tag}-{bn}-{prof}.png')
                await ctx.close()
            await b.close()
    print(tag, 'problems:', bad)
asyncio.run(run(sys.argv[1] if len(sys.argv) > 1 else 'run'))
