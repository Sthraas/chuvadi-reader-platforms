"""WT-35 / D-239 (a): the portal leaves out the desktop app's settings; Windows keeps them.
Per profile, in three browsers, reads the visible text of Settings and four sections:
 - the section list: no "Kiosk" and "Account" not "Account & roles" on the portal (both on Windows); on the phone, whose
   list shows summaries, the Account summary is "Sangam account · sign out";
 - Saving: no "Autosave drafts" on the portal (present on Windows);
 - About: no "Send diagnostics file" on the portal (present on Windows);
 - Account: the portal shows only the Sangam account ("You are signed in with Sangam."), no local sign-in method
   ("Hospital ID") or audit trail; Windows shows its local sign-in.
Run the preview first (test/serve.sh). Usage: python wt35_settings.py <tag>"""
import asyncio, sys
from playwright.async_api import async_playwright
PROF = [('portal-desktop', 5101, dict(viewport={'width': 1280, 'height': 900}), True),
        ('portal-tablet', 5103, dict(viewport={'width': 1024, 'height': 768}, has_touch=True), True),
        ('portal-phone', 5104, dict(viewport={'width': 390, 'height': 844}, has_touch=True), True),
        ('windows', 5102, dict(viewport={'width': 1280, 'height': 900}), False)]
# (section, text, shown on the portal?, shown on Windows?)
WANT = [('', 'Kiosk', False, True), ('', 'Account & roles', False, True),
        ('saving', 'Autosave drafts', False, True), ('about', 'Send diagnostics file', False, True),
        ('account', 'You are signed in with Sangam.', True, False), ('account', 'Hospital ID', False, True)]
async def run(tag):
    bad = 0
    async with async_playwright() as pw:
        for bn in ('chromium', 'firefox', 'webkit'):
            b = await getattr(pw, bn).launch()
            for prof, port, kw, portal in PROF:
                ctx = await b.new_context(**kw); p = await ctx.new_page(); errs = []; texts = {}
                p.on('pageerror', lambda e: errs.append(str(e)[:100]))
                for sec in sorted({w[0] for w in WANT}):
                    await p.goto(f'http://127.0.0.1:{port}/settings' + (f'?section={sec}' if sec else ''))
                    await p.wait_for_timeout(1500); texts[sec] = await p.evaluate('() => document.body.innerText')
                want = WANT + ([('', 'Sangam account · sign out', True, False)] if prof == 'portal-phone' else [])
                wrong = [f"{sec or 'list'}: '{t}' {'missing' if (pw_ if portal else win) else 'shown'}"
                         for sec, t, pw_, win in want if (t in texts[sec]) != (pw_ if portal else win)]
                ok = not wrong and not errs; bad += 0 if ok else 1
                print(tag, bn, prof, 'OK' if ok else 'FAIL', wrong, 'errors', errs); sys.stdout.flush()
                await ctx.close()
            await b.close()
    print(tag, 'problems:', bad)
asyncio.run(run(sys.argv[1] if len(sys.argv) > 1 else 'run'))
