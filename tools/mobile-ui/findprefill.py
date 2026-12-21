#!/usr/bin/env python3
# TESTING ONLY. N-8 (b), D-254, by touch on the tablet: when Find opens with words already in its box, they are
# selected, so the first key typed replaces them (none of the old words left, the first key not lost).
#   findprefill.py <url> <W> <H> <pdf> [--wt40]   (tablet sizes; Find is the rail's Find button; --wt40 from patch 48)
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

async def select_word(pg):
    # a word in the page's text layer, selected as a long-press would leave it
    return await pg.evaluate("""() => { const sp=[...document.querySelectorAll('svg text, svg tspan, .textLayer span')]
        .find(e => { const r=e.getBoundingClientRect(); return r.width>20 && r.top>80 && r.bottom<innerHeight-80 && /^[A-Za-z]{4,}/.test(e.textContent.trim()); });
        if (!sp) return null; const t=sp.firstChild, w=t.textContent.match(/[A-Za-z]{4,}/)[0], i=t.textContent.indexOf(w);
        const r=document.createRange(); r.setStart(t,i); r.setEnd(t,i+w.length); const s=getSelection(); s.removeAllRanges(); s.addRange(r); return w; }""")

async def main():
    urllib.request.urlopen(urllib.request.Request(url + "/__preview/open?path=" + urllib.parse.quote(pdf), method="POST"), timeout=120).read()
    async with async_playwright() as p:
        br = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        ctx = await br.new_context(viewport={"width": W, "height": H}, has_touch=True, is_mobile=True)
        pg = await ctx.new_page(); await pg.goto(url + "/reader"); await pg.wait_for_timeout(4000)
        w = await select_word(pg)
        check(bool(w), "a word selected on the page", repr(w))
        if not w: await br.close(); sys.exit(1)
        await open_find(pg)
        st = await pg.evaluate("() => { const e=[...document.querySelectorAll('.rfind-box')].pop(); return {v:e.value, a:e.selectionStart, b:e.selectionEnd, focus: document.activeElement===e}; }")
        check(st["v"] == w and st["focus"], "Find opens filled with the selected word, box focused", str(st))
        check(st["a"] == 0 and st["b"] == len(st["v"]), "the word is highlighted (all selected)", str(st))
        await pg.keyboard.type("rot", delay=120); await pg.wait_for_timeout(400)
        v = await pg.locator(".rfind-box").last.input_value()
        check(v == "rot", "typing replaces it, first key kept", repr(v))
        # typed straight after the tap (M-36: keys wait for the box), 30 ms apart
        await pg.locator(".rfind-x").last.tap(); await pg.wait_for_timeout(800)
        w2 = await select_word(pg)
        b = pg.locator('.rb[aria-label="Find"]').first
        if not await b.is_visible():
            await pg.locator('.rb-viewfold, .rb[aria-label="Tools"]').first.tap(); await pg.wait_for_timeout(600)
        await b.tap(); await pg.keyboard.type("layer", delay=30); await pg.wait_for_timeout(1500)
        v = await pg.locator(".rfind-box").last.input_value()
        check(v == "layer", "typed straight after the tap: replaces the word, in order, nothing doubled", repr(v) + f" (word {w2!r})")
        # nothing selected: Find opens as before (no highlight needed, last words kept as they were)
        await pg.locator(".rfind-x").last.tap(); await pg.wait_for_timeout(800)
        await pg.evaluate("() => getSelection().removeAllRanges()")
        await open_find(pg)
        st = await pg.evaluate("() => { const e=[...document.querySelectorAll('.rfind-box')].pop(); return {v:e.value, a:e.selectionStart, b:e.selectionEnd}; }")
        if "--wt40" in sys.argv:   # WT-40 (a), patch 48: the last search's words come highlighted too
            check(st["v"] != "" and st["a"] == 0 and st["b"] == len(st["v"]), "nothing selected: Find reopens with the last words highlighted (WT-40 (a))", str(st))
            await pg.keyboard.type("rot", delay=120); await pg.wait_for_timeout(400)
            v = await pg.locator(".rfind-box").last.input_value()
            check(v == "rot", "typing replaces the last words", repr(v))
        else:
            print("INFO nothing selected, Find reopens with:", st)
        await br.close()
    sys.exit(1 if fails else 0)
asyncio.run(main())
