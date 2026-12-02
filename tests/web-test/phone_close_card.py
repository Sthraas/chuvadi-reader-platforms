"""Close card at phone width (a sign-off limit until 3 Dec). Phone layout (412x915, touch): open a PDF, put a mark,
close it from the tabs sheet (tap the name, then × on the file); the card shows, fits the screen, buttons are finger-sized; Cancel keeps
the tab; Discard closes it; Save as… downloads. python3 phone_close_card.py <dev base> <out> <engine>"""
import sys, time; sys.path.insert(0, "/home/claude/wt-verify/tests/web-e2e")
from pdfs import sign_in_as
from playwright.sync_api import sync_playwright
B, OUT, eng = sys.argv[1].rstrip('/'), sys.argv[2], sys.argv[3]
def check(n, ok, d=""): print(("PASS " if ok else "FAIL ") + f"[{eng}-phone] {n}" + (f" — {d}" if d != "" else ""), flush=True)
with sync_playwright() as p:
    b = getattr(p, eng).launch()
    kw = dict(viewport={"width": 412, "height": 915}, is_mobile=True, has_touch=True, device_scale_factor=2.6) if eng != "firefox" else dict(viewport={"width": 412, "height": 915})
    c = b.new_context(accept_downloads=True, **kw); sign_in_as(c, B, f"pcc-{eng}-{int(time.time()) % 100000}"); pg = c.new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:120]))
    dls = []; pg.on("download", lambda d: dls.append(d.suggested_filename))
    pg.goto(B + "/"); pg.wait_for_selector("text=Upload a file…", timeout=30000)
    def open_and_mark():
        if not pg.locator("text=Upload a file…:visible").count(): pg.goto(B + "/"); pg.wait_for_timeout(3000)
        up = pg.locator("text=Upload a file…:visible")
        with pg.expect_file_chooser() as fc: (up.first if up.count() else pg.get_by_role("button", name="Upload").last).click()
        fc.value.set_files("/tmp/corpus/text-13.pdf"); pg.wait_for_selector(".rpage", timeout=60000); pg.wait_for_timeout(1500)
        pg.get_by_role("button", name="Mark", exact=True).last.click(); pg.wait_for_timeout(1000)
        pg.get_by_role("button", name="Box", exact=True).last.click(); pg.wait_for_timeout(400)
        r = pg.locator(".rpage").first.bounding_box()
        pg.mouse.move(r["x"] + 60, r["y"] + 80); pg.mouse.down(); pg.mouse.move(r["x"] + 160, r["y"] + 140, steps=6); pg.mouse.up(); pg.wait_for_timeout(800)
    def close_tab():
        pg.screenshot(path=f"{OUT}/pcc-before-close-{eng}.png")
        # on a phone the arrow is Back (leaves the reader, keeps the file); closing is in the tabs sheet
        x = pg.locator("button[aria-label='Close text-13.pdf']:visible")
        if not x.count(): pg.locator("button[aria-label$='Show tabs']").first.click(); pg.wait_for_timeout(800)
        pg.locator("button[aria-label='Close text-13.pdf']:visible").first.click()
        pg.wait_for_timeout(1500)
    open_and_mark(); close_tab()
    q = pg.locator(".closeq")
    check("closing a changed file on a phone shows the close card", q.count() == 1, q.count())
    if q.count():
        t = q.inner_text(); btns = q.locator("button"); bx = [btns.nth(i).bounding_box() for i in range(btns.count())]; names = [x.strip() for x in btns.all_inner_texts()]
        print(f"INFO [{eng}-phone] card: {t.replace(chr(10), ' | ')[:240]}; buttons {names}")
        cb = q.bounding_box()
        check("the card fits the screen", cb["x"] >= 0 and cb["x"] + cb["width"] <= 412 and cb["y"] >= 0 and cb["y"] + cb["height"] <= 915, cb)
        check("its buttons are finger-sized (≥ 40 px high) and on screen", all(x and x["height"] >= 40 and x["x"] >= 0 and x["x"] + x["width"] <= 412 for x in bx), [(round(x["width"]), round(x["height"])) for x in bx if x])
        pg.screenshot(path=f"{OUT}/close-card-{eng}-phone.png")
        q.locator("button:text-is('Cancel')").click(); pg.wait_for_timeout(1000)
        check("Cancel keeps the file open", pg.locator(".closeq").count() == 0 and pg.locator(".rpage").count() > 0)
        close_tab(); n0 = len(dls); pg.locator(".closeq button").filter(has_text="Save as").first.click(); pg.wait_for_timeout(4000)
        check("Save as… downloads the marked copy and closes the file", len(dls) == n0 + 1 and pg.locator(".rpage").count() == 0, dls)
        open_and_mark(); close_tab(); n0 = len(dls)
        pg.locator(".closeq button:text-is('Discard')").click(); pg.wait_for_timeout(1500)
        check("Discard closes it with nothing downloaded", len(dls) == n0 and pg.locator(".rpage").count() == 0 and pg.locator(".closeq").count() == 0)
    check("no script errors", not errs, errs[:2]); b.close()
