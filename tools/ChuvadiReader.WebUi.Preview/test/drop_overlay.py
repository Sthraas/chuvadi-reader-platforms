"""D-104 (b) / D-109 (U-17 b): the portal's "Drop to open" panel, checked with synthetic drag events.
Six checks per portal profile: (1) dragging a PDF over Home shows the panel and marks <html>; (2) Home's own drop
zone steps aside (contents hidden, frame kept); (3) leaving the window takes it away; (4) an image-only drag leaves
it alone (the Reader places images); (5) a drop outside the catcher is stopped, so the browser never opens the
file; (6) it is gone after the drop. On the Windows profile: no catcher at all.
Run the preview first (test/serve.sh). Usage: python drop_overlay.py <tag> -> one line per browser/profile."""
import asyncio, sys
from playwright.async_api import async_playwright
PROF = [('portal-desktop', 5101, dict(viewport={'width': 1280, 'height': 900})),
        ('portal-tablet', 5103, dict(viewport={'width': 1024, 'height': 768}, has_touch=True)),
        ('portal-phone', 5104, dict(viewport={'width': 390, 'height': 844}, has_touch=True)),
        ('windows', 5102, dict(viewport={'width': 1280, 'height': 900}))]
JS = """async () => {
 const mk = (name, type) => { const dt = new DataTransfer(); dt.items.add(new File(['%PDF-1.4'], name, {type})); return dt; };
 const fire = (el, kind, dt) => { const e = new DragEvent(kind, {bubbles:true, cancelable:true, dataTransfer:dt}); el.dispatchEvent(e); return e; };
 const tick = () => new Promise(r => setTimeout(r, 120));
 const root = document.querySelector('.pdrop'); const html = document.documentElement;
 if (!root) return {catcher:false};
 const shown = () => { const s = root.querySelector('.pdrop-show'); const r = s && s.getBoundingClientRect();
   return root.classList.contains('on') && !!r && r.width > 0 && getComputedStyle(s).visibility !== 'hidden'
     && getComputedStyle(s).display !== 'none' && (s.innerText || '').includes('Drop to open'); };
 const zone = document.querySelector('.drop'); const zoneKid = zone && zone.firstElementChild;
 const res = {catcher:true};
 const pdf = mk('a.pdf', 'application/pdf');
 fire(document.body, 'dragenter', pdf); await tick();
 res.c1_panel = shown() && html.classList.contains('chvd-dragging');
 res.c2_zoneAside = !zoneKid ? 'no zone' : (getComputedStyle(zoneKid).visibility === 'hidden' && zone.getBoundingClientRect().height > 0);
 fire(document.body, 'dragleave', pdf); await tick();
 res.c3_leaveOff = !root.classList.contains('on') && !html.classList.contains('chvd-dragging');
 const img = mk('p.png', 'image/png');
 fire(document.body, 'dragenter', img); await tick();
 res.c4_imageIgnored = !root.classList.contains('on'); fire(document.body, 'dragleave', img); await tick();
 fire(document.body, 'dragenter', pdf); await tick();
 const d = fire(document.body, 'drop', pdf); await tick(); await tick();
 res.c5_dropStopped = d.defaultPrevented;
 res.c6_offAfterDrop = !root.classList.contains('on') && !html.classList.contains('chvd-dragging');
 return res; }"""
async def run(tag):
    bad = 0
    async with async_playwright() as pw:
        for bn in ('chromium', 'firefox', 'webkit'):
            b = await getattr(pw, bn).launch()
            for prof, port, kw in PROF:
                p = await (await b.new_context(**kw)).new_page(); errs = []
                p.on('pageerror', lambda e: errs.append(str(e)[:100]))
                await p.goto(f'http://127.0.0.1:{port}/'); await p.wait_for_load_state('networkidle'); await p.wait_for_timeout(1500)
                r = await p.evaluate(JS)
                if prof == 'windows': ok = r == {'catcher': False}
                else: ok = r.get('catcher') and all(v is True for k, v in r.items() if k[1:2].isdigit())
                n = sum(1 for k, v in r.items() if k[1:2].isdigit() and v is True)
                bad += 0 if ok and not errs else 1
                print(tag, bn, prof, 'OK' if ok and not errs else 'FAIL', f'{n}/6' if prof != 'windows' else 'no catcher' if ok else '', r, 'errors', errs); sys.stdout.flush()
                await p.context.close()
            await b.close()
    print(tag, 'problems:', bad)
asyncio.run(run(sys.argv[1] if len(sys.argv) > 1 else 'run'))
