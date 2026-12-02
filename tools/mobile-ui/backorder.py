#!/usr/bin/env python3
# TESTING ONLY. AT-44 / D-234 / D-236 (a) on the phone: Android's Back closes what is on top first; the Back after it
# goes Home. Uses the preview host's /__preview/back (patch 39's lifecycle: a question first, then the shells, then
# HomeRequested). For Find in a view-only file (Word, Excel, text, web) it needs H-36 (FOR-FOUNDATION).
#   * PDF Find open → Back closes Find, stays on the Reader → Back goes Home
#   * the ⋮ sheet open → Back closes it
#   * an Excel file's View card open → Back closes it
#   * an Excel file's Find open → Back closes Find, stays on the Reader
#   backorder.py <url> <width> <height> <workbook.xlsx>   → PASS/FAIL per check, exit 1 on any FAIL
import asyncio, json, os, shutil, sys, tempfile, urllib.parse, urllib.request
from playwright.async_api import async_playwright
url, W, H, XLSX = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), os.path.abspath(sys.argv[4])
def post(p): return json.loads(urllib.request.urlopen(urllib.request.Request(url + p, method="POST"), timeout=60).read() or b"{}")

async def main():
    fails = 0
    def report(name, ok, detail=""):
        nonlocal fails
        fails += 0 if ok else 1
        print(("PASS " if ok else "FAIL ") + name, detail)
    tmp = tempfile.mkdtemp(prefix="chvd-back-"); xl = os.path.join(tmp, "backorder.xlsx"); shutil.copyfile(XLSX, xl)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": W, "height": H}, has_touch=True, is_mobile=True)
        pg = await ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        await pg.goto(url + "/reader"); await pg.wait_for_timeout(3000)
        if await pg.evaluate("document.documentElement.dataset.shell") != "phone":
            print("NOTE backorder.py is for the phone"); await b.close(); sys.exit(0)
        async def back():
            r = post("/__preview/back"); await pg.wait_for_timeout(900)
            return r.get("took"), await pg.evaluate("location.pathname")
        async def more():
            await pg.locator('.ph-bar button[aria-label="More"]').tap(); await pg.wait_for_timeout(600)
        async def to_reader():
            if await pg.evaluate("location.pathname") != "/reader":
                await pg.goto(url + "/reader"); await pg.wait_for_timeout(2500)

        await more(); await pg.locator(".ph-row", has_text="Find").first.tap(); await pg.wait_for_timeout(800)
        took, path = await back()
        report("PDF Find open: Back closes Find and stays on the Reader", await pg.locator(".rfind-box").count() == 0 and path == "/reader", [took, path])
        took, path = await back()
        report("then, nothing on top: Back goes Home", path == "/", [took, path])
        await to_reader()
        await more()
        took, path = await back()
        report("the ⋮ sheet open: Back closes it and stays", await pg.locator(".ph-sheet").count() == 0 and path == "/reader", [took, path])

        post("/__preview/open?path=" + urllib.parse.quote(xl)); await pg.goto(url + "/reader"); await pg.wait_for_timeout(3500)
        await more(); await pg.locator(".ph-row", has_text="View options").first.tap(); await pg.wait_for_timeout(900)
        had = await pg.locator(".fcard").count()
        took, path = await back()
        report("an Excel file's View card open: Back closes it and stays", had > 0 and await pg.locator(".fcard").count() == 0 and path == "/reader", [had, took, path])
        await more(); await pg.locator(".ph-row", has_text="Find").first.tap(); await pg.wait_for_timeout(900)
        had = await pg.locator(".rfind-box").count()
        took, path = await back()
        report("an Excel file's Find open: Back closes Find and stays on the Reader (H-36)", had > 0 and await pg.locator(".rfind-box").count() == 0 and path == "/reader", [had, took, path])
        await to_reader()
        await more(); await pg.locator(".ph-row", has_text="Close").first.tap(); await pg.wait_for_timeout(1000)
        report("no script errors", not errors, errors[:2])
        await b.close()
    shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(1 if fails else 0)
asyncio.run(main())
