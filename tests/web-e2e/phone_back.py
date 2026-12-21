"""WT-38 (D-249 (a)), AT-44 / H-36 on the portal: on the phone layout the browser's own Back closes what is on top
first. With Find open, Back closes Find and the document stays (its address too); the next Back goes on as the browser
would (out of the document). With nothing open, Back isn't held. Built on Web Test's at44_browser_back.py.

Usage: python3 phone_back.py <portal base> <some.pdf> [--browser chrome|chromium|firefox|webkit]
"""
import sys
import time

from playwright.sync_api import sync_playwright

from pdfs import sign_in_as

base, pdf = sys.argv[1].rstrip("/"), sys.argv[2]
engine = sys.argv[sys.argv.index("--browser") + 1] if "--browser" in sys.argv else "chrome"
results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS" if ok else "FAIL") + ": " + name + (" — " + str(detail) if detail != "" else ""))


def launch(p):
    if engine == "chrome":
        return p.chromium.launch(channel="chrome", args=["--no-sandbox"])
    return getattr(p, engine).launch()


def open_pdf(pg):
    pg.goto(base + "/", wait_until="commit")
    pg.wait_for_selector("text=Upload a file…", timeout=60000)
    with pg.expect_file_chooser() as fc:
        pg.locator("text=Upload a file…").first.click()
    fc.value.set_files(pdf)
    pg.wait_for_selector(".rpage", timeout=60000)
    pg.wait_for_timeout(1500)


with sync_playwright() as p:
    b = launch(p)
    c = b.new_context(viewport={"width": 412, "height": 915}, is_mobile=engine != "firefox", has_touch=True)
    sign_in_as(c, base, "back-%s-%d" % (engine, int(time.time()) % 100000))
    pg = c.new_page()
    find_open = lambda: pg.locator("input[placeholder*='Find' i]:visible").count() > 0
    doc_shown = lambda: pg.locator(".rpage:visible").count() > 0

    open_pdf(pg)
    in_doc = pg.url
    pg.get_by_role("button", name="More", exact=False).locator("visible=true").last.click()
    pg.wait_for_timeout(700)
    pg.get_by_text("Find", exact=True).locator("visible=true").first.click()
    pg.wait_for_timeout(1000)
    check("Find opens on the phone layout", find_open())

    pg.go_back(wait_until="commit")
    pg.wait_for_timeout(2500)
    check("the browser's Back closes Find first, and the document and its address stay",
          not find_open() and doc_shown() and pg.url == in_doc,
          "find open %s, document shown %s, %s" % (find_open(), doc_shown(), pg.url.replace(base, "")))

    pg.go_back(wait_until="commit")
    pg.wait_for_timeout(2500)
    check("the next Back goes on as the browser's Back (out of the document)", not doc_shown() or pg.url != in_doc,
          pg.url.replace(base, ""))

    # With nothing open, Back isn't held (a fresh sign-in, so Home is as a new person sees it).
    c.close()
    c = b.new_context(viewport={"width": 412, "height": 915}, is_mobile=engine != "firefox", has_touch=True)
    sign_in_as(c, base, "back2-%s-%d" % (engine, int(time.time()) % 100000))
    pg = c.new_page()
    doc_shown = lambda: pg.locator(".rpage:visible").count() > 0
    open_pdf(pg)
    in_doc = pg.url
    pg.go_back(wait_until="commit")
    pg.wait_for_timeout(2500)
    check("with nothing open, the browser's Back is not held", pg.url != in_doc or not doc_shown(), pg.url.replace(base, ""))
    c.close()
    b.close()

sys.exit(0 if all(results) else 1)
