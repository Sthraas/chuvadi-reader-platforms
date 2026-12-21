#!/usr/bin/env python3
# TESTING ONLY. M-34 on the tablet: every rail button's own box ≥ 44 px, a tap at its centre lands on it, it holds only its icon
# (its box no wider than the rail), and buttons don't move when the rail opens. A button under D-150's pinned Save
# counts when the rail scrolled to its end shows it clear. rails34.py <url> <W> <H> <pdf>   (tablet sizes; the preview opens <pdf>)
import asyncio, sys, urllib.request, urllib.parse
from playwright.async_api import async_playwright
url, W, H, pdf = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
JS = """() => [...document.querySelectorAll('.srail .rb')].filter(e => e.getBoundingClientRect().width).map(e => {
  const q = e.getBoundingClientRect(), rl = e.closest('.srail').getBoundingClientRect();
  const t = document.elementFromPoint(q.left + q.width/2, q.top + q.height/2);
  return { t: e.title || e.textContent.trim().slice(0,20), x: Math.round(q.left), y: Math.round(q.top), w: Math.round(q.width), h: Math.round(q.height),
           hit: e === t || e.contains(t), inRail: q.left >= rl.left - 0.5 && q.right <= rl.right + 0.5, onScreen: q.bottom <= innerHeight && q.top >= 0 }; })"""
async def main():
    urllib.request.urlopen(urllib.request.Request(url + "/__preview/open?path=" + urllib.parse.quote(pdf), method="POST"), timeout=120).read()
    fails = 0
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": W, "height": H}, has_touch=True, is_mobile=True)
        pg = await ctx.new_page(); await pg.goto(url + "/reader"); await pg.wait_for_timeout(3500)
        for name in ("View", "Mark", "Protect", "Arrange", "Sign"):
            m = pg.locator(".lb-mode", has_text=name).first
            if not await m.count(): continue
            await m.tap(); await pg.wait_for_timeout(1300)
            r = await pg.evaluate(JS)
            vis = [x for x in r if x["onScreen"]]
            bad = [x for x in vis if not (x["w"] >= 44 and x["h"] >= 44 and x["hit"] and x["inRail"])]
            if bad and all(x["w"] >= 44 and x["h"] >= 44 and x["inRail"] for x in bad):
                # D-150: a rail taller than the screen keeps its Save pinned at the foot and the list scrolls under it.
                # Scroll the rail to its end and tap-test those again: they must be reachable, not uncovered at rest.
                await pg.evaluate("() => document.querySelectorAll('.srail, .srail-tools').forEach(s => s.scrollTop = s.scrollHeight)")
                await pg.wait_for_timeout(500)
                again = {x["t"]: x for x in await pg.evaluate(JS)}
                bad = [x for x in bad if not again.get(x["t"], {}).get("hit")]
                await pg.evaluate("() => document.querySelectorAll('.srail, .srail-tools').forEach(s => s.scrollTop = 0)")
                await pg.wait_for_timeout(300)
            ok = len(vis) > 0 and not bad; fails += not ok
            print(("PASS " if ok else "FAIL ") + f"{name}: {len(vis)} rail buttons on screen, each ≥ 44 px, inside its rail, a centre tap lands on it", bad[:4])
            rail = pg.locator(".srail").first
            if await rail.count():
                before = [(x["x"], x["y"]) for x in r]
                await pg.evaluate("() => document.querySelectorAll('.srail').forEach(s => s.classList.add('open'))"); await pg.wait_for_timeout(500)
                after = await pg.evaluate(JS)
                ys = [x["y"] for x in after] == [y for _, y in before]
                await pg.evaluate("() => document.querySelectorAll('.srail').forEach(s => s.classList.remove('open'))"); await pg.wait_for_timeout(300)
                fails += not ys
                print(("PASS " if ys else "FAIL ") + f"{name}: opening the rail moves no button up or down")
        await b.close()
    sys.exit(1 if fails else 0)
asyncio.run(main())
