#!/usr/bin/env python3
# TESTING ONLY. AT-50 (D-245, patch 43) on touch sizes: Arrange's desk ··· menu is a bottom sheet on the phone and the
# tablet, so every item can be reached by finger in portrait and landscape.
#   * a desk's ··· opens a sheet (.ph-sheet holding .desk-menu-sheet), inside the screen
#   * every item, scrolled to, is a 44 px row, on top, inside the screen
#   * Done closes the sheet; the desk keeps its pages
#   deskmenu.py <url> <width> <height> <some.pdf>   → PASS/FAIL per check, exit 1 on any FAIL
import asyncio, os, shutil, sys, tempfile, urllib.parse, urllib.request
from playwright.async_api import async_playwright
url, W, H, SRC = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), os.path.abspath(sys.argv[4])

BOX = """(e) => { const r = e.getBoundingClientRect(); const t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
    return { text: e.textContent.trim().replace(/\\s+/g, ' ').slice(0, 30), w: Math.round(r.width), h: Math.round(r.height), top: e === t || e.contains(t),
             inside: r.left >= 0 && r.right <= innerWidth + 0.5 && r.top >= 0 && r.bottom <= innerHeight + 0.5 }; }"""

async def main():
    fails = 0
    def report(name, ok, detail=""):
        nonlocal fails
        fails += 0 if ok else 1
        print(("PASS " if ok else "FAIL ") + name, detail)
    tmp = tempfile.mkdtemp(prefix="chvd-deskmenu-"); f = os.path.join(tmp, "deskmenu.pdf"); shutil.copyfile(SRC, f)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": W, "height": H}, has_touch=True, is_mobile=True)
        pg = await ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        urllib.request.urlopen(urllib.request.Request(url + "/__preview/arrange?path=" + urllib.parse.quote(f), method="POST"), timeout=120).read()
        await pg.goto(url + "/reader"); await pg.wait_for_timeout(3000)
        phone = await pg.evaluate("document.documentElement.dataset.shell") == "phone"
        m = pg.locator(".ph-nav-b" if phone else ".lb-mode", has_text="Arrange").first
        if not await m.evaluate("e => e.classList.contains('on')"):
            await m.tap(); await pg.wait_for_timeout(1500)
        pages = lambda: pg.evaluate("document.querySelectorAll('.desk [data-bench-id]').length")
        before = await pages()
        await pg.locator('.desk:has([data-bench-id]) .desk-more').last.tap(); await pg.wait_for_timeout(700)
        sheet = await pg.evaluate("""(() => { const m = document.querySelector('.ph-sheet .desk-menu-sheet'); if (!m) return null; const s = m.closest('.ph-sheet').getBoundingClientRect();
            return { box: [s.left, s.top, s.width, s.height].map(Math.round), inside: s.left >= 0 && s.right <= innerWidth + 0.5 && s.top >= 0 && s.bottom <= innerHeight + 0.5 }; })()""")
        report("a desk's ··· opens a bottom sheet, inside the screen", bool(sheet) and sheet["inside"], sheet)
        if sheet:
            n = await pg.locator(".desk-menu-sheet > button").count()
            bad = []
            for i in range(n):
                it = pg.locator(".desk-menu-sheet > button").nth(i)
                await it.scroll_into_view_if_needed(); await pg.wait_for_timeout(120)
                b2 = await it.evaluate(BOX)
                if not (b2["w"] >= 44 and b2["h"] >= 44 and b2["top"] and b2["inside"]): bad.append(b2)
            report(f"every item ({n}), scrolled to, is a 44 px row, on top, inside the screen", n > 0 and not bad, bad[:3])
            done = pg.locator(".ph-sheet button", has_text="Done").first
            await done.tap(); await pg.wait_for_timeout(700)
            report("Done closes the sheet; the desk keeps its pages", await pg.locator(".desk-menu-sheet").count() == 0 and await pages() == before, [before, await pages()])
        # empty the desks again (through the sheet)
        for _ in range(6):
            if not await pages(): break
            await pg.locator('.desk:has([data-bench-id]) .desk-more').last.tap(); await pg.wait_for_timeout(600)
            it = pg.locator(".desk-menu button", has_text="Delete all pages").first
            await it.scroll_into_view_if_needed(); await it.tap(); await pg.wait_for_timeout(1000)
        await pg.locator(".ph-nav-b" if phone else ".lb-mode", has_text="Read").first.tap(); await pg.wait_for_timeout(800)
        report("no script errors", not errors, errors[:2])
        await b.close()
    shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(1 if fails else 0)
asyncio.run(main())
