"""Patch 35 BUG-02 / BUG-10 on the portal (every key goes through the server): keys typed at once after Ctrl K or
Ctrl B land in the field that opens. python3 typeahead_probe.py <dev base> <engine> [tries] [ms between keys]  (Web Test; tooling only)"""
import sys, time; sys.path.insert(0, "/home/claude/wt-verify/tests/web-e2e")
from pdfs import sign_in_as
from playwright.sync_api import sync_playwright
B, eng = sys.argv[1].rstrip('/'), sys.argv[2]; N = int(sys.argv[3]) if len(sys.argv) > 3 else 5; D = int(sys.argv[4]) if len(sys.argv) > 4 else 0
def check(n, ok, d=""): print(("PASS " if ok else "FAIL ") + f"[{eng}] {n}" + (f" — {d}" if d != "" else ""), flush=True)
with sync_playwright() as p:
    b = getattr(p, eng).launch(); c = b.new_context(viewport={"width": 1440, "height": 900})
    sign_in_as(c, B, f"ta-{eng}-{int(time.time()) % 100000}"); pg = c.new_page(); pg.goto(B + "/"); pg.wait_for_selector("nav.leftbar >> text=Upload")
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:120]))
    with pg.expect_file_chooser() as fc: pg.click("nav.leftbar >> text=Upload")
    fc.value.set_files("/tmp/corpus/text-13.pdf"); pg.wait_for_selector(".rpage", timeout=60000); pg.wait_for_timeout(1500)
    pg.mouse.click(700, 450)
    for i in range(N):
        pg.keyboard.press("Control+k"); pg.keyboard.type("layer", delay=D); pg.wait_for_timeout(800)
        v = pg.evaluate("() => { const i = document.querySelector('.cmd-in'); return i ? i.value : null; }")
        check(f"Ctrl K then 'layer' at once (try {i+1}): the bar holds all of it", v == "layer", repr(v))
        pg.keyboard.press("Escape"); pg.wait_for_timeout(400); pg.mouse.click(700, 450)
    pg.keyboard.press("Control+b"); pg.keyboard.type("Results", delay=0); pg.wait_for_timeout(1000)
    bm = pg.evaluate("() => { const i = document.querySelector('.bm-rename'); return i ? [i.value, document.activeElement === i] : null; }")
    check("Ctrl B then 'Results' at once: the new bookmark is named Results, field focused", bm == ["Results", True], bm)
    check("no script errors", not errs, errs[:3])
    b.close()
