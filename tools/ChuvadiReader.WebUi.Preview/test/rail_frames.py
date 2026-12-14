"""M-34 on the portal: with the rails collapsed, every rail button's box (what accessibility reports) and its content
must sit inside its rail, and the point at the button's centre must be the button itself. Checked on portal desktop
and tablet (the phone has no side rails) and on Windows, in three browsers, with a PDF open.
Run the preview first (test/serve.sh). Usage: python rail_frames.py <tag> [pdf] -> one line per browser/profile."""
import asyncio, os, sys, urllib.parse
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
PDF = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, '../../../tests/ChuvadiReader.Tests/Fixtures/Pdf/inherited-cropbox.pdf'))
PROF = [('portal-desktop', 5101, dict(viewport={'width': 1280, 'height': 900})),
        ('portal-tablet', 5103, dict(viewport={'width': 1024, 'height': 768}, has_touch=True)),
        ('windows', 5102, dict(viewport={'width': 1280, 'height': 900}))]
JS = """() => { const out = {buttons: 0, outside: []};
 for (const rail of document.querySelectorAll('.srail')) {
   const rr = rail.getBoundingClientRect(); if (rr.width === 0) continue;
   for (const b of rail.querySelectorAll('.rb')) {
     const r = b.getBoundingClientRect(); if (r.width === 0 || r.height === 0) continue; out.buttons++;
     let right = r.right; for (const k of b.querySelectorAll('*')) { const kr = k.getBoundingClientRect(); if (kr.width) right = Math.max(right, kr.right); }
     const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
     const name = (b.getAttribute('aria-label') || b.title || '').slice(0, 18);
     if (r.right > rr.right + 0.5 || right > rr.right + 0.5 || !(hit && b.contains(hit)))
       out.outside.push(`${name}: box ${Math.round(r.right)} content ${Math.round(right)} rail ${Math.round(rr.right)} centre ${hit && b.contains(hit) ? 'self' : (hit ? hit.className : 'none')}`);
   } }
 return out; }"""
async def run(tag):
    bad = 0
    async with async_playwright() as pw:
        for bn in ('chromium', 'firefox', 'webkit'):
            b = await getattr(pw, bn).launch()
            for prof, port, kw in PROF:
                p = await (await b.new_context(**kw)).new_page(); errs = []
                p.on('pageerror', lambda e: errs.append(str(e)[:100]))
                await p.goto(f'http://127.0.0.1:{port}/_preview/open?path=' + urllib.parse.quote(PDF))
                await p.wait_for_timeout(4000); await p.mouse.move(640, 450)
                await p.wait_for_timeout(400)
                r = await p.evaluate(JS); ok = r['buttons'] > 0 and not r['outside'] and not errs; bad += 0 if ok else 1
                print(tag, bn, prof, 'OK' if ok else 'FAIL', f"{r['buttons']} buttons", f"{len(r['outside'])} outside", r['outside'][:3], 'errors', errs); sys.stdout.flush()
                await p.context.close()
            await b.close()
    print(tag, 'problems:', bad)
asyncio.run(run(sys.argv[1] if len(sys.argv) > 1 else 'run'))
