"""WT-35: the portal's Settings must not show desktop-only settings.
Usage: python3 wt35_probe.py <base-url> <chromium|firefox|webkit> [phone]"""
import sys
sys.path.insert(0, "/home/claude/wt-verify/tests/web-e2e")
from pdfs import sign_in_as
from playwright.sync_api import sync_playwright

B, BR = sys.argv[1], sys.argv[2]
PHONE = len(sys.argv) > 3 and sys.argv[3] == "phone"
tag = f"{BR}{' phone' if PHONE else ''}"
GONE = ["Kiosk", "self-service station", "Exit PIN", "Allowed folder", "Account & roles", "Hospital ID",
        "smart-card", "Smart card", "audit trail", "Autosave", "autosave", "Crash recovery", "crash recovery"]
PAGES = ("Appearance", "Reading", "Saving & files", "Library & folders", "Account", "Language", "Accessibility", "Shortcuts", "About")


def check(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'} [{tag}] {name}" + (f" — {detail}" if not ok else ""))


def open_settings(pg):
    pg.goto(B + "/settings", wait_until="commit"); pg.wait_for_selector("text=Appearance", timeout=30000); pg.wait_for_timeout(1200)


with sync_playwright() as p:
    b = getattr(p, BR).launch()
    c = b.new_context(viewport={"width": 390, "height": 844} if PHONE else {"width": 1440, "height": 900},
                      has_touch=PHONE, is_mobile=PHONE and BR != "firefox")
    sign_in_as(c, B, f"wt35-{BR}{'-ph' if PHONE else ''}")
    pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    open_settings(pg); body = pg.inner_text("body")
    check("Settings lists no Kiosk and no Account & roles", "Kiosk" not in body and "Account & roles" not in body,
          [w for w in ("Kiosk", "Account & roles") if w in body])
    seen = {}
    for name in PAGES:
        if PHONE:
            open_settings(pg)  # the phone shows the list, then one page at a time
        loc = pg.get_by_text(name, exact=True).locator("visible=true")
        if not loc.count():
            check(f"page '{name}' is listed", False, "missing"); continue
        loc.first.click(); pg.wait_for_timeout(900)
        seen[name] = pg.inner_text("body")
        hits = [w for w in GONE if w in seen[name]]
        check(f"'{name}' shows no desktop-only setting", not hits, hits)
    acc = seen.get("Account", "")
    check("Account says it is signed in with Sangam and offers Sign out", "signed in with Sangam" in acc and "Sign out" in acc)
    check("no script errors", not errs, errs[:2])
    c.close(); b.close()
