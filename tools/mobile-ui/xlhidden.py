#!/usr/bin/env python3
# TESTING ONLY. D-214 on touch sizes: an Excel workbook shows as in Excel — hidden rows, columns and sheets are not
# there — until "Show hidden rows, columns and sheets" is switched on; then they show greyed, hidden sheets marked.
#   * by default: only the shown sheets have tabs; the hidden row and column take no room; no greyed cells
#   * the switch can be reached by finger — phone: ⋮ › View options; tablet: the View button on the folded rail, or
#     the unfolded View rail's own button — and is 44 px or more each way, on top, inside the screen
#   * switched on: the hidden sheet gets a tab marked "hidden"; the hidden row and column are there, greyed
#   * switched off again: back as it was
#   xlhidden.py <url> <width> <height>   → PASS/FAIL per check, exit 1 on any FAIL
# Uses tests/ChuvadiReader.Tests/Fixtures/Office/layout.xlsx (row 5 and column C hidden; sheet "Secret" hidden, "Deep"
# very hidden), copied to a temp folder first; its tab is closed again at the end.
# The phone route needs H-35 (proposal/mobile-ui-hooks-19.patch) until Foundation lands it: without it the View card
# only appears at the Reader's next redraw.
import asyncio, os, shutil, sys, tempfile, urllib.parse, urllib.request
from playwright.async_api import async_playwright
url, W, H = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "tests", "ChuvadiReader.Tests", "Fixtures", "Office", "layout.xlsx"))

STATE = """() => ({
    tabs: [...document.querySelectorAll('.xv-tab')].map(e => e.textContent.trim().replace(/\\s+/g, ' ')),
    greyed: document.querySelectorAll('.xv-cell.hidden-part').length,
    row5: (() => { const h = [...document.querySelectorAll('.xv-rowhdr')].find(e => e.textContent.trim() === '5'); return h ? Math.round(h.getBoundingClientRect().height) : 0; })(),
    colC: (() => { const h = [...document.querySelectorAll('.xv-colhdr')].find(e => e.textContent.trim() === 'C'); return h ? Math.round(h.getBoundingClientRect().width) : 0; })() })"""
# The switch: the View card's row (phone; tablet with the View rail folded), or the View rail's own button (an
# unfolded rail, e.g. 1280×800).
SWITCH = """() => { const rail = [...document.querySelectorAll('.rb[aria-label="Show hidden rows, columns and sheets"]')].find(e => e.getClientRects().length);
    const t = document.querySelector('.fc-toggle') || rail; if (!t) return null; const r = t.getBoundingClientRect();
    const h = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
    return { kind: t === rail ? 'rail' : 'card', box: [r.left, r.top, r.width, r.height].map(Math.round), top: !!h && t.contains(h),
             on: t === rail ? t.getAttribute('aria-pressed') === 'true' : t.querySelector('input').checked,
             inside: r.left >= 0 && r.right <= innerWidth + 0.5 && r.top >= 0 && r.bottom <= innerHeight + 0.5,
             text: t === rail ? t.getAttribute('aria-label') : t.textContent.trim() }; }"""

async def main():
    fails = 0
    def report(name, ok, detail=""):
        nonlocal fails
        fails += 0 if ok else 1
        print(("PASS " if ok else "FAIL ") + name, detail)
    tmp = tempfile.mkdtemp(prefix="chvd-xlhidden-"); f = os.path.join(tmp, "xlhidden-layout.xlsx"); shutil.copyfile(SRC, f)
    urllib.request.urlopen(urllib.request.Request(url + "/__preview/open?path=" + urllib.parse.quote(f), method="POST"), timeout=60).read()
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": W, "height": H}, has_touch=True, is_mobile=True)
        pg = await ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        await pg.goto(url + "/reader"); await pg.wait_for_timeout(4000)
        phone = await pg.evaluate("document.documentElement.dataset.shell") == "phone"

        s = await pg.evaluate(STATE)
        report("by default the hidden sheets have no tab", s["tabs"] == ["Layout", "Settings"], s["tabs"])
        report("by default the hidden row 5 and column C take no room, and nothing is greyed",
               s["row5"] == 0 and s["colC"] == 0 and s["greyed"] == 0, s)

        async def open_switch():
            if phone:
                await pg.locator('.ph-bar button[aria-label="More"]').tap(); await pg.wait_for_timeout(600)
                row = pg.locator(".ph-row", has_text="View options").first
                if not await row.count(): return "no View options row in ⋮"
                await row.scroll_into_view_if_needed(); await row.tap()
            else:
                if await pg.locator('.rb[aria-label="Show hidden rows, columns and sheets"]:visible').count():
                    return None   # the unfolded View rail carries the switch itself
                btn = pg.locator('.rb-viewfold:visible').first
                if not await btn.count(): return "no View button on the rail"
                await btn.tap()
            await pg.wait_for_timeout(1000)
            return None
        async def close_card():
            x = pg.locator(".fcard .fcard-x").first
            if await x.count(): await x.tap(); await pg.wait_for_timeout(600)

        async def flip(m):
            if m["kind"] == "rail":
                await pg.locator('.rb[aria-label="Show hidden rows, columns and sheets"]:visible').first.tap(); await pg.wait_for_timeout(1500)
            else:
                await pg.locator(".fc-toggle").tap(); await pg.wait_for_timeout(1500); await close_card()

        why = await open_switch()
        m = await pg.evaluate(SWITCH)
        route = "phone: ⋮ › View options opens the View card with the switch" if phone else \
            ("tablet: the unfolded View rail has the switch as a button" if m and m["kind"] == "rail" else "tablet: the rail's View button opens the View card with the switch")
        report(route, m is not None and "Show hidden rows, columns and sheets" in m["text"], why or m)
        report("the switch is 44 px or more each way, on top, inside the screen, and off",
               bool(m) and m["box"][2] >= 44 and m["box"][3] >= 44 and m["top"] and m["inside"] and not m["on"], m)
        if m:
            await flip(m)
            s = await pg.evaluate(STATE)
            report("switched on: the hidden sheet has a tab, marked hidden", any(t.startswith("Secret") and "hidden" in t for t in s["tabs"]), s["tabs"])
            report("switched on: row 5 and column C are there, and their cells greyed", s["row5"] > 0 and s["colC"] > 0 and s["greyed"] > 0, s)
            await open_switch()
            m2 = await pg.evaluate(SWITCH)
            report("the switch shows on when reached again", bool(m2) and m2["on"], m2)
            if m2:
                await flip(m2)
            s = await pg.evaluate(STATE)
            report("switched off again: as by default", s["tabs"] == ["Layout", "Settings"] and s["row5"] == 0 and s["colC"] == 0 and s["greyed"] == 0, s)

        # close this run's tab again
        for _ in range(3):
            if not await pg.evaluate("document.body.innerText.includes('xlhidden-')"): break
            if phone:
                await pg.locator('.ph-bar button[aria-label="More"]').tap(); await pg.wait_for_timeout(500)
                await pg.locator(".ph-row", has_text="Close").first.tap()
            else:
                await pg.locator(".tb-doc").tap(); await pg.wait_for_timeout(400)
                await pg.locator(".pop-item", has_text="Close").first.tap()
            await pg.wait_for_timeout(1000)
            if await pg.locator(".closeq button", has_text="Discard").count():
                await pg.locator(".closeq button", has_text="Discard").tap(); await pg.wait_for_timeout(800)
        report("no script errors", not errors, errors[:2])
        await b.close()
    shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(1 if fails else 0)
asyncio.run(main())
