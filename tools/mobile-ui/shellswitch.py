#!/usr/bin/env python3
# TESTING ONLY. AT-55: the reading position (tab, page) survives the phone ↔ tablet shell switch, as when a window crosses
# 600 dp (split screen, a foldable, rotation). Uses the preview's /__preview/formfactor stand-in for the Android host.
#   shellswitch.py <url> <pdf> [rounds] [--shell-first]     (start the preview as tablet)
import asyncio, sys, urllib.request, urllib.parse, urllib.error
from playwright.async_api import async_playwright
url, pdf = sys.argv[1], sys.argv[2]
rounds = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3].isdigit() else 5
SIZE = {"tablet": (800, 1280), "phone": (412, 915)}
PAGE = """() => { const b=document.querySelector('.tb-pg-box'); if (b && b.offsetParent) return b.value;
  const p=document.querySelector('.ph-pager, .ph-pg'); return p ? (p.textContent.match(/\\d+/)||[''])[0] : ''; }"""
def post(path):
    if path.startswith("/__preview/formfactor?to="):
        # Foundation's patch 49 hook (kept, D-260 / build log 160) is form-factor?ff=; mine was formfactor?to= until then
        try:
            urllib.request.urlopen(urllib.request.Request(url + "/__preview/form-factor?ff=" + path.split("=", 1)[1], method="POST"), timeout=120).read()
            return
        except urllib.error.HTTPError as e:
            if e.code != 404: raise
    urllib.request.urlopen(urllib.request.Request(url + path, method="POST"), timeout=120).read()
async def main():
    post("/__preview/formfactor?to=tablet")
    post("/__preview/open?path=" + urllib.parse.quote(pdf))
    lost = 0; n = 0
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 800, "height": 1280}, has_touch=True, is_mobile=True)
        pg = await ctx.new_page(); await pg.goto(url + "/reader"); await pg.wait_for_timeout(4000)
        await pg.locator('.tb-pg-box').fill('5'); await pg.locator('.tb-pg-box').press('Enter'); await pg.wait_for_timeout(1500)
        start = await pg.evaluate(PAGE); print("start on page", start)
        cur = "tablet"
        for r in range(rounds * 2):
            to = "phone" if cur == "tablet" else "tablet"
            w, h = SIZE[to]
            if "--shell-first" in sys.argv:   # the host reports the form factor before the window has its new size
                post(f"/__preview/formfactor?to={to}"); await pg.set_viewport_size({"width": w, "height": h})
            else:
                await pg.set_viewport_size({"width": w, "height": h}); post(f"/__preview/formfactor?to={to}")
            seen = []
            for t in (1000, 3000, 6000):
                await pg.wait_for_timeout(t); seen.append(await pg.evaluate(PAGE))
            shell = await pg.evaluate("document.documentElement.dataset.shell")
            ok = seen[-1] == start; n += 1; lost += not ok
            print(("PASS " if ok else "FAIL ") + f"{cur} → {to} (shell {shell}): page at 1 s / 4 s / 10 s = {seen}")
            cur = to
        await b.close()
    print(f"{lost} of {n} switches lost the page")
    sys.exit(1 if lost else 0)
asyncio.run(main())
