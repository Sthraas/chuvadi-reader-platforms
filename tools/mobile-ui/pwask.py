#!/usr/bin/env python3
# TESTING ONLY. D-225 (2) on touch sizes: a page operation on a file whose permissions forbid assembling its pages
# asks for the permissions password first, and writes nothing without it. Reached by finger with Arrange › a desk's
# ··· › Bind desk, the desk holding such a file's pages.
#   * the question "Permissions password": the field and Continue / Cancel each 44 px or more, on top, inside the
#     screen; the same with the system bars' insets set and with the keyboard up
#   * Continue is off while the field is empty; a wrong password says so and keeps the question
#   * Cancel: no question left, the desk keeps its pages, nothing bound
#   * the right password goes on (to the next question, if any, which is answered Cancel)
#   pwask.py <url> <width> <height> <locked.pdf> <owner password>   → PASS/FAIL per check, exit 1 on any FAIL
# <locked.pdf>: opens without a password, permissions forbid assembling pages (e.g. made with pikepdf:
# Encryption(user="", owner=..., R=6, allow=Permissions(modify_assembly=False))). Copied to a temp folder first.
import asyncio, os, shutil, sys, tempfile, urllib.parse, urllib.request
from playwright.async_api import async_playwright
url, W, H, SRC, OWNER = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), os.path.abspath(sys.argv[4]), sys.argv[5]

MEASURE = """(inset) => { const c = document.querySelector('.pwq'); if (!c) return null; const r = c.getBoundingClientRect();
    const box = e => { const q = e.getBoundingClientRect(); const t = document.elementFromPoint(q.left + q.width / 2, q.top + q.height / 2);
        return { what: e.tagName === 'INPUT' ? 'field' : e.textContent.trim(), w: Math.round(q.width), h: Math.round(q.height), top: e === t || e.contains(t),
                 inside: q.left >= 0 && q.right <= innerWidth + 0.5 && q.top >= inset[0] && q.bottom <= innerHeight - inset[1] + 0.5 }; };
    return { title: c.querySelector('.closeq-title').textContent.trim(), text: c.querySelector('.closeq-text').textContent.replace(/\\s+/g, ' ').trim(),
             err: (c.querySelector('.closeq-err') || {}).textContent || '', box: [r.left, r.top, r.width, r.height].map(Math.round),
             continueOff: c.querySelector('button.primary').disabled,
             parts: [c.querySelector('.pwq-in'), ...c.querySelectorAll('.closeq-btns button')].map(box) }; }"""

async def main():
    fails = 0
    def report(name, ok, detail=""):
        nonlocal fails
        fails += 0 if ok else 1
        print(("PASS " if ok else "FAIL ") + name, detail)
    tmp = tempfile.mkdtemp(prefix="chvd-pwask-"); f = os.path.join(tmp, "pwask-locked.pdf"); shutil.copyfile(SRC, f)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": W, "height": H}, has_touch=True, is_mobile=True)
        pg = await ctx.new_page(); cdp = await ctx.new_cdp_session(pg)
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        urllib.request.urlopen(urllib.request.Request(url + "/__preview/arrange?path=" + urllib.parse.quote(f), method="POST"), timeout=120).read()
        await pg.goto(url + "/reader"); await pg.wait_for_timeout(3000)
        phone = await pg.evaluate("document.documentElement.dataset.shell") == "phone"
        mode = pg.locator(".ph-nav-b" if phone else ".lb-mode", has_text="Arrange").first
        if not await mode.evaluate("e => e.classList.contains('on')"):
            await mode.tap(); await pg.wait_for_timeout(1500)
        pages = lambda: pg.evaluate("document.querySelectorAll('.desk [data-bench-id]').length")
        async def desk_menu(item):
            await pg.locator('.desk:has([data-bench-id]) .desk-more').last.tap(); await pg.wait_for_timeout(500)
            it = pg.locator(".desk-menu button", has_text=item).first
            await it.scroll_into_view_if_needed(); await it.tap(); await pg.wait_for_timeout(1500)
        def good(m):
            return bool(m) and m["title"] == "Permissions password" and [x["what"] for x in m["parts"]] == ["field", "Continue", "Cancel"] \
                and all(x["w"] >= 44 and x["h"] >= 44 and x["top"] and x["inside"] for x in m["parts"])

        before = await pages()
        await desk_menu("Bind desk")
        m = await pg.evaluate(MEASURE, [0, 0])
        report("Bind desk on a file that forbids assembling asks for the permissions password first", bool(m) and "pwask-locked.pdf" in m["text"], m and m["text"][:140])
        report("the field and Continue / Cancel each 44 px or more, on top, inside the screen", good(m), m and m["parts"])
        report("Continue is off while the field is empty", bool(m) and m["continueOff"])
        if m:
            try:
                await cdp.send("Emulation.setSafeAreaInsetsOverride", {"insets": {"top": 24, "bottom": 48}}); await pg.wait_for_timeout(500)
                m2 = await pg.evaluate(MEASURE, [24, 48])
                report("with the system bars' insets (24 top, 48 bottom) nothing of it is under them", good(m2), m2 and m2["parts"])
                await cdp.send("Emulation.setSafeAreaInsetsOverride", {"insets": {}}); await pg.wait_for_timeout(300)
            except Exception as e:
                report("with the system bars' insets nothing of it is under them", False, f"could not set insets: {e}")
            await pg.locator(".pwq-in").tap(); await pg.wait_for_timeout(300)
            short = H - (320 if H > W else 200)
            await pg.set_viewport_size({"width": W, "height": short}); await pg.wait_for_timeout(700)
            m3 = await pg.evaluate(MEASURE, [0, 0])
            report(f"with the keyboard up (window {W}×{short}) the field and both answers are on screen and on top", good(m3), m3 and m3["parts"])
            await pg.set_viewport_size({"width": W, "height": H}); await pg.wait_for_timeout(500)

            await pg.locator(".pwq-in").fill("not-the-password"); await pg.wait_for_timeout(200)
            await pg.locator(".pwq button", has_text="Continue").tap(); await pg.wait_for_timeout(1500)
            m4 = await pg.evaluate(MEASURE, [0, 0])
            report("a wrong password says so and keeps the question", bool(m4) and m4["err"].strip() != "", m4 and m4["err"])
            if m4:
                await pg.locator(".pwq button", has_text="Cancel").tap(); await pg.wait_for_timeout(1500)
            report("Cancel: the question goes, the desk keeps its pages, nothing bound",
                   await pg.locator(".pwq").count() == 0 and await pages() == before and await pg.locator(".pageopq").count() == 0, [before, await pages()])

            await desk_menu("Bind desk")
            if await pg.locator(".pwq").count():
                await pg.locator(".pwq-in").fill(OWNER); await pg.wait_for_timeout(200)
                await pg.locator(".pwq button", has_text="Continue").tap(); await pg.wait_for_timeout(2000)
                report("the right password goes on (the question goes)", await pg.locator(".pwq").count() == 0)
                if await pg.locator(".pageopq").count():
                    await pg.locator(".pageopq button", has_text="Cancel").tap(); await pg.wait_for_timeout(1000)
            else:
                report("the question comes again on a second Bind", False, "no question")

        # empty the desks again
        for _ in range(6):
            if not await pages(): break
            await desk_menu("Delete all pages")
            if await pg.locator(".closeq button, .pageopq button", has_text="Delete").count():
                await pg.locator(".closeq button, .pageopq button", has_text="Delete").first.tap(); await pg.wait_for_timeout(600)
        report("no script errors", not errors, errors[:2])
        await b.close()
    shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(1 if fails else 0)
asyncio.run(main())
