"""Touch details on the phone layout (a sign-off limit until 3 Dec): the × on a mark's card closes the card and keeps
the mark; a two-finger pinch in Mark zooms the page and draws nothing (Chromium only — sent as raw touch events
through the browser's own protocol). python3 touch_probe.py <dev base> <out>   (Web Test; tooling only)"""
import sys, time; sys.path.insert(0, "/home/claude/wt-verify/tests/web-e2e")
from pdfs import sign_in_as
from playwright.sync_api import sync_playwright
B, OUT = sys.argv[1].rstrip('/'), sys.argv[2]
def check(n, ok, d=""): print(("PASS " if ok else "FAIL ") + f"[chromium-phone] {n}" + (f" — {d}" if d != "" else ""), flush=True)
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={"width": 412, "height": 915}, is_mobile=True, has_touch=True, device_scale_factor=2.6)
    sign_in_as(c, B, f"touch-{int(time.time()) % 100000}"); pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:120]))
    pg.goto(B + "/"); pg.wait_for_selector("text=Upload a file…", timeout=30000)
    with pg.expect_file_chooser() as fc: pg.locator("text=Upload a file…").first.click()
    fc.value.set_files("/tmp/corpus/text-13.pdf"); pg.wait_for_selector(".rpage", timeout=60000); pg.wait_for_timeout(1500)
    pg.get_by_role("button", name="Mark", exact=True).last.click(); pg.wait_for_timeout(1000)
    sub = lambda: pg.locator("header, .m-top").first.inner_text() if pg.locator("header, .m-top").count() else pg.inner_text("body")[:200]
    shapes = lambda: (lambda t: t[t.find("text"):t.find("images")] if "images" in t else t)(pg.inner_text("body")[:400])
    pg.get_by_role("button", name="Box", exact=True).last.click(); pg.wait_for_timeout(400)
    r = pg.locator(".rpage").first.bounding_box()
    pg.mouse.move(r["x"] + 60, r["y"] + 80); pg.mouse.down(); pg.mouse.move(r["x"] + 160, r["y"] + 140, steps=6); pg.mouse.up(); pg.wait_for_timeout(1000)
    before = shapes(); card = pg.locator("text=Rectangle").count()
    check("drawing a box opens its card", card > 0, before)
    x = pg.locator("button[aria-label='Close']:visible, button[title='Close']:visible").last
    x.click(); pg.wait_for_timeout(800)
    check("the card's × closes the card", pg.locator("text=Rectangle:visible").count() == 0)
    check("... and the mark stays (1 shape, unsaved)", "1 shape" in pg.inner_text("body")[:600], shapes())
    pg.screenshot(path=f"{OUT}/touch-after-close.png")
    # pinch: two fingers apart in Mark
    w0 = pg.locator(".rpage").first.bounding_box()["width"]; cdp = c.new_cdp_session(pg)
    cx, cy = r["x"] + r["width"] / 2, r["y"] + 300
    def touch(kind, pts): cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": x_, "y": y_, "id": i} for i, (x_, y_) in enumerate(pts)]})
    touch("touchStart", [(cx - 40, cy), (cx + 40, cy)])
    for k in range(1, 11): touch("touchMove", [(cx - 40 - 10 * k, cy), (cx + 40 + 10 * k, cy)]); pg.wait_for_timeout(30)
    touch("touchEnd", []); pg.wait_for_timeout(1500)
    w1 = pg.locator(".rpage").first.bounding_box()["width"]
    check("a pinch in Mark zooms the page", w1 > w0 * 1.15, (round(w0), round(w1)))
    check("... and draws nothing", "1 shape" in pg.inner_text("body")[:600], shapes())
    pg.screenshot(path=f"{OUT}/touch-after-pinch.png")
    check("no script errors", not errs, errs[:2]); b.close()
