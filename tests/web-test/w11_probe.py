"""W-11 (D-247): a portal session ends after 30 min idle or 8 h, whichever comes first. The idle end is covered by
Web's expiry.py on the short-limit portal; this checks the absolute cap ends a session that is still busy.
Run it on a portal started with a short cap and a long idle limit, e.g.
  PUB=/tmp/pubNN /tmp/start-portal.sh 6099 Gateway Sangam__AbsoluteSessionLifetime=00:01:30 Portal__IdleTimeout=00:10:00 \
      Portal__ExpiryWarning=00:00:20 Portal__ExpiryCheckInterval=00:00:02
Usage: python3 w11_probe.py <base-url> <cap seconds> <out folder> [--defaults <publish dir>]
--defaults also checks the published appsettings.json says 30 min idle and 8 h."""
import sys, time, json
sys.path.insert(0, "/home/claude/wt-verify/tests/web-e2e")
from pdfs import sign_in_as
from playwright.sync_api import sync_playwright

B, CAP, OUT = sys.argv[1], int(sys.argv[2]), sys.argv[3]
def check(n, ok, d=""): print(f"{'PASS' if ok else 'FAIL'} [chromium] {n}" + (f" — {d}" if not ok else ""))

if "--defaults" in sys.argv:
    cfg = json.load(open(sys.argv[sys.argv.index("--defaults") + 1] + "/appsettings.json"))
    idle, cap = cfg.get("Portal", {}).get("IdleTimeout"), cfg.get("Sangam", {}).get("AbsoluteSessionLifetime")
    check("W-11 the shipped settings: 30 min idle and an 8 h cap", idle == "00:30:00" and cap == "08:00:00", (idle, cap))

with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={"width": 1440, "height": 900}); sign_in_as(c, B, "w11"); pg = c.new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:100]))
    t0 = time.time()
    pg.goto(B + "/"); pg.wait_for_selector("text=Upload a file…", timeout=30000)
    with pg.expect_file_chooser() as fc: pg.locator("text=Upload a file…").first.click()
    fc.value.set_files("/tmp/corpus/text-13.pdf"); pg.wait_for_selector(".rpage", timeout=60000)
    warned, still_here, ended_at = None, 0, None
    while time.time() - t0 < CAP + 90:
        if "/signed-out" in pg.url: ended_at = time.time() - t0; break
        try:
            pg.mouse.click(700, 450); pg.keyboard.press("PageDown")  # stay busy: the idle limit must not be what ends it
            if pg.locator(".chvd-expiry").count():
                warned = warned or pg.locator(".chvd-expiry").first.inner_text().replace("\n", " | ")[:200]
                btn = pg.locator(".chvd-expiry button:has-text('still here')")
                if btn.count(): btn.first.click(); still_here += 1
        except Exception:  # noqa: BLE001 - the page may be leaving
            pass
        pg.wait_for_timeout(3000)
    pg.screenshot(path=f"{OUT}/w11-end.png")
    check("W-11 a busy session ends at the cap, not before", ended_at is not None and CAP - 5 <= ended_at <= CAP + 45,
          f"ended at {ended_at and round(ended_at)} s, cap {CAP} s")
    check("... it is told first (a warning shows before the end)", warned is not None, warned)
    print(f"INFO warning text: {warned}; 'still here' pressed {still_here} times")
    check("no page errors", not errs, errs[:2]); b.close()
