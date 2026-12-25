"""D-264 (3), D-265 (W-A, X-A) on the portal (and the Windows profile): Reading width in the Word and Excel viewers.
Word: Normal = the file's page width (794 px), Narrow = a 600 px column, Wide = the window less its margins; on a
narrow window everything stays within the window and Narrow <= Normal <= Wide. Excel: Narrow never widens a column
or goes under 40 px and fits the room where it can; Wide never narrows a column; "File's own sizes" puts Normal back.
A port of the Foundation's reading-width-office.js to three browsers and the portal's desktop, tablet and phone.
Run the preview first (test/serve.sh). Usage: python width_office.py <tag>"""
import asyncio, os, re, sys, urllib.parse, json
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
FIX = os.path.abspath(os.path.join(HERE, '../../../tests/ChuvadiReader.Tests/Fixtures/Office'))
DOCX = os.path.join(FIX, 'discharge.docx'); XLSX = os.path.join(FIX, 'realistic.xlsx')
PROF = [('portal-desktop', 5101, 'desktop', dict(viewport={'width': 1280, 'height': 800})),
        ('portal-tablet', 5103, 'tablet', dict(viewport={'width': 1024, 'height': 768}, has_touch=True)),
        ('portal-phone', 5104, 'phone', dict(viewport={'width': 412, 'height': 915}, has_touch=True, is_mobile=True)),
        ('windows', 5102, 'desktop', dict(viewport={'width': 1280, 'height': 800}))]
LABEL = {'narrow': 'Narrow column', 'normal': 'Normal width', 'wide': 'Wide'}
SHEET = """() => { const e = document.querySelector('.dv-sheet'), s = document.querySelector('.dv-stage');
 return e ? {w: Math.round(e.getBoundingClientRect().width), stage: Math.round(s.getBoundingClientRect().width)} : null; }"""
GRID = """() => { const c = document.querySelector('.xv-canvas'); if (!c) return null;
 return {canvasW: Math.round(c.getBoundingClientRect().width), used: +c.dataset.usedW, room: +c.dataset.room,
   cols: [...document.querySelectorAll('.xv-top .xv-colhdr')].map(h => Math.round(h.getBoundingClientRect().width)),
   reset: !!document.querySelector('.xv-resetsizes')}; }"""

async def set_width(p, ff, w):
    rail = p.locator(f'button.rb[aria-label="{LABEL[w]}"]')
    if await rail.count() and await rail.first.is_visible():
        await rail.first.click(); await p.wait_for_timeout(1200); return True
    seg = lambda: p.locator('.fc-seg button:visible').filter(has_text=re.compile('^' + w + '$', re.I)).first
    if not await seg().count():
        if ff == 'phone':
            await p.locator('button[aria-label=More]').click(); await p.wait_for_timeout(600)
            await p.locator('.ph-row', has_text=re.compile('^View')).first.click(); await p.wait_for_timeout(1000)
            await p.locator('.ph-row', has_text='View options').first.click(force=True); await p.wait_for_timeout(900)
        else:
            await p.locator('button.rb[aria-label="View"]:visible').first.click(); await p.wait_for_timeout(800)
    if not await seg().count(): return False
    await seg().click(); await p.wait_for_timeout(1200); return True

async def close_card(p):
    if await p.locator('.fcard-x:visible').count():
        await p.locator('.fcard-x:visible').first.click(); await p.wait_for_timeout(500)

async def run(tag):
    bad = 0
    async with async_playwright() as pw:
        for bn in ('chromium', 'firefox', 'webkit'):
            b = await getattr(pw, bn).launch()
            for prof, port, ff, kw in PROF:
                for kind, path in (('word', DOCX), ('excel', XLSX)):
                    ctx = await b.new_context(**kw); p = await ctx.new_page(); errs = []; r = {}; info = {}
                    p.on('pageerror', lambda e: errs.append(str(e)[:100]))
                    await p.goto(f'http://127.0.0.1:{port}/_preview/open?path=' + urllib.parse.quote(path)); await p.wait_for_timeout(4500)
                    m = {}
                    for w in ('normal', 'narrow', 'wide'):
                        r['set-' + w] = await set_width(p, ff, w)
                        m[w] = await p.evaluate(SHEET if kind == 'word' else GRID)
                    info = {k: (v if kind == 'word' else {'canvasW': v and v['canvasW'], 'used': v and v['used'], 'room': v and v['room']}) for k, v in m.items()}
                    n, nw, wd = m['normal'], m['narrow'], m['wide']
                    if not (n and nw and wd): r['measured'] = False
                    elif kind == 'word':
                        if prof in ('portal-desktop', 'windows'):
                            r['normal794'] = n['w'] == 794; r['narrow600'] = nw['w'] == 600; r['wideWindow'] = wd['w'] >= wd['stage'] - 60 and wd['w'] > 794
                        else:
                            r['orderAndFit'] = wd['w'] <= wd['stage'] and nw['w'] <= n['w'] <= wd['w'] and n['w'] <= n['stage']
                    else:
                        r['narrowNoWider'] = all(a <= c + 1 for a, c in zip(nw['cols'], n['cols'])) and all(a >= 39 or a == 0 for a in nw['cols'])
                        r['narrowFits'] = nw['used'] <= nw['room'] + 1 or all(a <= 41 for a in nw['cols'])
                        r['narrowOffersReset'] = nw['reset']; r['normalNoReset'] = not n['reset']
                        r['wideNoNarrower'] = all(a >= c - 1 for a, c in zip(wd['cols'], n['cols'])) and wd['canvasW'] >= n['canvasW']
                        await close_card(p)
                        if await p.locator('.xv-resetsizes').count():
                            await p.locator('.xv-resetsizes').first.click(); await p.wait_for_timeout(1200)
                        back = await p.evaluate(GRID)
                        r['resetBack'] = bool(back) and back['cols'][:8] == n['cols'][:8] and not back['reset']
                    ok = all(r.values()) and not errs; bad += 0 if ok else 1
                    print(tag, bn, prof, kind, 'OK' if ok else 'FAIL', {k: v for k, v in r.items() if not v} or 'all', json.dumps(info), 'errors', errs); sys.stdout.flush()
                    if not ok: await p.screenshot(path=f'/home/claude/wk/width-{tag}-{bn}-{prof}-{kind}.png')
                    await ctx.close()
            await b.close()
    print(tag, 'problems:', bad)
asyncio.run(run(sys.argv[1] if len(sys.argv) > 1 else 'run'))
