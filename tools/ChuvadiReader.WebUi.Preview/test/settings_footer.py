"""D-247 (W-10 (b)): the Settings footer says where settings are kept, on four profiles in three browsers.
Run the preview first (test/serve.sh). Usage: python settings_footer.py <tag> -> prints one line per browser/profile."""
import asyncio, sys
from playwright.async_api import async_playwright
PROF = [('portal-desktop', 5101, dict(viewport={'width': 1280, 'height': 900})),
        ('portal-tablet', 5103, dict(viewport={'width': 1024, 'height': 768}, has_touch=True)),
        ('portal-phone', 5104, dict(viewport={'width': 390, 'height': 844}, has_touch=True)),
        ('windows', 5102, dict(viewport={'width': 1280, 'height': 900}))]
FOOT = """()=>{const f=document.querySelector('.snav-foot'); if(!f) return null; const r=f.getBoundingClientRect();
 return {lines:f.innerText.split('\\n').map(s=>s.trim()).filter(Boolean), visible:r.height>0, inView:r.left>=0&&r.right<=innerWidth}}"""
async def run(tag):
    async with async_playwright() as pw:
        for bn in ('chromium', 'firefox', 'webkit'):
            b = await getattr(pw, bn).launch()
            for prof, port, kw in PROF:
                p = await (await b.new_context(**kw)).new_page(); errs = []; p.on('pageerror', lambda e: errs.append(str(e)[:100]))
                await p.goto(f'http://127.0.0.1:{port}/settings'); await p.wait_for_load_state('networkidle'); await p.wait_for_timeout(1500)
                print(tag, bn, prof, await p.evaluate(FOOT), 'errors', errs); sys.stdout.flush()
                await p.screenshot(path=f'/home/claude/wk/footer-{tag}-{bn}-{prof}.png'); await p.context.close()
            await b.close()
asyncio.run(run(sys.argv[1] if len(sys.argv) > 1 else 'run'))
