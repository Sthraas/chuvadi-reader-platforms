"""Patch 47 on the portal: N-8 (D-254) Ctrl F with words selected puts them in the Find box highlighted, so typing replaces
them; M-36 keys typed straight after Ctrl F go into the box, in order, none to the page; AT-53 the count shows as soon as
the search has its matches. Chromium also runs M-36 with the CPU slowed 6x (the 15-Intel shape).
Usage: python3 find_probe.py <base-url> <chromium|firefox|webkit> <out folder> [tries]"""
import sys, time
sys.path.insert(0, "/home/claude/wt-verify/tests/web-e2e")
from pdfs import sign_in_as, sign_out
from playwright.sync_api import sync_playwright

B, BR, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
TRIES = int(sys.argv[4]) if len(sys.argv) > 4 else 10
BOX = "input[placeholder*='Find in document']"
def check(n, ok, d=""): print(f"{'PASS' if ok else 'FAIL'} [{BR}] {n}" + (f" — {d}" if not ok else ""), flush=True)
SELECT = r"""(w) => { const walker = document.createTreeWalker(document.querySelector('.rpage'), NodeFilter.SHOW_TEXT);
  let n; while ((n = walker.nextNode())) { const i = n.textContent.indexOf(w); if (i >= 0) { const r = document.createRange();
  r.setStart(n, i); r.setEnd(n, i + w.length); const s = getSelection(); s.removeAllRanges(); s.addRange(r); return s.toString(); } } return null; }"""
STATE = "() => { const b = document.querySelector(\"" + BOX.replace('"', '\\"') + "\"); return b ? {v: b.value, s: b.selectionStart, e: b.selectionEnd, f: document.activeElement === b} : null }"

with sync_playwright() as p:
    b = getattr(p, BR).launch(); c = b.new_context(viewport={"width": 1440, "height": 900}); sign_in_as(c, B, f"find-{BR}"); pg = c.new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:100]))
    pg.goto(B + "/", wait_until="commit"); pg.wait_for_selector("text=Upload a file…", timeout=30000)
    with pg.expect_file_chooser() as fc: pg.locator("text=Upload a file…").first.click()
    fc.value.set_files("/tmp/corpus/text-13.pdf"); pg.wait_for_selector(".rpage", timeout=60000); pg.wait_for_timeout(2500)
    # N-8
    sel = pg.evaluate(SELECT, "quick brown")
    pg.keyboard.press("Control+f"); pg.wait_for_timeout(1500); st = pg.evaluate(STATE)
    check("N-8 Ctrl F with words selected puts them in the Find box", sel == "quick brown" and st and st["v"] == "quick brown", (sel, st))
    check("N-8 ... highlighted (all of it selected in the box) with the keyboard there", st and st["f"] and st["s"] == 0 and st["e"] == len(st["v"]), st)
    pg.keyboard.type("lazy dog", delay=40); pg.wait_for_timeout(500); st = pg.evaluate(STATE)
    check("N-8 typing replaces them", st and st["v"] == "lazy dog", st)
    # AT-53
    pg.fill(BOX, "Line 5:"); t0 = time.time(); pg.keyboard.press("Enter"); shown = None
    for _ in range(100):
        if pg.evaluate("() => /\\b1\\s*\\/\\s*13\\b/.test(document.body.innerText)"): shown = time.time() - t0; break
        pg.wait_for_timeout(50)
    check("AT-53 the count shows promptly (under 2 s)", shown is not None and shown < 2, shown and round(shown, 2))
    pg.keyboard.press("Escape"); pg.wait_for_timeout(600); pg.mouse.click(700, 500); pg.wait_for_timeout(400)
    pg.keyboard.press("Control+f"); pg.wait_for_timeout(1500); st = pg.evaluate(STATE)
    check("WT-40 Ctrl F again after a search: the old words come back highlighted", st and st["v"] == "Line 5:" and st["f"] and st["s"] == 0 and st["e"] == len(st["v"]), st)
    pg.keyboard.type("page", delay=40); pg.wait_for_timeout(500); st2 = pg.evaluate(STATE)
    check("WT-40 ... so typing replaces them", st2 and st2["v"] == "page", st2)
    pg.fill(BOX, ""); pg.keyboard.press("Escape"); pg.wait_for_timeout(600)
    # M-36
    def m36(label, cdp=None):
        good = 0; bad = []
        for i in range(TRIES):
            pg.keyboard.press("Escape"); pg.mouse.click(700, 500); pg.wait_for_timeout(500)
            url0 = pg.url; mode0 = pg.evaluate("() => document.querySelector('.lb-mode.on')?.getAttribute('title') || ''")
            pg.keyboard.press("Control+f"); pg.keyboard.type("page", delay=80 if i % 2 else 0); pg.wait_for_timeout(2500)
            st = pg.evaluate(STATE); mode1 = pg.evaluate("() => document.querySelector('.lb-mode.on')?.getAttribute('title') || ''")
            if st and st["v"] == "page" and pg.url == url0 and mode1 == mode0: good += 1
            else: bad.append((st and st["v"], mode0[:10], mode1[:10]))
            if pg.locator(BOX).count() and pg.locator(BOX).first.is_visible(): pg.fill(BOX, "")  # start the next try with an empty box
        check(f"M-36 'page' typed straight after Ctrl F lands whole in the box, nothing to the page ({label})", good == TRIES, f"{good}/{TRIES}; {bad[:3]}")
    m36("normal speed")
    if BR == "chromium":
        cdp = c.new_cdp_session(pg); cdp.send("Emulation.setCPUThrottlingRate", {"rate": 6})
        m36("CPU slowed 6x"); cdp.send("Emulation.setCPUThrottlingRate", {"rate": 1})
    check("no script errors", not errs, errs[:2])
    sign_out(c, B); b.close()
