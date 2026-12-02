#!/usr/bin/env python3
# TESTING ONLY. AT-42 on touch sizes: a mark's text the file can't hold yet (Tamil, emoji; D-217 / AT-33) is refused
# before the picker, and the person is told — on every shell, whether the save was asked from inside the Reader
# (the tablet's rail) or from outside it (the phone's floating Save as new PDF). The phone needs H-35
# (proposal/mobile-ui-hooks-19.patch): without it the Reader isn't redrawn and the refusal waits unseen.
#   * a text mark "சுவடி 😀", then Save as new PDF (phone: the floating button; tablet: the Mark rail's button)
#   * within 2 s the Marks card says "These letters can't be saved into the file yet", on top, inside the screen
#   * the mark is still there (nothing lost); the card's ✕ closes it
#   markrefuse.py <url> <width> <height>   → PASS/FAIL per check, exit 1 on any FAIL
import asyncio, sys
from playwright.async_api import async_playwright
url, W, H = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
SAYS = "These letters can't be saved into the file yet"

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
        await mode("Mark")
        before = await pg.locator(".mk-layer .mk-text, .mk-layer [data-mk-text]").count()
        tool = pg.locator(".ph-strip button", has_text="Text").first if phone else pg.locator('.srail .rb[aria-label="Text"]:visible').first
        await tool.tap(); await pg.wait_for_timeout(500)
        pb = await pg.evaluate("""(() => { let best = null, area = 0; for (const e of document.querySelectorAll('.mk-layer')) { const r = e.getBoundingClientRect();
            const a = Math.max(0, Math.min(r.right, innerWidth) - Math.max(r.left, 0)) * Math.max(0, Math.min(r.bottom, innerHeight) - Math.max(r.top, 0));
            if (a > area) { area = a; best = { x: r.left, y: r.top, w: r.width, h: r.height }; } } return best; })()""")
        await pg.touchscreen.tap(pb["x"] + pb["w"] * 0.3, max(pb["y"], 80) + 60); await pg.wait_for_timeout(900)
        ta = pg.locator(".mk-ta").first
        if not await ta.count():
            report("a text mark could be added", False, "no text box"); await b.close(); sys.exit(1)
        await ta.fill("சுவடி 😀"); await pg.wait_for_timeout(300)
        await pg.evaluate("document.activeElement && document.activeElement.blur()"); await pg.wait_for_timeout(600)

        save = pg.locator(".ph-fab").first if phone else pg.locator('.srail .rb[aria-label="Save as new PDF"]:visible').first
        if not await save.count():
            report("Save as new PDF can be reached", False, "none"); await b.close(); sys.exit(1)
        await save.tap()
        seen = None
        for _ in range(8):
            await pg.wait_for_timeout(250)
            seen = await pg.evaluate(f"""(() => {{ const c = [...document.querySelectorAll('.fcard')].find(e => e.textContent.includes({SAYS!r}) && e.getClientRects().length);
                if (!c) return null; const s = [...c.querySelectorAll('.fc-status')].find(e => e.textContent.includes({SAYS!r}));
                const r = (s || c).getBoundingClientRect(); const t = document.elementFromPoint(r.left + r.width / 2, r.top + Math.min(r.height / 2, 10));
                return {{ top: !!t && c.contains(t), inside: r.left >= 0 && r.right <= innerWidth + 0.5 && r.top >= 0 && r.bottom <= innerHeight + 0.5 }}; }})()""")
            if seen: break
        report(("phone: the floating" if phone else "tablet: the rail's") + " Save as new PDF — within 2 s the Marks card says the letters can't be saved yet, on top, inside the screen",
               bool(seen) and seen["top"] and seen["inside"], seen)
        after = await pg.evaluate("[...document.querySelectorAll('.mk-ta, .mk-layer *')].some(e => (e.value || e.textContent || '').includes('சுவடி'))")
        report("the mark is still there (nothing lost)", after)
        x = pg.locator(".fcard .fcard-x").first
        if await x.count():
            await x.tap(); await pg.wait_for_timeout(600)
            report("the card's ✕ closes it", await pg.evaluate(f"![...document.querySelectorAll('.fcard')].some(e => e.textContent.includes({SAYS!r}) && e.getClientRects().length)"))
        # leave the mark undone so later checks start as before
        for _ in range(3):
            await pg.keyboard.press("Control+z"); await pg.wait_for_timeout(300)
        await mode("Read")
        report("no script errors", not errors, errors[:2])
        await b.close()
    sys.exit(1 if fails else 0)
asyncio.run(main())
