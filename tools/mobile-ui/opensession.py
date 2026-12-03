#!/usr/bin/env python3
# TESTING ONLY. D-227 on touch sizes: opening a saved Arrange session by finger.
#   * phone: Arrange's ⋮ sheet starts with its "Arrange" part (D-240): "Open session…" first, a 44 px row, on top;
#     a tap closes the sheet and, with nothing picked (the preview's file picker returns nothing, as Cancel),
#     leaves the desks as they were; the row is not there outside Arrange
#   * tablet: the Arrange rail's "Session…" is a 44 px box; its menu has "Open session…", each item 44 px, on top
#   opensession.py <url> <width> <height>   → PASS/FAIL per check, exit 1 on any FAIL
import asyncio, sys
from playwright.async_api import async_playwright
url, W, H = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])

BOX = """(e) => { const r = e.getBoundingClientRect(); const t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
    return { w: Math.round(r.width), h: Math.round(r.height), top: e === t || e.contains(t),
             inside: r.left >= 0 && r.right <= innerWidth + 0.5 && r.top >= 0 && r.bottom <= innerHeight + 0.5 }; }"""

async def main():
    fails = 0
    def report(name, ok, detail=""):
        nonlocal fails
        fails += 0 if ok else 1
        print(("PASS " if ok else "FAIL ") + name, detail)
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
        desks = lambda: pg.evaluate("[...document.querySelectorAll('.desk')].map(d => d.querySelectorAll('[data-bench-id]').length).join(',')")

        if phone:
            await mode("Read")
            await pg.locator('.ph-bar button[aria-label="More"]').tap(); await pg.wait_for_timeout(600)
            report("phone: outside Arrange the ⋮ sheet has no Open session…", await pg.locator(".ph-row", has_text="Open session").count() == 0)
            await pg.locator(".ph-scrim").first.tap(position={"x": 10, "y": 10}); await pg.wait_for_timeout(500)
            await mode("Arrange")
            before = await desks()
            await pg.locator('.ph-bar button[aria-label="More"]').tap(); await pg.wait_for_timeout(600)
            row = pg.locator(".ph-row", has_text="Open session").first
            head = await pg.evaluate("[...document.querySelectorAll('.ph-sheet-h')].map(e => e.textContent.trim())")
            if await row.count():
                # D-240 (M-1 B): on Arrange the sheet starts with its Arrange part, so the row shows without scrolling
                first = await pg.evaluate("(() => { const s = document.querySelector('.ph-sheet'); const h = s && s.querySelector('.ph-sheet-h'); const r = s && s.querySelector('.ph-row'); return [h && h.textContent.trim(), r && r.textContent.trim()]; })()")
                m0 = await row.evaluate(BOX)
                report("phone (D-240): Arrange's ⋮ sheet starts with the Arrange part — Open session… is its first row, on screen without scrolling",
                       first[0] == "Arrange" and "Open session" in (first[1] or "") and m0["top"] and m0["inside"], {"first": first, **m0})
                await row.scroll_into_view_if_needed(); await pg.wait_for_timeout(300)
                m = await row.evaluate(BOX)
                report("phone: Arrange's ⋮ sheet has an Arrange part with Open session…, a 44 px row, on top, inside the screen",
                       "Arrange" in head and m["w"] >= 44 and m["h"] >= 44 and m["top"] and m["inside"], {"parts": head, **m})
                await row.tap(); await pg.wait_for_timeout(1500)
                report("phone: a tap closes the sheet; with nothing picked the desks are as they were",
                       await pg.locator(".ph-row", has_text="Open session").count() == 0 and await desks() == before, [before, await desks()])
            else:
                report("phone: Arrange's ⋮ sheet has Open session…", False, {"parts": head})
        else:
            await mode("Arrange")
            s = pg.locator('.rb[aria-label="Session…"]:visible, .rb[title="Session…"]:visible').first
            if await s.count():
                m = await s.evaluate(BOX)
                report("tablet: the Arrange rail's Session… is a 44 px box, on top", m["w"] >= 44 and m["h"] >= 44 and m["top"], m)
                await s.tap(); await pg.wait_for_timeout(700)
                it = pg.locator(".pop-item", has_text="Open session").first
                if await it.count():
                    items = await pg.evaluate(f"[...document.querySelectorAll('.pop-item')].filter(e => e.getClientRects().length).map(e => ({BOX})(e))")
                    report("tablet: its menu has Open session…, every item a 44 px box, on top, inside the screen",
                           all(x["w"] >= 44 and x["h"] >= 44 and x["top"] and x["inside"] for x in items), items)
                else:
                    report("tablet: the Session… menu has Open session…", False, "no item")
                await pg.keyboard.press("Escape"); await pg.wait_for_timeout(400)
            else:
                report("tablet: the Arrange rail has Session…", False, "none")
        await mode("Read")
        report("no script errors", not errors, errors[:2])
        await b.close()
    sys.exit(1 if fails else 0)
asyncio.run(main())
