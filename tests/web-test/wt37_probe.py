"""WT-37: Find on a page turned with "Rotate this page (view only)" must highlight the hit where it is on the turned page.
text-13.pdf, turned a quarter clockwise: "Line 5:" is the fifth column from the right, near the top, and reads downwards.
Usage: python3 wt37_probe.py <base-url> <chromium|firefox|webkit> <out folder>"""
import sys, time
sys.path.insert(0, "/home/claude/wt-verify/tests/web-e2e")
from pdfs import sign_in_as
from playwright.sync_api import sync_playwright

B, BR, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
def check(n, ok, d=""): print(f"{'PASS' if ok else 'FAIL'} [{BR}] {n}" + (f" — {d}" if not ok else ""))
with sync_playwright() as p:
    b = getattr(p, BR).launch(); c = b.new_context(viewport={"width": 1440, "height": 900})
    sign_in_as(c, B, f"wt37-{BR}-{int(time.time()) % 100000}"); pg = c.new_page()
    pg.goto(B + "/", wait_until="commit"); pg.wait_for_selector("text=Upload a file…", timeout=30000)
    with pg.expect_file_chooser() as fc: pg.locator("text=Upload a file…").first.click()
    fc.value.set_files("/tmp/corpus/text-13.pdf"); pg.wait_for_selector(".rpage", timeout=60000); pg.wait_for_timeout(2000)
    pg.locator("button[title^='Rotate this page'], button[aria-label^='Rotate this page']").first.click(); pg.wait_for_timeout(1500)
    pg.mouse.click(700, 450); pg.keyboard.press("Control+f"); pg.wait_for_timeout(800); pg.keyboard.type("Line 5:"); pg.keyboard.press("Enter"); pg.wait_for_timeout(2000)
    r = pg.evaluate("""() => { const pg=document.querySelector('.rpage').getBoundingClientRect(); const h=document.querySelector('.rfind-hl.cur');
      if (!h) return null; const q=h.getBoundingClientRect(); return {x:(q.left+q.width/2-pg.left)/pg.width, y:(q.top+q.height/2-pg.top)/pg.height, w:q.width, h:q.height}; }""")
    pg.screenshot(path=f"{OUT}/wt37-{BR}.png")
    check("Find on the turned page has a current hit", r is not None)
    if r:
        check("WT-37 the highlight sits on 'Line 5:' (right side, near the top of the turned page)", r["x"] > 0.7 and r["y"] < 0.4, {k: round(v, 2) for k, v in r.items()})
        check("WT-37 the highlight is turned with the page (taller than wide)", r["h"] > r["w"], {k: round(v, 2) for k, v in r.items()})
    b.close()
