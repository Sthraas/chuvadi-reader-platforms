"""AT-49 (patch 47 piece 5): the command bar's box takes a word as typed — no auto-capitals, no autocorrect, no spell
check — and still works: typing "settings" and pressing Enter opens Settings. Portal desktop, tablet, phone (where the
top bar shows the command button) and Windows, three browsers.
Run the preview first (test/serve.sh). Usage: python cmdbar.py <tag>"""
import asyncio, sys
from playwright.async_api import async_playwright
PROF = [('portal-desktop', 5101, dict(viewport={'width': 1280, 'height': 900}), False),
        ('portal-tablet', 5103, dict(viewport={'width': 1024, 'height': 768}, has_touch=True), True),
        ('portal-phone', 5104, dict(viewport={'width': 390, 'height': 844}, has_touch=True), True),
        ('windows', 5102, dict(viewport={'width': 1280, 'height': 900}), False)]
ATTRS = """() => { const i = document.querySelector('.cmd input'); if (!i) return null;
 return {autocapitalize: i.getAttribute('autocapitalize'), autocorrect: i.getAttribute('autocorrect'),
         spellcheck: i.getAttribute('spellcheck'), focused: document.activeElement === i}; }"""
async def run(tag):
    bad = 0
    async with async_playwright() as pw:
        for bn in ('chromium', 'firefox', 'webkit'):
            b = await getattr(pw, bn).launch()
            for prof, port, kw, touch in PROF:
                ctx = await b.new_context(**kw); p = await ctx.new_page(); errs = []
                p.on('pageerror', lambda e: errs.append(str(e)[:100]))
                await p.goto(f'http://127.0.0.1:{port}/'); await p.wait_for_timeout(2000)
                btn = p.locator('.tb-cmd')
                if await btn.count() == 0 or not await btn.first.is_visible():
                    print(tag, bn, prof, 'no command button on this screen (skipped)', 'errors', errs); await ctx.close(); continue
                if touch: await btn.first.tap()
                else: await btn.first.click()
                await p.wait_for_timeout(600)
                a = await p.evaluate(ATTRS) or {}
                await p.keyboard.type('settings'); await p.wait_for_timeout(500); await p.keyboard.press('Enter'); await p.wait_for_timeout(1500)
                r = {'asTyped': a.get('autocapitalize') == 'off' and a.get('autocorrect') == 'off' and a.get('spellcheck') == 'false',
                     'focused': bool(a.get('focused')), 'opensSettings': '/settings' in p.url}
                ok = all(r.values()) and not errs; bad += 0 if ok else 1
                print(tag, bn, prof, 'OK' if ok else 'FAIL', r, a, p.url.split(':', 2)[-1], 'errors', errs); sys.stdout.flush()
                await ctx.close()
            await b.close()
    print(tag, 'problems:', bad)
asyncio.run(run(sys.argv[1] if len(sys.argv) > 1 else 'run'))
