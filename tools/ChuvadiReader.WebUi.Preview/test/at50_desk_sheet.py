"""AT-50 / D-245: Arrange's desk menu (⋯ "More actions").
Phone (portrait and landscape) and tablet: a bottom sheet titled with the desk's name, rows at least 44 px tall, and
its last item can be scrolled into view. Portal desktop and Windows: the drop-down menu as before, no sheet.
Every profile: the desk's page thumbnail has drawn. Three browsers.
Run the preview first (test/serve.sh). Usage: python at50_desk_sheet.py <tag>"""
import asyncio, os, sys, urllib.parse
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
PDF = os.path.abspath(os.path.join(HERE, '../../../tests/ChuvadiReader.Tests/Fixtures/Pdf/inherited-cropbox.pdf'))
PROF = [('portal-desktop', 5101, dict(viewport={'width': 1280, 'height': 900}), False),
        ('portal-tablet', 5103, dict(viewport={'width': 1024, 'height': 768}, has_touch=True), True),
        ('portal-phone', 5104, dict(viewport={'width': 390, 'height': 844}, has_touch=True), True),
        ('portal-phone-landscape', 5104, dict(viewport={'width': 844, 'height': 390}, has_touch=True), True),
        ('windows', 5102, dict(viewport={'width': 1280, 'height': 900}), False)]
THUMB = """() => [...document.querySelectorAll('.bench-desks .desk .bthumb svg')].some(v => { const r = v.getBoundingClientRect(); return r.width > 0 && r.height > 0 && v.querySelector('*'); })"""   # thumbnails are inline SVG
SHEET = """async () => { const s = document.querySelector('.ph-sheet:has(.desk-menu-sheet)'); if (!s) return null;
 const rows = [...s.querySelectorAll('.desk-menu-sheet > button')].filter(b => b.getBoundingClientRect().height > 0);
 const last = rows[rows.length - 1]; last.scrollIntoView({block: 'nearest'}); await new Promise(r => setTimeout(r, 300));
 const lr = last.getBoundingClientRect();
 return {title: (s.querySelector('.ph-sheet-t')?.innerText || '').trim(), rows: rows.length,
   minRow: Math.round(Math.min(...rows.map(b => b.getBoundingClientRect().height))),
   lastInView: lr.top >= 0 && lr.bottom <= innerHeight + 0.5}; }"""
DROP = """() => { const m = document.querySelector('.desk-menu'); if (!m) return null; const r = m.getBoundingClientRect();
 return {inSheet: !!m.closest('.ph-sheet'), shown: r.width > 0 && r.height > 0}; }"""
async def run(tag):
    bad = 0
    async with async_playwright() as pw:
        for bn in ('chromium', 'firefox', 'webkit'):
            b = await getattr(pw, bn).launch()
            for prof, port, kw, sheet in PROF:
                ctx = await b.new_context(**kw); p = await ctx.new_page(); errs = []
                p.on('pageerror', lambda e: errs.append(str(e)[:100]))
                await p.goto(f'http://127.0.0.1:{port}/_preview/arrange?path=' + urllib.parse.quote(PDF)); await p.wait_for_timeout(3500)
                r = {'thumb': await p.evaluate(THUMB)}
                more = p.locator('.desk-more').first
                if sheet: await more.tap()
                else: await more.click()
                await p.wait_for_timeout(800)
                if sheet:
                    s = await p.evaluate(SHEET) or {}
                    r['sheet'] = bool(s); r['titled'] = s.get('title', '').startswith('inherited-cropbox')
                    r['rows44'] = s.get('minRow', 0) >= 44; r['lastReachable'] = bool(s.get('lastInView'))
                    info = s
                else:
                    d = await p.evaluate(DROP) or {}
                    r['dropDown'] = d.get('shown') is True and d.get('inSheet') is False
                    info = d
                ok = all(r.values()) and not errs; bad += 0 if ok else 1
                print(tag, bn, prof, 'OK' if ok else 'FAIL', r, info, 'errors', errs); sys.stdout.flush()
                if not ok: await p.screenshot(path=f'/home/claude/wk/at50-{tag}-{bn}-{prof}.png')
                await ctx.close()
            await b.close()
    print(tag, 'problems:', bad)
asyncio.run(run(sys.argv[1] if len(sys.argv) > 1 else 'run'))
