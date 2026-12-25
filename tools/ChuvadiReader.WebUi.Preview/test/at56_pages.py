"""AT-56 (D-262) on the portal (and the Windows profile): an empty file says "This file is empty" and a file that isn't a
PDF says "This isn't a PDF", each offering only "Close this tab" (no repair, no Upload/Fetch); a damaged PDF still gets
the damaged-file page with its repair offer. Close really closes the tab. Portal desktop, tablet, phone and Windows,
three browsers. Run the preview first (test/serve.sh). Usage: python at56_pages.py <tag>"""
import asyncio, os, sys, urllib.parse
from playwright.async_api import async_playwright
WORK = os.environ.get('WEBUI_TEST_DIR', '/tmp/chuvadi-webui-test')
os.makedirs(WORK, exist_ok=True)
EMPTY = os.path.join(WORK, 'at56-empty.pdf'); NOTPDF = os.path.join(WORK, 'at56-notes.pdf'); DAMAGED = os.path.join(WORK, 'at56-damaged.pdf')
open(EMPTY, 'wb').close()
open(NOTPDF, 'w').write('Discharge notes\nThis is a text file saved with a .pdf name.\n')
open(DAMAGED, 'wb').write(b'%PDF-1.7\n1 0 obj << /Type /Catalog /Pages 2 0 R >>\nendobj\n' + b'\x00garbage' * 40)
FILES = [('empty', EMPTY, "This file is empty", False), ('notpdf', NOTPDF, "This isn't a PDF", False),
         ('damaged', DAMAGED, "This PDF is damaged", True)]
PROF = [('portal-desktop', 5101, dict(viewport={'width': 1280, 'height': 900})),
        ('portal-tablet', 5103, dict(viewport={'width': 1024, 'height': 768}, has_touch=True)),
        ('portal-phone', 5104, dict(viewport={'width': 412, 'height': 915}, has_touch=True, is_mobile=True)),
        ('windows', 5102, dict(viewport={'width': 1280, 'height': 900}))]
STATE = """() => { const v = e => e && e.getBoundingClientRect().width > 0;
 const card = [...document.querySelectorAll('.rempty')].find(v); if (!card) return null;
 return {title: (card.querySelector('.rempty-t') || {}).textContent?.trim(),
         buttons: [...card.querySelectorAll('.rempty-acts button')].filter(v).map(b => b.textContent.trim())}; }"""

async def run(tag):
    bad = 0
    async with async_playwright() as pw:
        for bn in ('chromium', 'firefox', 'webkit'):
            b = await getattr(pw, bn).launch()
            for prof, port, kw in PROF:
                for kind, path, title, repair in FILES:
                    ctx = await b.new_context(**kw); p = await ctx.new_page(); errs = []; r = {}
                    p.on('pageerror', lambda e: errs.append(str(e)[:100]))
                    await p.goto(f'http://127.0.0.1:{port}/_preview/open?path=' + urllib.parse.quote(path)); await p.wait_for_timeout(4000)
                    s = await p.evaluate(STATE) or {}
                    btns = s.get('buttons', [])
                    r['title'] = s.get('title') == title
                    r['close'] = 'Close this tab' in btns
                    if repair:
                        r['repairOffered'] = any(x.startswith('Try to repair') for x in btns)
                    else:
                        r['onlyClose'] = btns == ['Close this tab']
                    if r['close']:
                        await p.locator('.rempty-acts button', has_text='Close this tab').first.click(); await p.wait_for_timeout(1500)
                        r['closes'] = await p.evaluate(STATE) is None or (await p.evaluate(STATE) or {}).get('title') != title
                    ok = all(r.values()) and not errs; bad += 0 if ok else 1
                    print(tag, bn, prof, kind, 'OK' if ok else 'FAIL', r, btns, 'errors', errs); sys.stdout.flush()
                    if not ok: await p.screenshot(path=f'/home/claude/wk/at56-{tag}-{bn}-{prof}-{kind}.png')
                    await ctx.close()
            await b.close()
    print(tag, 'problems:', bad)
asyncio.run(run(sys.argv[1] if len(sys.argv) > 1 else 'run'))
