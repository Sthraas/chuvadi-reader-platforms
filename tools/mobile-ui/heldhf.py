#!/usr/bin/env python3
# TESTING ONLY. D-225 (1) on touch sizes: headers and footers are held until the library fix (as D-198 holds
# redaction), in Protect's stamp and on Arrange's desks.
#   * Protect › Stamp: the card's "Header / footer" part says "Headers and footers come back with the next update."
#     and has no Header / Footer switches
#   * Arrange › a desk's ··· › Header / footer (and the desk's own Header / footer button where it shows): greyed,
#     a 44 px box, on top; a finger's tap says why and opens nothing
#   heldhf.py <url> <width> <height> <some.pdf>   → PASS/FAIL per check, exit 1 on any FAIL
import asyncio, os, shutil, sys, tempfile, urllib.parse, urllib.request
from playwright.async_api import async_playwright
url, W, H, SRC = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), os.path.abspath(sys.argv[4])
BACK = "Headers and footers come back with the next update."

HELD = """(e) => { const r = e.getBoundingClientRect(); const t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
    return { w: Math.round(r.width), h: Math.round(r.height), top: e === t || e.contains(t), greyed: e.getAttribute('aria-disabled') === 'true' && e.classList.contains('held'),
             x: r.left + r.width / 2, y: r.top + r.height / 2 }; }"""

async def main():
    fails = 0
    def report(name, ok, detail=""):
        nonlocal fails
        fails += 0 if ok else 1
        print(("PASS " if ok else "FAIL ") + name, detail)
    tmp = tempfile.mkdtemp(prefix="chvd-heldhf-"); f = os.path.join(tmp, "heldhf.pdf"); shutil.copyfile(SRC, f)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": W, "height": H}, has_touch=True, is_mobile=True)
        pg = await ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        await pg.goto(url + "/reader"); await pg.wait_for_timeout(3000)
        phone = await pg.evaluate("document.documentElement.dataset.shell") == "phone"
        async def mode(name):
            m = pg.locator(".ph-nav-b" if phone else ".lb-mode", has_text=name).first
            if not await m.evaluate("e => e.classList.contains('on')"):
                await m.tap(); await pg.wait_for_timeout(1500)
        async def says_why_and_nothing_opens(what, m):
            cards = await pg.locator(".fcard").count()
            await pg.touchscreen.tap(m["x"], m["y"]); await pg.wait_for_timeout(900)
            said = await pg.evaluate(f"[...document.querySelectorAll('.msg')].some(e => e.textContent.includes({BACK!r}) && e.getClientRects().length)")
            report(f"{what}: a finger's tap says why and opens nothing", said and await pg.locator(".fcard").count() <= cards)

        # ── Protect › Stamp ──
        await mode("Protect")
        await (pg.locator(".ph-strip button", has_text="Stamp") if phone else pg.locator('.srail .rb[aria-label="Stamp"]:visible')).first.tap()
        await pg.wait_for_timeout(1200)
        grp = pg.locator(".fcard .fc-grp", has_text="Header / footer").first
        if await grp.count():
            await grp.scroll_into_view_if_needed(); await pg.wait_for_timeout(300)
            note = await pg.evaluate(f"[...document.querySelectorAll('.fcard .fc-note')].some(e => e.textContent.includes({BACK!r}) && e.getClientRects().length)")
            switches = await pg.locator(".fcard label.fc-toggle", has_text="Header").count() + await pg.locator(".fcard label.fc-toggle", has_text="Footer").count()
            report("Protect › Stamp: the Header / footer part says it comes back with the next update, and has no switches", note and switches == 0, {"note": note, "switches": switches})
        else:
            report("Protect › Stamp: the card has its Header / footer part", False, "none")
        x = pg.locator(".fcard .fcard-x").first
        if await x.count(): await x.tap(); await pg.wait_for_timeout(500)

        # ── Arrange: a desk's ··· menu, and its own button ──
        urllib.request.urlopen(urllib.request.Request(url + "/__preview/arrange?path=" + urllib.parse.quote(f), method="POST"), timeout=120).read()
        await pg.goto(url + "/reader"); await pg.wait_for_timeout(2500); await mode("Arrange")
        await pg.locator('.desk:has([data-bench-id]) .desk-more').last.tap(); await pg.wait_for_timeout(600)
        item = pg.locator(".desk-menu button", has_text="Header / footer").first
        if await item.count():
            await item.scroll_into_view_if_needed(); await pg.wait_for_timeout(300)
            m = await item.evaluate(HELD)
            report("Arrange › desk ··· › Header / footer: greyed, a 44 px box, on top", m["greyed"] and m["w"] >= 44 and m["h"] >= 44 and m["top"], m)
            await says_why_and_nothing_opens("Arrange › desk ··· › Header / footer", m)
        else:
            report("Arrange › desk ··· has Header / footer (greyed)", False, "no item")
        if await pg.locator(".desk-menu").count():
            await pg.keyboard.press("Escape"); await pg.wait_for_timeout(400)
        own = pg.locator(".desk-foot-out .bt.held:visible").first
        if await own.count():
            m = await own.evaluate(HELD)
            report("the desk's own Header / footer button: greyed, a 44 px box, on top", m["greyed"] and m["w"] >= 44 and m["h"] >= 44 and m["top"], m)
            await says_why_and_nothing_opens("the desk's own Header / footer button", m)
        else:
            print("NOTE the desk's own Header / footer button does not show at this size (its ··· menu has it)")

        # empty the desks again
        for _ in range(6):
            if not await pg.evaluate("document.querySelectorAll('.desk [data-bench-id]').length"): break
            await pg.locator('.desk:has([data-bench-id]) .desk-more').last.tap(); await pg.wait_for_timeout(500)
            it = pg.locator(".desk-menu button", has_text="Delete all pages").first
            await it.scroll_into_view_if_needed(); await it.tap(); await pg.wait_for_timeout(1000)
        report("no script errors", not errors, errors[:2])
        await b.close()
    shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(1 if fails else 0)
asyncio.run(main())
