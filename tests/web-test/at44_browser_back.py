"""WT-38 / AT-44 (H-36): on the phone layout, does the browser's Back close Find first, then go Home?
Usage: python3 at44_browser_back.py <base-url> <chromium|firefox|webkit> <out folder>"""
import sys, time
sys.path.insert(0, "/home/claude/wt-verify/tests/web-e2e")
from pdfs import sign_in_as
from playwright.sync_api import sync_playwright

B, BR, OUT = sys.argv[1], sys.argv[2], sys.argv[3]


def check(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'} [{BR}] {name}" + (f" — {detail}" if not ok else ""))


with sync_playwright() as p:
    b = getattr(p, BR).launch()
    c = b.new_context(viewport={"width": 412, "height": 915}, is_mobile=BR != "firefox", has_touch=True)
    sign_in_as(c, B, f"at44-{BR}-{int(time.time()) % 100000}"); pg = c.new_page()
    pg.goto(B + "/", wait_until="commit"); pg.wait_for_selector("text=Upload a file…", timeout=30000)
    with pg.expect_file_chooser() as fc:
        pg.locator("text=Upload a file…").first.click()
    fc.value.set_files("/tmp/corpus/text-13.pdf"); pg.wait_for_selector(".rpage", timeout=60000); pg.wait_for_timeout(1500)
    pg.get_by_role("button", name="More", exact=False).locator("visible=true").last.click(); pg.wait_for_timeout(700)
    pg.get_by_text("Find", exact=True).locator("visible=true").first.click(); pg.wait_for_timeout(1000)
    find_open = lambda: pg.locator("input[placeholder*='Find' i]:visible").count() > 0
    doc_shown = lambda: pg.locator(".rpage:visible").count() > 0
    check("Find opens", find_open())
    pg.go_back(wait_until="commit"); pg.wait_for_timeout(2500); pg.screenshot(path=f"{OUT}/at44-back1-{BR}.png")
    check("AT-44 browser Back closes Find first and stays in the document", not find_open() and doc_shown(),
          f"find open {find_open()}, document shown {doc_shown()}, url {pg.url}")
    c.close(); b.close()
