"""D-206 (WT-30) re-test on the portal, independent of Web's arrange_signout.py. Sign out with Arrange's desks
changed: the card must not promise to keep them; Save session… downloads a session file; a new sign-in has no
desks; that file opened again (Session… › Open session…) brings back the same desks with the same pages — pages
from an uploaded PDF included; what the file carries; Discard signs out with nothing downloaded; Cancel keeps all.
Desktop and phone. python3 d206_probe.py <dev base> <out> <engine> [phone]   (Web Test chat; tooling only)"""
import sys, os, json, re, time; sys.path.insert(0, "/home/claude/wt-verify/tests/web-e2e")
from pdfs import sign_in_as
from playwright.sync_api import sync_playwright
B, OUT, eng = sys.argv[1].rstrip('/'), sys.argv[2], sys.argv[3]; PHONE = len(sys.argv) > 4 and sys.argv[4] == "phone"
PDF = "/tmp/corpus/text-13.pdf"; tag = f"{eng}{'-phone' if PHONE else ''}"
def check(n, ok, d=""): print(("PASS " if ok else "FAIL ") + f"[{tag}] {n}" + (f" — {d}" if d != "" else ""), flush=True)
DESKS = """() => [...document.querySelectorAll('.desk')].map(d => [...d.querySelectorAll('[data-bench-id]')].map(p => (p.getAttribute('title')||'') + '|' + (p.innerText||'').trim().replace(/\\s+/g,' ')))"""
with sync_playwright() as p:
    br = getattr(p, eng).launch()
    def ctx(who):
        kw = dict(viewport={"width": 412, "height": 915}, is_mobile=True, has_touch=True, device_scale_factor=2.6) if PHONE and eng != "firefox" else dict(viewport={"width": 412 if PHONE else 1440, "height": 915 if PHONE else 900})
        c = br.new_context(accept_downloads=True, **kw); sign_in_as(c, B, who); pg = c.new_page()
        pg.errs = []; pg.on("pageerror", lambda e: pg.errs.append(str(e)[:120]) if "WebSocket" not in str(e) and "interrupted" not in str(e) else None)
        pg.goto(B + "/bench"); pg.wait_for_timeout(2500); return c, pg
    def open_menu(pg):
        if PHONE:
            pg.locator("button[aria-label='More']").first.click(); pg.wait_for_timeout(700)
            pg.locator("button:visible:has-text('Sign out'), a:visible:has-text('Sign out')").first.click(); return
        pg.click("button.acct-chip"); pg.click("button.acct-out")
    if PHONE:   # the phone: one desk with a blank page; the card, Cancel, Save session… and Discard
        who = f"d206-{tag}-{int(time.time()) % 100000}"; c, pg = ctx(who)
        def blank(): pg.locator("button[aria-label='More actions']").first.click(); pg.wait_for_timeout(600); pg.locator("button:visible:has-text('Blank page')").first.click(); pg.wait_for_timeout(1000)
        blank(); before = pg.evaluate(DESKS)
        open_menu(pg); pg.wait_for_selector(".closeq", timeout=15000); q = pg.locator(".closeq").first; text = q.inner_text(); btns = [t.strip() for t in q.locator("button").all_inner_texts()]
        print(f"INFO [{tag}] card: {text.replace(chr(10), ' | ')[:300]}")
        check("phone: the card no longer promises to keep the desks", "keeps your desks" not in text and "go when you sign out" in text, text[:120])
        check("phone: Save session…, Discard, Cancel", btns == ["Save session…", "Discard", "Cancel"], btns)
        bx = [q.locator("button").nth(i).bounding_box() for i in range(len(btns))]
        check("phone: the buttons fit the screen and are finger-sized", all(x and x["x"] >= 0 and x["x"] + x["width"] <= 412 and x["height"] >= 40 for x in bx), [(round(x["x"]), round(x["width"]), round(x["height"])) for x in bx if x])
        pg.screenshot(path=f"{OUT}/d206-card-{tag}.png")
        q.locator("button:text-is('Cancel')").click(); pg.wait_for_timeout(1200)
        check("phone: Cancel keeps the person signed in and the desk", "/signed-out" not in pg.url and pg.evaluate(DESKS) == before, pg.url)
        with pg.expect_download(timeout=60000) as dl:
            open_menu(pg); pg.wait_for_selector(".closeq", timeout=15000); pg.locator(".closeq button:text-is('Save session…')").click()
        try: pg.wait_for_url("**/signed-out", timeout=30000); out = True
        except Exception: out = False
        check("phone: Save session… downloads, then signs out", out and dl.value.suggested_filename.endswith(".json"), (dl.value.suggested_filename, pg.url)); c.close()
        c, pg = ctx(who); blank(); dls = []; pg.on("download", lambda d: dls.append(d.suggested_filename))
        open_menu(pg); pg.wait_for_selector(".closeq", timeout=15000); pg.locator(".closeq button:text-is('Discard')").click()
        try: pg.wait_for_url("**/signed-out", timeout=30000); out = True
        except Exception: out = False
        check("phone: Discard signs out with nothing downloaded", out and not dls, (pg.url, dls))
        check("phone: no page errors", not pg.errs, pg.errs[:2]); c.close(); br.close(); sys.exit(0)
    who = f"d206-{tag}-{int(time.time()) % 100000}"
    c, pg = ctx(who)
    # two desks: one with pages of an uploaded PDF (1, 3, 5), one with a blank page
    with pg.expect_file_chooser() as fc: pg.locator("button[aria-label='Upload file'], button.shelf-add").first.click()
    fc.value.set_files(PDF); pg.wait_for_selector(".shelf-srcname", timeout=60000); pg.wait_for_timeout(1500)
    pg.locator("input[placeholder^='Pages']").first.fill("1,3,5"); pg.locator("button[aria-label='Apply range']").first.click(); pg.wait_for_timeout(800)
    src = pg.locator("[data-shelf-all]").first; zone = pg.locator(".desk").first
    sb, zb = src.bounding_box(), zone.bounding_box()
    pg.mouse.move(sb["x"] + 30, sb["y"] + 8); pg.mouse.down()
    for t in range(1, 16): pg.mouse.move(sb["x"] + 30 + (zb["x"] + zb["width"] / 2 - sb["x"] - 30) * t / 15, sb["y"] + 8 + (zb["y"] + zb["height"] / 2 - sb["y"] - 8) * t / 15); pg.wait_for_timeout(40)
    pg.mouse.up(); pg.wait_for_timeout(1200)
    pg.locator("main button[title='Add another desk']").first.click(); pg.wait_for_timeout(800)
    pg.locator(".desk").last.locator("button[title='Add blank page']").click(); pg.wait_for_timeout(1000)
    before = pg.evaluate(DESKS); status = re.findall(r"Arrange · [^\n|]*", pg.inner_text("body"))
    print(f"INFO [{tag}] desks before: {before} {status}")
    # Cancel
    open_menu(pg); pg.wait_for_selector(".closeq", timeout=15000); q = pg.locator(".closeq").first; text = q.inner_text()
    btns = [t.strip() for t in q.locator("button").all_inner_texts()]
    print(f"INFO [{tag}] card: {text.replace(chr(10), ' | ')[:400]}")
    check("the card no longer promises to keep the desks", "keeps your desks" not in text and "next time the app starts" not in text and ("go when you sign out" in text or "sign out" in text.lower()), text[:160])
    check("... and offers Save session…, Discard, Cancel", btns == ["Save session…", "Discard", "Cancel"], btns)
    pg.screenshot(path=f"{OUT}/d206-card-{tag}.png")
    q.locator("button:text-is('Cancel')").click(); pg.wait_for_timeout(1200)
    check("Cancel: still signed in, the same desks", "/signed-out" not in pg.url and pg.evaluate(DESKS) == before, pg.url)
    # Save session…
    with pg.expect_download(timeout=60000) as dl:
        open_menu(pg); pg.wait_for_selector(".closeq", timeout=15000); pg.locator(".closeq button:text-is('Save session…')").click()
    sv = f"{OUT}/d206-{tag}-{dl.value.suggested_filename}"; dl.value.save_as(sv); raw = open(sv, encoding="utf-8").read()
    try: pg.wait_for_url("**/signed-out", timeout=30000); out = True
    except Exception: out = False
    check("Save session… downloads a session file, then signs out", out and raw.strip().startswith("{"), (dl.value.suggested_filename, len(raw), pg.url))
    paths = sorted(set(re.findall(r'"Path"\s*:\s*"([^"]+)"', raw)))
    server = [x for x in paths if "/workers/" in x or "/sessions/" in x or x.startswith("/dev/shm")]
    check("the session file carries no server folder paths", not server and "/dev/shm" not in raw and "/workers/" not in raw, server[:2])
    check("D-230 sources are named, not pathed (only '#n/name')", all(__import__('re').fullmatch(r'#\d+/[^/]+', x) for x in paths), paths[:3])
    check("no page errors before sign-out", not pg.errs, pg.errs[:2]); c.close()
    # a new sign-in: no desks; open the session file
    c, pg = ctx(who)
    n_after = pg.evaluate(DESKS)
    check("signing in again: the desks are gone", sum(len(d) for d in n_after) == 0, n_after)
    pg.locator("button[aria-label='Session…']").first.click(); pg.wait_for_timeout(600)
    with pg.expect_file_chooser() as fc: pg.locator(".bench-sessionpop .pop-item:has-text('Open session')").click()
    fc.value.set_files(sv); pg.wait_for_timeout(5000)
    after = pg.evaluate(DESKS); msg = [l for l in pg.inner_text("body").split("\n") if "ession" in l or "kipped" in l or "not found" in l][:4]
    print(f"INFO [{tag}] after reopening: {after}; {msg}")
    check("the file opened again brings back the same number of desks", len(after) == len(before), (len(before), len(after)))
    body = pg.inner_text("body")
    check("D-230 before the PDF is uploaded again, the skip line names the file to upload again", "text-13.pdf" in body and ("upload" in " ".join(msg).lower() or "again" in " ".join(msg).lower()), msg)
    pg.screenshot(path=f"{OUT}/d206-reopened-{tag}.png")
    # re-upload the source, then open the file again: do the PDF's pages come back?
    with pg.expect_file_chooser() as fc: pg.locator("button[aria-label='Upload file'], button.shelf-add").first.click()
    fc.value.set_files(PDF); pg.wait_for_timeout(4000)
    pg.locator("button[aria-label='Session…']").first.click(); pg.wait_for_timeout(600)
    with pg.expect_file_chooser() as fc: pg.locator(".bench-sessionpop .pop-item:has-text('Open session')").click()
    fc.value.set_files(sv); pg.wait_for_timeout(5000)
    after2 = pg.evaluate(DESKS)
    print(f"INFO [{tag}] after re-uploading text-13.pdf and reopening: {after2}")
    check("D-230 with the PDF uploaded again, the file brings back the same desks with the same pages", after2 == before, (before, after2))
    # Discard
    dls = []; pg.on("download", lambda d: dls.append(d.suggested_filename))
    if not pg.evaluate(DESKS) or not any(pg.evaluate(DESKS)): pg.locator("button[title='Add blank page']").first.click(); pg.wait_for_timeout(800)
    open_menu(pg); pg.wait_for_selector(".closeq", timeout=15000); pg.locator(".closeq button:text-is('Discard')").click()
    try: pg.wait_for_url("**/signed-out", timeout=30000); out = True
    except Exception: out = False
    check("Discard signs out with nothing downloaded", out and not dls, (pg.url, dls))
    c.close(); br.close()
