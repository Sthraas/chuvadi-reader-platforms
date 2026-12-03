"""W-2 (1c00a328): "Your documents were closed" only when a worker dies — never after a deliberate stop. Sign out and
in again; let an idle session end (short-timer portal) and come back; neither shows the page.
python3 w2_quiet_probe.py <short-timer base> <engine>   (Web Test; tooling only)"""
import sys, time; sys.path.insert(0, "/home/claude/wt-verify/tests/web-e2e")
from pdfs import sign_in_as
from playwright.sync_api import sync_playwright
S, eng = sys.argv[1].rstrip('/'), sys.argv[2]
def check(n, ok, d=""): print(("PASS " if ok else "FAIL ") + f"[{eng}] {n}" + (f" — {d}" if d != "" else ""), flush=True)
def told(pg): return "Your documents were closed" in pg.inner_text("body")
with sync_playwright() as p:
    b = getattr(p, eng).launch(); who = f"w2q-{eng}-{int(time.time()) % 100000}"
    def visit():
        c = b.new_context(viewport={"width": 1440, "height": 900}); sign_in_as(c, S, who); pg = c.new_page(); pg.goto(S + "/", wait_until="commit"); pg.wait_for_timeout(4000); return c, pg
    c, pg = visit()
    with pg.expect_file_chooser() as fc: pg.click("nav.leftbar >> text=Upload")
    fc.value.set_files("/tmp/corpus/text-13.pdf"); pg.wait_for_selector(".rpage", timeout=60000); pg.wait_for_timeout(1000)
    pg.click("button.acct-chip"); pg.click("button.acct-out"); pg.wait_for_url("**/signed-out", timeout=30000); c.close()
    c, pg = visit(); check("signing in again after Sign out: no 'Your documents were closed'", not told(pg) and pg.locator("nav.leftbar").count() > 0, pg.inner_text("body")[:80].replace("\n", " ")); 
    with pg.expect_file_chooser() as fc: pg.click("nav.leftbar >> text=Upload")
    fc.value.set_files("/tmp/corpus/text-13.pdf"); pg.wait_for_selector(".rpage", timeout=60000); c.close()
    time.sleep(70)   # idle 40 s on this portal, plus the worker's idle stop
    c, pg = visit(); check("coming back after the session ended for idleness: no 'Your documents were closed'", not told(pg), pg.inner_text("body")[:120].replace("\n", " ")); c.close(); b.close()
