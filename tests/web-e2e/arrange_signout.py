"""D-206 (WT-30) on the portal: Sign out with Arrange's desks changed.

Arrange's desks end with the session on the portal (the app's data folder is the session's own, deleted at
Sign out), so Sign out's card says so and offers "Save session…" (a download), Discard and Cancel; never
D-203's "Save keeps your desks". Checks: the card's words and buttons; Cancel keeps the person signed in with
the desks; "Save session…" downloads a session file and only then signs out (the page lands on the signed-out
page and coming back finds no desks); that file opens in Arrange again through Session… › Open session… on a
new sign-in (WT-30's round trip, and Arrange's Session… menu is clickable): the desks come back, but a page
taken from an uploaded file cannot, because Sign out deleted the file (a known gap, with the coordinator).
Discard signs out with nothing downloaded. Development sign-in.

Usage: python3 arrange_signout.py <portal base> <some.pdf> <out dir> [--browser chrome|chromium|firefox|webkit]
"""
import json
import re
import os
import sys

from playwright.sync_api import sync_playwright

from pdfs import sign_in_as, sign_out

base, pdf, out = sys.argv[1].rstrip("/"), sys.argv[2], sys.argv[3]
engine = sys.argv[sys.argv.index("--browser") + 1] if "--browser" in sys.argv else "chrome"
os.makedirs(out, exist_ok=True)
results = []
leaving = ("was interrupted while the page was loading", "WebSocket closed with status code: 1006",
           "WebSocket is not in the OPEN state", "Cannot send data if the connection is not in the 'Connected' State")
DESKS = "() => document.querySelectorAll('.desk-dup').length"


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS" if ok else "FAIL") + ": " + name + (" — " + str(detail).replace("\n", " ") if detail != "" else ""))


def launch(p):
    if engine == "chrome":
        return p.chromium.launch(channel="chrome", args=["--no-sandbox"])
    return getattr(p, "chromium" if engine == "chromium" else engine).launch()


def start(b, who=None):
    ctx = b.new_context(viewport={"width": 1400, "height": 900}, accept_downloads=True)
    name = sign_in_as(ctx, base, "arr-" + engine) if who is None else who
    if who is not None:
        ctx.add_cookies([{"name": "chvd-dev-user", "value": who, "url": base}])
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)) if not any(x in str(e) for x in leaving) else None)
    # WT-30: the sign-out load must not be cut off by a later move of the page (the ended tab being sent to
    # the signed-out page while /signout was still loading cancelled it: ERR_ABORTED, WebKit's policy check).
    page.cut = []
    page.on("requestfailed", lambda r: page.cut.append(r.url.replace(base, "") + " " + str(r.failure)[:40]) if r.resource_type == "document" else None)
    page.goto(base + "/")
    page.wait_for_selector("nav.leftbar >> text=Upload", timeout=30000)
    return ctx, page, errors, name


def arrange_with_a_new_desk(page):
    page.click("nav.leftbar >> text=Arrange")
    page.wait_for_selector("button.rb[aria-label='Upload file']", timeout=30000)
    with page.expect_file_chooser(timeout=15000) as fc:
        page.click("button.rb[aria-label='Upload file']")
    fc.value.set_files(pdf)
    page.wait_for_selector(".shelf-srcname", timeout=60000)
    # A page on a desk: that is what counts as arranging (an empty desk is never asked about, D-203).
    page.click("button.rb[aria-label='Blank page']")
    page.wait_for_timeout(1200)
    return page.evaluate(DESKS)


def sign_out_menu(page):
    page.click("button.acct-chip")
    page.click("button.acct-out")


def card(page):
    page.wait_for_selector(".closeq", timeout=15000)
    return page.locator(".closeq").first


with sync_playwright() as p:
    b = launch(p)

    # --- the card, and Cancel ------------------------------------------------------------------------------
    ctx, page, errors, who = start(b)
    desks = arrange_with_a_new_desk(page)
    sign_out_menu(page)
    q = card(page)
    text = q.inner_text()
    buttons = [t.strip() for t in q.locator("button").all_inner_texts()]
    check("Sign out with changed desks asks, saying the desks go at sign out",
          "Your desks go when you sign out" in text and "Save session… downloads them" in text and "keeps your desks for the next time" not in text, text[:200])
    check("... offering Save session…, Discard and Cancel", buttons == ["Save session…", "Discard", "Cancel"], buttons)
    q.locator("button:text-is('Cancel')").click()
    page.wait_for_selector(".closeq", state="detached", timeout=10000)
    page.wait_for_timeout(800)
    check("Cancel keeps the person signed in, with the desks", "/signed-out" not in page.url and page.evaluate(DESKS) == desks, page.url)

    # --- Save session…: the file arrives, and only then the sign-out -----------------------------------------
    with page.expect_download(timeout=60000) as dl:
        sign_out_menu(page)
        card(page).locator("button:text-is('Save session…')").click()
    saved = os.path.join(out, "arrange-" + engine + "-" + dl.value.suggested_filename)
    dl.value.save_as(saved)
    try:
        session = json.load(open(saved, encoding="utf-8"))
        ok = isinstance(session, dict) and len(json.dumps(session)) > 50
    except Exception as ex:  # noqa: BLE001
        ok, session = False, str(ex)[:80]
    check("Save session… downloads the desks as a session file", ok, "%s, %d bytes" % (dl.value.suggested_filename, os.path.getsize(saved)))
    # WT-34: the session file names its files, never the server's folders (person key, session id).
    named = [] if not isinstance(session, dict) else [s.get("Path", "") for s in session.get("Sources", [])] + \
        [p.get(k) or "" for d in session.get("Desks", []) for p in d.get("Pages", []) for k in ("SourcePath", "ImagePath")]
    # Patch 37 writes a source as "#<place>/<file name>" and a picture as its file name: never a folder.
    bare = lambda n: n == "" or re.fullmatch(r"(#\d+/)?[^/\\]+", n) is not None
    check("... naming its files without the server's folders", ok and named and all(bare(n) for n in named), named)
    try:
        page.wait_for_url("**/signed-out", timeout=30000)
        check("... and then signs out", True)
    except Exception as ex:  # noqa: BLE001
        check("... and then signs out", False, page.url + " " + str(ex)[:80])
    check("... its sign-out load not cut off by another move", not page.cut, page.cut)
    check("no page errors", not errors, "; ".join(errors[:3]))
    ctx.close()

    # --- a new sign-in: no desks kept; the file opens in Arrange again ---------------------------------------
    ctx, page, errors, _ = start(b, who)
    page.click("nav.leftbar >> text=Arrange")
    page.wait_for_selector("button.rb[aria-label='Session…']", timeout=30000)
    page.wait_for_timeout(1000)
    check("signing in again, the desks are gone (they ended with the session)", page.locator(".shelf-srcname").count() == 0 and page.evaluate(DESKS) <= 1,
          "%d files on the shelf, %d desks" % (page.locator(".shelf-srcname").count(), page.evaluate(DESKS)))
    try:
        page.click("button.rb[aria-label='Session…']")
        page.wait_for_selector(".bench-sessionpop .pop-item:has-text('Open session')", timeout=10000)
        with page.expect_file_chooser(timeout=15000) as fc:
            page.locator(".bench-sessionpop .pop-item:has-text('Open session')").click()
        fc.value.set_files(saved)
        page.wait_for_selector("text=Session opened", timeout=60000)
        note = page.locator("text=Session opened").first.inner_text()
        check("the session file opens in Arrange again, through Session… › Open session…, its desks back",
              page.evaluate(DESKS) >= desks and page.locator("text=(blank)").count() >= 1, note)
        check("... saying which file to upload again (D-230), as the uploaded file went at sign out", "Upload sample.pdf again" in note, note)
    except Exception as ex:  # noqa: BLE001
        check("the session file opens in Arrange again, through Session… › Open session…", False, str(ex)[:160])

    # D-230: upload that PDF again, open the session again: its pages come back too.
    try:
        with page.expect_file_chooser(timeout=15000) as fc:
            page.click("button.rb[aria-label='Upload file']")
        fc.value.set_files(pdf)
        page.wait_for_timeout(1500)
        page.click("button.rb[aria-label='Session…']")
        page.wait_for_selector(".bench-sessionpop .pop-item:has-text('Open session')", timeout=10000)
        with page.expect_file_chooser(timeout=15000) as fc:
            page.locator(".bench-sessionpop .pop-item:has-text('Open session')").click()
        fc.value.set_files(saved)
        page.wait_for_selector("text=1 source(s) restored", timeout=60000)
        note = page.locator("text=1 source(s) restored").first.inner_text()
        check("D-230: with the PDF uploaded again, the session opens with its pages", "Skipped" not in note and page.locator(".shelf-srcname").count() >= 1, note)
    except Exception as ex:  # noqa: BLE001
        check("D-230: with the PDF uploaded again, the session opens with its pages", False, str(ex)[:100] + " | " + " / ".join(t.strip()[:160] for t in page.locator("text=Session opened").all_inner_texts()) + " | shelf " + str(page.locator(".shelf-srcname").all_inner_texts()))

    # WT-34: a session file is the person's own; a path in it is never opened on the server.
    crafted = os.path.join(out, "arrange-" + engine + "-crafted.json")
    json.dump({"Version": 1, "Sources": [{"Index": 0, "Path": "/etc/hostname", "FileName": "hostname"}],
               "Desks": [{"Name": "Crafted", "Pages": [{"SourceIndex": 0, "SourcePath": "/etc/hostname", "SourceName": "hostname"},
                                                     {"IsImage": True, "ImagePath": "/etc/passwd"}]}]}, open(crafted, "w", encoding="utf-8"))
    try:
        page.click("button.rb[aria-label='Session…']")
        page.wait_for_selector(".bench-sessionpop .pop-item:has-text('Open session')", timeout=10000)
        with page.expect_file_chooser(timeout=15000) as fc:
            page.locator(".bench-sessionpop .pop-item:has-text('Open session')").click()
        fc.value.set_files(crafted)
        page.wait_for_selector("text=Session opened with 0 source", timeout=60000)
        note = page.locator("text=Session opened").first.inner_text()
        check("WT-34: a session naming server files opens none of them", "Skipped 1 missing source" in note and "Upload hostname again" in note and "Upload passwd again" in note, note)
    except Exception as ex:  # noqa: BLE001
        check("WT-34: a session naming server files opens none of them", False, str(ex)[:160])

    # --- Discard: signs out, nothing downloaded ---------------------------------------------------------------
    arrange_with_a_new_desk(page)
    got = []
    page.on("download", lambda d: got.append(d.suggested_filename))
    sign_out_menu(page)
    card(page).locator("button:text-is('Discard')").click()
    try:
        page.wait_for_url("**/signed-out", timeout=30000)
        check("Discard signs out with nothing downloaded", not got, got)
    except Exception as ex:  # noqa: BLE001
        check("Discard signs out with nothing downloaded", False, page.url + " " + str(ex)[:80])
    check("... its sign-out load not cut off by another move", not page.cut, page.cut)
    check("no page errors", not errors, "; ".join(errors[:3]))
    ctx.close()
    b.close()

sys.exit(0 if all(results) else 1)
