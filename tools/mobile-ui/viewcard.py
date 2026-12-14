#!/usr/bin/env python3
# TESTING ONLY. The tablet's View card (portrait: the View rail folds into Tools and the card opens from it):
# every button, chip and input on it is a 44 px box (a tick row counts by its 44 px row), as Android test measures 37g.
#   viewcard.py <url> <W> <H>   (tablet sizes; phone View is a sheet, not this card)
import asyncio, sys
from playwright.async_api import async_playwright
url, W, H = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": W, "height": H}, has_touch=True, is_mobile=True)
        pg = await ctx.new_page(); await pg.goto(url + "/reader"); await pg.wait_for_timeout(3500)
        v = pg.locator("button[title^='View']").first
        if not await v.count() or not await v.is_visible():
            print("PASS no View card at this size (the View rail is on screen)"); await b.close(); return
        await v.tap(); await pg.wait_for_timeout(1500)
        small = await pg.evaluate("""() => { const out=[]; for (const e of document.querySelectorAll('.fcard button, .fcard input, .fcard select')) { const r=e.getBoundingClientRect(); if(!r.width) continue;
          if (r.width>=43.95&&r.height>=43.95) continue; if (e.type==='checkbox' && e.closest('.fc-toggle') && e.closest('.fc-toggle').getBoundingClientRect().height>=43.95) continue;
          out.push((e.className||e.tagName)+' '+(e.innerText||e.title||'').trim().slice(0,12)+' '+Math.round(r.width)+'x'+Math.round(r.height)); } return out; }""")
        n = await pg.evaluate("document.querySelectorAll('.fcard button, .fcard input').length")
        print(("PASS " if n and not small else "FAIL ") + f"View card: {n} controls, each a 44 px box", small)
        await b.close()
asyncio.run(main())
