"""The portal screen sweep: 7 screens x 3 profiles (portal desktop, tablet, phone) x 3 browsers = 63 screens.
Clock times and Home's time-of-day greeting are masked so sweeps from different hours compare.
Screens: sign-in, gate, Home, a PDF in the Reader, an Excel file, Settings > Appearance, Settings > Account.
  python sweep.py take <tag>        -> screenshots and visible text into $WEBUI_TEST_DIR/sweep/<tag>/ (preview running)
  python sweep.py compare <a> <b>   -> per screen: text the same or not (clock times masked), and how many pixels
                                       differ with the box they sit in. Ends with a count of screens that changed.
Run the preview first (test/serve.sh). Fixtures come from the repo, so two builds see the same files."""
import asyncio, os, re, sys, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '../../..'))
OUT = os.path.join(os.environ.get('WEBUI_TEST_DIR', '/tmp/chuvadi-webui-test'), 'sweep')
PDF = os.path.join(ROOT, 'tests/ChuvadiReader.Tests/Fixtures/Pdf/inherited-cropbox.pdf')
XLSX = os.path.join(ROOT, 'tests/ChuvadiReader.Tests/Fixtures/Office/realistic.xlsx')
PROF = [('desktop', 5101, dict(viewport={'width': 1280, 'height': 900})),
        ('tablet', 5103, dict(viewport={'width': 1024, 'height': 768}, has_touch=True)),
        ('phone', 5104, dict(viewport={'width': 390, 'height': 844}, has_touch=True))]
SCREENS = [('signin', '/_preview/sign-in', '.app, body', 1200), ('gate', '/_preview/gate', 'body', 1200),
           ('home', '/', 'body', 1500),
           ('pdf', '/_preview/open?path=' + urllib.parse.quote(PDF), '.srail, .pg, canvas, img', 4000),
           ('xlsx', '/_preview/open?path=' + urllib.parse.quote(XLSX), '.xv-tabs', 3000),
           ('set-appearance', '/settings?section=appearance', '.snav, .scard, body', 1500),
           ('set-account', '/settings?section=account', '.snav, .scard, body', 1500)]
STILL = r"""() => { const re = /\b\d{1,2}:\d{2}(:\d{2})?\b/g;
 const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n;
 while ((n = w.nextNode())) if (re.test(n.nodeValue)) { re.lastIndex = 0; n.nodeValue = n.nodeValue.replace(re, m => m.replace(/\d/g, '0')); }
 const g = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);   // Home greets by time of day
 while ((n = g.nextNode())) if (/Good (morning|afternoon|evening)/.test(n.nodeValue)) n.nodeValue = n.nodeValue.replace(/Good (morning|afternoon|evening)/, 'Good day');
 document.documentElement.style.caretColor = 'transparent'; }"""
NOISE = 16   # a same-build sweep shows up to ~10 stray pixels at the account chip in Chromium
GREET = re.compile(r'Good (morning|afternoon|evening)')
CLOCK = re.compile(r'\b\d{1,2}:\d{2}(:\d{2})?\s*(AM|PM|am|pm)?\b')

async def take(tag):
    from playwright.async_api import async_playwright
    d = os.path.join(OUT, tag); os.makedirs(d, exist_ok=True); errs = []
    async with async_playwright() as pw:
        for bn in ('chromium', 'firefox', 'webkit'):
            b = await getattr(pw, bn).launch()
            for prof, port, kw in PROF:
                for name, path, wait, ms in SCREENS:
                    ctx = await b.new_context(**kw); p = await ctx.new_page()
                    p.on('pageerror', lambda e, k=f'{bn}/{prof}/{name}': errs.append(f'{k}: {str(e)[:100]}'))
                    await p.goto(f'http://127.0.0.1:{port}{path}')
                    try: await p.wait_for_selector(wait, timeout=20000, state='attached')
                    except Exception: errs.append(f'{bn}/{prof}/{name}: never showed {wait}')
                    await p.wait_for_timeout(ms)
                    base = os.path.join(d, f'{bn}-{prof}-{name}')
                    await p.evaluate(STILL)      # clock times read 00:00, caret hidden: only real changes show
                    shot, n = await p.screenshot(), 0
                    while n < 8:                 # settled when two shots half a second apart match
                        await p.wait_for_timeout(500); await p.evaluate(STILL); nxt = await p.screenshot(); n += 1
                        if nxt == shot: break
                        shot = nxt
                    if n == 8: errs.append(f'{bn}/{prof}/{name}: still moving after 4 s')
                    open(base + '.png', 'wb').write(shot)
                    open(base + '.txt', 'w').write(await p.evaluate('() => document.body.innerText'))
                    await ctx.close()
            await b.close()
    n = len([f for f in os.listdir(d) if f.endswith('.png')])
    print(tag, 'screens:', n, '\n'.join(errs) or 'no page errors')

def compare(a, b):
    from PIL import Image, ImageChops
    da, db = os.path.join(OUT, a), os.path.join(OUT, b); changed = noise = 0
    for f in sorted(x for x in os.listdir(da) if x.endswith('.png')):
        k = f[:-4]
        if not os.path.exists(os.path.join(db, f)): print(k, 'missing in', b); changed += 1; continue
        ta = GREET.sub('Good day', CLOCK.sub('hh:mm', open(os.path.join(da, k + '.txt')).read()))
        tb = GREET.sub('Good day', CLOCK.sub('hh:mm', open(os.path.join(db, k + '.txt')).read()))
        ia, ib = Image.open(os.path.join(da, f)).convert('RGB'), Image.open(os.path.join(db, f)).convert('RGB')
        if ia.size != ib.size: px, box = -1, f'size {ia.size} vs {ib.size}'
        else:
            diff = ImageChops.difference(ia, ib).convert('L').point(lambda v: 255 if v > 8 else 0)
            box = diff.getbbox(); px = diff.histogram()[255] if box else 0
        same = ta == tb and px == 0
        if ta == tb and 0 < px <= NOISE: print(k, f'noise ({px} px, box {box})'); noise += 1; continue
        changed += 0 if same else 1
        if not same:
            note = 'text same' if ta == tb else 'TEXT DIFFERS'
            print(k, note, f'pixels {px}', f'box {box}')
            if ta != tb:
                la, lb = set(ta.splitlines()), set(tb.splitlines())
                for l in sorted(la - lb)[:4]: print('   -', l[:110])
                for l in sorted(lb - la)[:4]: print('   +', l[:110])
    print(f'{a} vs {b}: {changed} of {len([x for x in os.listdir(da) if x.endswith(".png")])} screens differ; {noise} only by noise (text same, at most {NOISE} pixels — e.g. the Chromium account-chip sliver)')

if __name__ == '__main__':
    if sys.argv[1] == 'take': asyncio.run(take(sys.argv[2]))
    else: compare(sys.argv[2], sys.argv[3])
