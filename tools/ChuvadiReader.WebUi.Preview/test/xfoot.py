"""Web UI N-1: the Excel footer (sheet tabs, held-feature and pictures notes, Grid / As printed) stays on screen.
Opens every .xlsx fixture on four profiles in three browsers and reports anything in the footer that runs off
the right edge, and whether the Grid / As printed switch shows. Run the preview first (test/serve.sh).
Usage: python xfoot.py <tag> [fixture-dir] -> one line per browser/profile/file; 'OK' when nothing is cut off."""
import asyncio, glob, os, sys, urllib.parse
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
FIX = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, '../../../tests/ChuvadiReader.Tests/Fixtures/Office')
PROF = [('portal-desktop', 5101, dict(viewport={'width': 1280, 'height': 900})),
        ('portal-tablet', 5103, dict(viewport={'width': 1024, 'height': 768}, has_touch=True)),
        ('portal-phone', 5104, dict(viewport={'width': 390, 'height': 844}, has_touch=True)),
        ('windows', 5102, dict(viewport={'width': 1280, 'height': 900}))]
FOOT = """()=>{const t=document.querySelector('.xv-tabs'); if(!t) return null; const bar=t.parentElement;
 const out=[]; for(const el of bar.children){const r=el.getBoundingClientRect(); if(r.width===0) continue;
   if(r.right>innerWidth+0.5) out.push((el.className||el.tagName)+' right='+Math.round(r.right));}
 const m=document.querySelector('.xv-mode'); return {cutOff:out, modeShown: !!m && m.getBoundingClientRect().width>0,
   notes:[...bar.querySelectorAll('.xv-drawings')].map(e=>e.innerText.trim())}}"""
async def run(tag):
    files = sorted(glob.glob(os.path.join(os.path.abspath(FIX), '*.xlsx')))
    bad = 0
    async with async_playwright() as pw:
        for bn in ('chromium', 'firefox', 'webkit'):
            b = await getattr(pw, bn).launch()
            for prof, port, kw in PROF:
                for f in files:
                    p = await (await b.new_context(**kw)).new_page(); errs = []
                    p.on('pageerror', lambda e: errs.append(str(e)[:100]))
                    await p.goto(f'http://127.0.0.1:{port}/_preview/open?path=' + urllib.parse.quote(f))
                    try: await p.wait_for_selector('.xv-tabs', timeout=20000)
                    except Exception: print(tag, bn, prof, os.path.basename(f), 'NO SHEET', errs); bad += 1; await p.context.close(); continue
                    await p.wait_for_timeout(800)
                    r = await p.evaluate(FOOT); ok = not r['cutOff'] and not errs
                    bad += 0 if ok else 1
                    print(tag, bn, prof, os.path.basename(f), 'OK' if ok else 'CUT', r, 'errors', errs); sys.stdout.flush()
                    if prof == 'portal-phone' and not ok:
                        await p.screenshot(path=f'/home/claude/wk/xfoot-{tag}-{bn}-{os.path.basename(f)}.png')
                    await p.context.close()
            await b.close()
    print(tag, 'problems:', bad)
asyncio.run(run(sys.argv[1] if len(sys.argv) > 1 else 'run'))
