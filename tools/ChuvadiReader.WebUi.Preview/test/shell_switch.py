"""AT-55 (patch 49 piece 2) on the portal: when the browser window crosses the phone or tablet width, the real Web host
switches the shell in the same circuit (WebPlatform.Update -> FormFactorChanged). The reading place must stay where it
was, the new shell's desk must still follow scrolling, and its pages must draw. The preview stands in for the resize
with POST /_preview/form-factor. A 12-page PDF; portal tablet <-> phone and portal desktop <-> phone; three browsers;
ROUNDS switches each, scrolling to a new page in between.
Run the preview first (test/serve.sh). Usage: python shell_switch.py <tag> [rounds]"""
import asyncio, os, subprocess, sys, urllib.parse, urllib.request
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.environ.get('WEBUI_TEST_DIR', '/tmp/chuvadi-webui-test'); os.makedirs(WORK, exist_ok=True)
PDF = os.path.join(WORK, 'twelve-pages.pdf')
if not os.path.exists(PDF): subprocess.run([sys.executable, os.path.join(HERE, 'mkpdf.py'), PDF, '12'], check=True)
ROUNDS = int(sys.argv[2]) if len(sys.argv) > 2 else 6
# (name, port, first form factor, other form factor, viewport, touch)
PAIRS = [('tablet<->phone', 5103, 'tablet', 'phone', {'width': 1024, 'height': 768}, True),
         ('desktop<->phone', 5101, 'desktop', 'phone', {'width': 1280, 'height': 900}, False)]
PLACE = """() => { const d = document.querySelector('.rdesk'); if (!d) return {page: 0, pages: 0};
 const r = d.getBoundingClientRect(), mid = r.top + r.height / 2;
 const wraps = [...d.querySelectorAll('.rpage-wrap')];
 const i = wraps.findIndex(w => { const b = w.getBoundingClientRect(); return b.top <= mid && b.bottom >= mid; });
 const drawn = wraps.filter(w => { const b = w.getBoundingClientRect(); return b.bottom > r.top && b.top < r.bottom; })
                    .every(w => w.querySelector('svg, img, canvas'));
 return {page: i + 1, pages: wraps.length, shell: document.documentElement.getAttribute('data-shell'), drawn}; }"""
TO_PAGE = """n => { const d = document.querySelector('.rdesk'); d.dispatchEvent(new WheelEvent('wheel', {deltaY: 1}));
 const w = d.querySelectorAll('.rpage-wrap')[n - 1]; d.scrollTop = w.offsetTop - 20; }"""

def switch(port, ff):
    urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{port}/_preview/form-factor?ff={ff}', method='POST')).read()

async def run(tag):
    bad = 0
    async with async_playwright() as pw:
        for bn in ('chromium', 'firefox', 'webkit'):
            b = await getattr(pw, bn).launch()
            for name, port, ff1, ff2, vp, touch in PAIRS:
                switch(port, ff1)
                ctx = await b.new_context(viewport=vp, has_touch=touch); p = await ctx.new_page(); errs = []
                p.on('pageerror', lambda e: errs.append(str(e)[:100]))
                await p.goto(f'http://127.0.0.1:{port}/_preview/open?path=' + urllib.parse.quote(PDF)); await p.wait_for_timeout(4000)
                fails = []; ff = ff1; target = 5
                for rnd in range(ROUNDS):
                    for _ in range(5):   # after a fit the first jump can be pulled back; scroll until the middle is there
                        if (await p.evaluate(PLACE))['page'] == target: break
                        await p.evaluate(TO_PAGE, target); await p.wait_for_timeout(1200)
                    before = await p.evaluate(PLACE)
                    ff = ff2 if ff == ff1 else ff1; switch(port, ff); await p.wait_for_timeout(2500)
                    after = await p.evaluate(PLACE)
                    if after['page'] != before['page'] or not after['drawn'] or after['pages'] != 12:
                        fails.append(f"round {rnd + 1} -> {ff}: page {before['page']} -> {after['page']} shell {after['shell']} drawn {after['drawn']}")
                    target = 8 if target == 5 else (3 if target == 8 else 5)   # scroll somewhere new in the new shell
                ok = not fails and not errs; bad += 0 if ok else 1
                print(tag, bn, name, 'OK' if ok else 'FAIL', f'{ROUNDS} switches', fails[:3], 'errors', errs); sys.stdout.flush()
                await ctx.close(); switch(port, ff1)
            await b.close()
    print(tag, 'problems:', bad)
asyncio.run(run(sys.argv[1] if len(sys.argv) > 1 else 'run'))
