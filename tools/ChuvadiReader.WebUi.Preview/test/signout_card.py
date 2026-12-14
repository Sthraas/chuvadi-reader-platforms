"""D-206 / D-194: signing out of the portal with a changed desk in Arrange.
Per portal profile (desktop, tablet, phone) in three browsers:
 (1) Sign out asks "Keep what you arranged?" with the portal's words, buttons Save session… / Discard / Cancel,
     the first one focused, and the card wholly on screen;
 (2) Cancel keeps the person signed in and the desk in place;
 (3) Save session… downloads the desks as a .chuvadi-session (into PREVIEW_SAVE_DIR) and then signs out.
Windows profile (no Sangam sign-out): closing the app asks the same question with the desktop's words and "Save".
Run the preview first (test/serve.sh, with PREVIEW_SAVE_DIR set). Usage: python signout_card.py <tag>"""
import asyncio, glob, os, sys, urllib.parse
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
PDF = os.path.abspath(os.path.join(HERE, '../../../tests/ChuvadiReader.Tests/Fixtures/Pdf/inherited-cropbox.pdf'))
SAVED = os.environ.get('PREVIEW_SAVE_DIR', '/home/claude/wk/saved')
PORTAL_TEXT = 'Your desks go when you sign out. Save session… downloads them as a file you can open in Arrange again. Discard clears them.'
DESK_TEXT = 'Save keeps your desks for the next time the app starts. Discard clears them.'
PROF = [('portal-desktop', 5101, dict(viewport={'width': 1280, 'height': 900})),
        ('portal-tablet', 5103, dict(viewport={'width': 1024, 'height': 768}, has_touch=True)),
        ('portal-phone', 5104, dict(viewport={'width': 390, 'height': 844}, has_touch=True)),
        ('windows', 5102, dict(viewport={'width': 1280, 'height': 900}))]
CARD = """() => { const c = document.querySelector('.closeq'); if (!c) return null; const r = c.getBoundingClientRect();
 return {text: c.innerText, buttons: [...c.querySelectorAll('.closeq-btns button')].map(b => b.innerText.trim()),
   focused: document.activeElement && document.activeElement.closest('.closeq-btns') ? document.activeElement.innerText.trim() : null,
   onScreen: r.left >= 0 && r.top >= 0 && r.right <= innerWidth + 0.5 && r.bottom <= innerHeight + 0.5}; }"""
# The preview's account is per tab and stays on the page after signing out (the real host goes to its sign-in page);
# signed in shows the person's name: on the account chip, or on the phone in the More sheet.
async def signed_in(p, phone):
    if not phone:
        return await p.evaluate("() => /Arun/.test(document.querySelector('.acct-chip')?.getAttribute('aria-label') || '')")
    await p.locator('.ph-ib[aria-label="More"]').first.tap(); await p.wait_for_timeout(600)
    named = 'Arun' in await p.evaluate("() => document.body.innerText")
    await p.locator('.ph-handle[aria-label="Close"]').first.tap(); await p.wait_for_timeout(500)
    return named

async def fresh(b, port, kw):
    ctx = await b.new_context(**kw); p = await ctx.new_page(); errs = []
    p.on('pageerror', lambda e: errs.append(str(e)[:100]))
    await p.goto(f'http://127.0.0.1:{port}/_preview/arrange?path=' + urllib.parse.quote(PDF))
    await p.wait_for_timeout(3500)
    return ctx, p, errs

async def sign_out(p, phone):
    if phone:   # the phone keeps Sign out in the More sheet (PortalPhoneAccount)
        await p.locator('.ph-ib[aria-label="More"]').first.tap(); await p.wait_for_timeout(600)
        await p.locator('.ppa-out').tap()
    else:
        await p.click('.acct-chip'); await p.wait_for_timeout(500)
        await p.click('.acct-out')
    await p.wait_for_timeout(1200)
    return await p.evaluate(CARD)

async def run(tag):
    bad = 0
    async with async_playwright() as pw:
        for bn in ('chromium', 'firefox', 'webkit'):
            b = await getattr(pw, bn).launch()
            for prof, port, kw in PROF:
                r = {}
                ctx, p, errs = await fresh(b, port, kw)
                if prof == 'windows':
                    await p.evaluate("() => Blazor.navigateTo('/_preview/close-app')"); await p.wait_for_timeout(1500)
                    c = await p.evaluate(CARD) or {}
                    r['desktopWords'] = DESK_TEXT in c.get('text', '') and 'Keep what you arranged?' in c.get('text', '')
                    r['buttons'] = c.get('buttons') == ['Save', 'Discard', 'Cancel']
                    r['onScreen'] = bool(c.get('onScreen'))
                    if c: await p.click('.closeq-btns button:has-text("Cancel")')
                else:
                    phone = prof == 'portal-phone'
                    r['startsIn'] = await signed_in(p, phone)
                    c = await sign_out(p, phone) or {}
                    r['portalWords'] = PORTAL_TEXT in c.get('text', '') and 'Keep what you arranged?' in c.get('text', '')
                    r['buttons'] = c.get('buttons') == ['Save session…', 'Discard', 'Cancel']
                    r['firstFocused'] = c.get('focused') == 'Save session…'
                    r['onScreen'] = bool(c.get('onScreen'))
                    if c:
                        await p.locator('.closeq-btns button:has-text("Cancel")').click(); await p.wait_for_timeout(800)
                        r['cancelStaysIn'] = not await p.evaluate(CARD) and await signed_in(p, phone)
                        before = set(glob.glob(os.path.join(SAVED, '*.chuvadi-session')))
                        await sign_out(p, phone)
                        await p.click('.closeq-btns button:has-text("Save session")'); await p.wait_for_timeout(2500)
                        new = set(glob.glob(os.path.join(SAVED, '*.chuvadi-session'))) - before
                        r['savedFile'] = len(new) == 1 and os.path.getsize(next(iter(new))) > 0
                        r['signedOut'] = not await p.evaluate(CARD) and not await signed_in(p, phone)
                        await p.screenshot(path=f'/home/claude/wk/signout-{tag}-{bn}-{prof}.png')
                ok = all(r.values()) and not errs; bad += 0 if ok else 1
                print(tag, bn, prof, 'OK' if ok else 'FAIL', r, 'errors', errs); sys.stdout.flush()
                await ctx.close()
            await b.close()
    print(tag, 'problems:', bad)
asyncio.run(run(sys.argv[1] if len(sys.argv) > 1 else 'run'))
