#!/usr/bin/env python3
# TESTING ONLY. N-8 (b), D-254, by touch on the tablet: when Find opens with words already in its box, they are
# selected, so the first key typed replaces them (none of the old words left, the first key not lost).
#   findprefill.py <url> <W> <H> <pdf>     (tablet sizes; Find is the rail's Find button)
import asyncio, sys, urllib.request, urllib.parse
from playwright.async_api import async_playwright
url, W, H, pdf = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
fails = 0
def check(ok, what, extra=""):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + what + (f"  {extra}" if extra else ""))

async def open_find(pg):
    b = pg.locator('.rb[aria-label="Find"]').first
    if not await b.is_visible():
        await pg.locator('.rb-viewfold, .rb[aria-label="Tools"]').first.tap(); await pg.wait_for_timeout(600)
    await b.tap(); await pg.wait_for_timeout(1200)

async def main():
    urllib.request.urlopen(urllib.request.Request(url + "/__preview/open?path=" + urllib.parse.quote(pdf), method="POST"), timeout=120).read()
    async with async_playwright() as p:
        br = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        ctx = await br.new_context(viewport={"width": W, "height": H}, has_touch=True, is_mobile=True)
        pg = await ctx.new_page(); await pg.goto(url + "/reader"); await pg.wait_for_timeout(3500)
        await open_find(pg)
        box = pg.locator(".rfind-box").last
        await pg.keyboard.type("zephyrine", delay=120); await pg.keyboard.press("Enter"); await pg.wait_for_timeout(2500)
        check(await box.input_value() == "zephyrine", "first search typed as is", await box.input_value())
        await pg.locator(".rfind-x").last.tap(); await pg.wait_for_timeout(800)
        await open_find(pg)
        st = await pg.evaluate("() => { const e=[...document.querySelectorAll('.rfind-box')].pop(); return {v:e.value, a:e.selectionStart, b:e.selectionEnd, focus: document.activeElement===e}; }")
        check(st["v"] != "" and st["focus"], "Find reopens with its words, box focused", str(st))
        check(st["a"] == 0 and st["b"] == len(st["v"]), "the words are all selected (highlighted)", str(st))
        await pg.keyboard.type("rot", delay=120); await pg.wait_for_timeout(400)
        v = await box.input_value()
        check(v == "rot", "typing replaces them, first key kept", repr(v))
        # a tap inside the selected words puts the caret there (a person editing them, not replacing)
        await pg.locator(".rfind-x").last.tap(); await pg.wait_for_timeout(800)
        await open_find(pg)
        r = await box.bounding_box()
        await pg.touchscreen.tap(r["x"] + r["width"] * 0.6, r["y"] + r["height"] / 2); await pg.wait_for_timeout(500)
        st = await pg.evaluate("() => { const e=[...document.querySelectorAll('.rfind-box')].pop(); return {v:e.value, a:e.selectionStart, b:e.selectionEnd}; }")
        print("INFO a second tap into the box:", st)
        await br.close()
    sys.exit(1 if fails else 0)
asyncio.run(main())
