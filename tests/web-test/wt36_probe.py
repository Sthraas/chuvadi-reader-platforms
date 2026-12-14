"""WT-36 / W-10 (b), D-247: on the portal, appearance settings are kept in the person's own browser, nothing on the server,
and the Settings footer says "Saved in this browser".
Usage: python3 wt36_probe.py <base-url> <data root> <chromium|firefox|webkit>"""
import sys, time, glob
sys.path.insert(0, "/home/claude/wt-verify/tests/web-e2e")
from pdfs import sign_out
from playwright.sync_api import sync_playwright

B, ROOT, BR = sys.argv[1], sys.argv[2], sys.argv[3]
def check(n, ok, d=""): print(f"{'PASS' if ok else 'FAIL'} [{BR}] {n}" + (f" — {d}" if not ok else ""))
theme = lambda pg: pg.evaluate("() => document.documentElement.dataset.theme")

with sync_playwright() as p:
    b = getattr(p, BR).launch()
    who = f"wt36-{BR}-{int(time.time() * 1000) % 100000000}"
    c = b.new_context(); c.add_cookies([{"name": "chvd-dev-user", "value": who, "url": B}]); pg = c.new_page()
    pg.goto(B + "/settings", wait_until="commit"); pg.wait_for_selector("text=Appearance", timeout=30000); pg.wait_for_timeout(1500)
    start = theme(pg)
    body = pg.inner_text("body")
    # D-247 said "Saved in this browser"; patch 46 (D-253) words it "Appearance is saved in this browser"
    check("D-247/D-253 the Settings footer says appearance is saved in this browser", "saved in this browser" in body.lower() and "Changes save automatically" not in body,
          [l for l in body.splitlines() if "browser" in l.lower() or "save" in l.lower()][:3])
    pg.get_by_text("Night paper", exact=True).first.click(); pg.wait_for_timeout(1200)
    check("Night paper turns the page dark", theme(pg) == "dark", (start, theme(pg)))
    NAME = "அருண் Tester"  # D-251: the greeting name is kept in the browser with appearance (a Tamil name, as Web's test)
    pg.get_by_text("Language", exact=True).first.click(); pg.wait_for_timeout(800)
    pg.fill("input[aria-label='Preferred name']", NAME); pg.wait_for_timeout(1200)
    ls = pg.evaluate("() => Object.fromEntries(Object.keys(localStorage).map(k => [k, localStorage.getItem(k)]))")
    check("D-247 the choice is kept in this browser's storage", any("dark" in str(v).lower() for v in ls.values()), ls)
    check("D-251 the name is kept in this browser's storage too", any(NAME in str(v) for v in ls.values()), ls)
    on_server = [f for f in glob.glob(ROOT + "/**/*", recursive=True) if who in f or f.endswith((".json", ".prefs"))]
    hits = []
    for f in on_server:
        try:
            if "dark" in open(f, errors="ignore").read() and "theme" in open(f, errors="ignore").read(): hits.append(f)
        except (IsADirectoryError, PermissionError):
            pass
    check("D-247 nothing about it is written on the server", not hits, hits[:3])
    pg.reload(wait_until="commit"); pg.wait_for_selector("text=Appearance", timeout=30000); pg.wait_for_timeout(1500)
    check("a reload keeps Night paper", theme(pg) == "dark", theme(pg))
    sign_out(c, B); pg.wait_for_timeout(1000)
    c.add_cookies([{"name": "chvd-dev-user", "value": who, "url": B}])
    pg.goto(B + "/settings", wait_until="commit"); pg.wait_for_selector("text=Appearance", timeout=30000); pg.wait_for_timeout(1500)
    check("WT-36 sign out and in again in the same browser: still Night paper", theme(pg) == "dark", theme(pg))
    pg.goto(B + "/", wait_until="commit"); pg.wait_for_timeout(3000)
    check("D-251 the greeting name is kept after sign-out and sign-in in the same browser", NAME in pg.inner_text("body"), pg.inner_text("body")[:120].replace(chr(10), " | "))
    c2 = b.new_context(); c2.add_cookies([{"name": "chvd-dev-user", "value": who, "url": B}]); p2 = c2.new_page()
    p2.goto(B + "/settings", wait_until="commit"); p2.wait_for_selector("text=Appearance", timeout=30000); p2.wait_for_timeout(1500)
    check("D-247 the same person in another browser starts with the default (nothing came from the server)", theme(p2) == start, (start, theme(p2)))
    p2.goto(B + "/", wait_until="commit"); p2.wait_for_timeout(3000)
    check("D-251 ... and without the name (it was never on the server)", NAME not in p2.inner_text("body"), p2.inner_text("body")[:120].replace(chr(10), " | "))
    sign_out(c, B); b.close()
