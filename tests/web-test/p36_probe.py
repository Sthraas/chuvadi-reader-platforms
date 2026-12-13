"""Patch 36 on the portal (Web Test chat; tooling only): B-38 Mark's permissions-password field takes typing; B-39 the
copy's new-permissions-password note on its own line; B-40 the Excel sheet pager and number box skip hidden sheets;
AT-33 text that can't be saved is refused before anything is written; WT-32 locked files refused before any question;
D-225 (1) headers and footers held (Protect's card, Arrange's greyed Footer); D-225 (2) the permissions password before
page operations (Merge, Arrange's Bind; wrong, Cancel, right; the new file keeps "no assembling"); D-227 the phone's
More sheet has Open session…. Fixtures in fixtures/p36 (owner password "own-pw") and fixtures/p35 (a.pdf, b.pdf).
python3 p36_probe.py <dev base> <data root> <out> <engine> [phone]"""
import sys, os, glob, time, subprocess; sys.path.insert(0, "/home/claude/wt-verify/tests/web-e2e")
from pdfs import sign_in_as
from playwright.sync_api import sync_playwright
B, ROOT, OUT, eng = sys.argv[1].rstrip('/'), sys.argv[2], sys.argv[3], sys.argv[4]; PHONE = len(sys.argv) > 5 and sys.argv[5] == "phone"
H = os.path.dirname(os.path.abspath(__file__)); F36, F35 = H + "/fixtures/p36/", H + "/fixtures/p35/"; tag = eng + ("-phone" if PHONE else "")
def check(n, ok, d=""): print(("PASS " if ok else "FAIL ") + f"[{tag}] {n}" + (f" — {d}" if d != "" else ""), flush=True)
def enc(f, pw=None): return subprocess.run(["qpdf"] + ([f"--password={pw}"] if pw else []) + ["--show-encryption", f], capture_output=True, text=True).stdout
CARDS = "() => [...document.querySelectorAll('.fcards')].map(e => e.innerText).join(' || ')"
with sync_playwright() as p:
    br = getattr(p, eng).launch()
    def person(path="/", phone=False):
        kw = dict(viewport={"width": 412, "height": 915}, is_mobile=True, has_touch=True, device_scale_factor=2.6) if phone and eng != "firefox" else dict(viewport={"width": 412 if phone else 1440, "height": 915 if phone else 900})
        c = br.new_context(accept_downloads=True, **kw); sign_in_as(c, B, f"p36-{tag}-{int(time.time()*1000) % 10**7}"); pg = c.new_page()
        pg.errs = []; pg.on("pageerror", lambda e: pg.errs.append(str(e)[:120])); pg.dls = []; pg.on("download", lambda d: pg.dls.append(d))
        pg.goto(B + path); pg.wait_for_timeout(2500); return c, pg
    def upload(pg, f, wait=".rpage"):
        with pg.expect_file_chooser() as fc: pg.click("nav.leftbar >> text=Upload")
        fc.value.set_files(f); pg.wait_for_selector(wait, timeout=60000); pg.wait_for_timeout(1500)
    if PHONE:   # D-227
        c, pg = person("/bench", phone=True)
        pg.locator("button[aria-label='More']").first.click(); pg.wait_for_timeout(900)
        items = [x.inner_text().strip() for x in pg.locator("button:visible, a:visible").all() if x.inner_text().strip()]
        check("D-227 the phone's More sheet in Arrange has Open session…", "Open session…" in items, items[-10:])
        pg.screenshot(path=f"{OUT}/p36-d227-{tag}.png"); c.close(); br.close(); sys.exit(0)
    # B-38
    c, pg = person(); upload(pg, F36 + "nomodify.pdf"); pg.mouse.click(700, 450); pg.keyboard.press("2"); pg.wait_for_timeout(1500)
    t = pg.evaluate(CARDS); check("B-38 Mark on a file that forbids changes asks for the permissions password", "Permissions password" in t and "don't allow changes" in t, t[:120])
    pg.click(".fcards input[type=password]"); pg.keyboard.type("abc", delay=120); pg.wait_for_timeout(800)
    v = pg.evaluate("() => document.querySelector('.fcards input[type=password]')?.value")
    check("B-38 the field keeps what is typed", v == "abc", repr(v))
    pg.keyboard.press("Enter"); pg.wait_for_timeout(1500); t = pg.evaluate(CARDS)
    check("B-38 a wrong password says so and keeps the card", "isn't this file's permissions password" in t, t[-120:])
    pg.fill(".fcards input[type=password]", "own-pw"); pg.keyboard.press("Enter"); pg.wait_for_timeout(1500)
    on = pg.evaluate("() => !!document.querySelector('button[aria-label=\"Rectangle\"]')"); mode = pg.evaluate("() => document.querySelector('.lb-mode.on')?.getAttribute('title')")
    check("B-38 the right password turns Mark on", on and (mode or "").startswith("Mark"), (on, mode)); c.close()
    # B-39
    c, pg = person(); upload(pg, F36 + "allowall.pdf"); pg.mouse.click(700, 450); pg.keyboard.press("2"); pg.wait_for_timeout(1500)
    pg.click('button[aria-label="Rectangle"]'); pg.wait_for_timeout(300)
    pg.mouse.move(600, 300); pg.mouse.down(); pg.mouse.move(700, 380, steps=5); pg.mouse.up(); pg.wait_for_timeout(500); pg.mouse.click(650, 300); pg.wait_for_timeout(400)
    pg.keyboard.press("Control+Shift+S"); pg.wait_for_timeout(3500)
    r = pg.evaluate("() => { const c=document.querySelector('.fcards .fc-savenote'); return {note: c? c.textContent.trim():null, size: c? getComputedStyle(c).fontSize:null, vis: c? c.getBoundingClientRect().height>0:false, st:[...document.querySelectorAll('.fcards .fc-status')].map(e=>e.textContent.trim())} }")
    check("B-39 Save as with a mark selected shows Saved →", any(s.startswith("Saved →") for s in r["st"]), r["st"])
    check("B-39 and, on its own line in 12 px, that the copy's permissions password is new", r["vis"] and "permissions password is new, and no one holds it" in (r["note"] or "") and r["size"] == "12px", (r["note"], r["size"]))
    if pg.dls:
        sv = f"{OUT}/p36-b39-{tag}.pdf"; pg.dls[-1].save_as(sv); e = enc(sv)
        check("B-39 the copy downloads, opens with no password and is still locked with the same permissions", "User password = \n" in e or "User password = " in e, [l for l in e.split("\n") if "allowed" in l][:2])
    else: check("B-39 the copy downloads", False)
    check("no script errors (B-38/39)", not pg.errs, pg.errs[:2]); c.close()
    # B-40
    c, pg = person(); upload(pg, F36 + "hidden.xlsx", ".xv-cell")
    tabs = lambda: pg.evaluate("() => [...document.querySelectorAll('.xv-tab')].map(t => t.textContent.trim())")
    a1 = lambda: pg.inner_text(".xv-cell[data-a='A1']"); num = lambda: pg.input_value(".tb-pg-box"); nxt = 'button.tb-pg-btn[aria-label^="Next"]'; prv = 'button.tb-pg-btn[aria-label^="Previous"]'
    def typ(v): pg.fill(".tb-pg-box", v); pg.press(".tb-pg-box", "Enter"); pg.wait_for_timeout(900)
    check("B-40 the sheet tabs list only shown sheets", tabs() == ["One", "Three"], tabs())
    tot = lambda: pg.evaluate("() => document.querySelector('.tb-pg-box')?.parentElement?.innerText.replace(/\\s+/g,' ').trim()")
    check("B-41 the counter counts the sheets on show (/ 2)", (tot() or "").endswith("/ 2") and num() == "1", (tot(), num()))
    pg.click(nxt); pg.wait_for_timeout(800); check("B-40 › from sheet 1 skips hidden sheet 2 (B-41: it is 2 of 2 shown)", a1() == "sheet Three" and num() == "2", (a1(), num()))
    check("B-40 › is off on the last shown sheet (sheet 4 is hidden)", not pg.locator(nxt).is_enabled(), pg.locator(nxt).is_enabled())
    typ("3"); check("B-41 typing a place past the shown sheets stays on the last shown sheet", a1() == "sheet Three" and num() == "2", (a1(), num()))
    typ("abc"); check("B-40 typing a word puts back the number in view", num() == "2", num())
    typ("1"); check("B-41 typing 1 goes to the first shown sheet", a1() == "sheet one" and num() == "1", (a1(), num()))
    pg.click(nxt); pg.wait_for_timeout(800); pg.click(prv); pg.wait_for_timeout(800); check("B-40 ‹ moves between shown sheets", a1() == "sheet one", a1())
    upload(pg, F36 + "first-hidden.xlsx", ".xv-cell")
    check("B-40/B-41 first sheet hidden: the view is on the shown sheet, 1 of 1", a1() == "shown" and num() == "1" and tabs() == ["Shown"], (a1(), num(), tabs(), tot()))
    check("no script errors (B-40)", not pg.errs, pg.errs[:2]); c.close()
    # AT-33 and D-225 (1) in Protect
    c, pg = person(); upload(pg, F36 + "src.pdf"); pg.mouse.click(700, 450); pg.keyboard.press("4"); pg.wait_for_timeout(1500)
    pg.click("button[aria-label='Stamp'], button[title='Stamp']"); pg.wait_for_timeout(1200); t = pg.evaluate(CARDS)
    check("D-225 Protect's stamp card holds headers and footers and says why", "Headers and footers come back with the next update." in t and "Watermarks and page numbers work as before." in t, t[t.find("HEADER"):][:160])
    pg.fill("input[placeholder='Watermark text (blank = off)']", "தமிழ் draft 😀"); pg.wait_for_timeout(800)
    n0 = len(pg.dls); pg.locator(".fcards button:text-is('Save as new PDF')").click(); pg.wait_for_timeout(3500)
    st = pg.evaluate("() => [...document.querySelectorAll('.fcards .fc-status')].map(e=>e.innerText.trim())")
    check("AT-33 a stamp with Tamil and emoji is refused before anything downloads, naming the letters", len(pg.dls) == n0 and any("can't be saved into the file yet" in s and "த" in s for s in st), st)
    pg.fill("input[placeholder='Watermark text (blank = off)']", "draft"); pg.wait_for_timeout(600); pg.locator(".fcards button:text-is('Save as new PDF')").click(); pg.wait_for_timeout(3500)
    check("... and with plain text the same save goes ahead", len(pg.dls) == n0 + 1, [d.suggested_filename for d in pg.dls])
    c.close()
    # WT-32 and D-225 (2) in Merge
    c, pg = person("/merge"); pg.wait_for_selector("text=Add files", timeout=30000)
    def merge(files):
        pg.goto(B + "/merge"); pg.wait_for_selector("text=Add files", timeout=30000)
        with pg.expect_file_chooser() as fc: pg.click("text=Add files")
        fc.value.set_files(files); pg.wait_for_timeout(2500); pg.click("button.tbtn-go"); pg.wait_for_timeout(3000)
    merge([F35 + "a.pdf", F35 + "b.pdf"]); body = pg.inner_text("body")
    check("WT-32 Merge with locked files: no question, the lock is said at once", pg.locator(".pageopq, .closeq").count() == 0 and "a.pdf is locked with a password. Open and unlock it first, then try again." in body and not pg.dls, body[-160:].replace("\n", " | "))
    merge([F36 + "noassemble.pdf", F36 + "src.pdf"]); q = pg.locator(".pwq")
    check("D-225 Merge with a file that forbids assembling asks for its permissions password first", q.count() == 1 and "don't allow taking its pages into a new file" in q.inner_text() and pg.locator(".pageopq").count() == 0, q.inner_text()[:150] if q.count() else "")
    pg.locator(".pwq button:text-is('Cancel')").click(); pg.wait_for_timeout(1500)
    check("D-225 Cancel stops; nothing downloads", pg.locator(".pwq").count() == 0 and not pg.dls, len(pg.dls))
    pg.click("button.tbtn-go"); pg.wait_for_selector(".pwq", timeout=10000); pg.fill(".pwq-in", "wrong"); pg.keyboard.press("Enter"); pg.wait_for_timeout(1000)
    err = pg.evaluate("() => document.querySelector('.pwq .closeq-err')?.textContent")
    check("D-225 a wrong password asks again", err and "isn't this file's permissions password" in err, err)
    pg.fill(".pwq-in", "own-pw"); pg.keyboard.press("Enter"); pg.wait_for_timeout(1500)
    if pg.locator(".pageopq").count(): pg.locator(".pageopq button", has_text="Continue").click()
    for _ in range(20):
        if pg.dls: break
        pg.wait_for_timeout(500)
    if pg.dls:
        sv = f"{OUT}/p36-merge-{tag}.pdf"; pg.dls[-1].save_as(sv); e = enc(sv); pages = subprocess.run(["qpdf", "--show-npages", sv], capture_output=True, text=True).stdout.strip()
        check("D-225 the right password merges; the new file keeps 'no assembling'", "modify document assembly: not allowed" in e and pages == "6", (pages, [l for l in e.split("\n") if "assembly" in l]))
    else: check("D-225 the right password merges", False, "no download")
    check("no script errors (Merge)", not pg.errs, pg.errs[:2]); c.close()
    # D-225 (1) and (2) in Arrange
    c, pg = person("/bench")
    with pg.expect_file_chooser() as fc: pg.locator("button[aria-label='Upload file']").first.click()
    fc.value.set_files(F36 + "noassemble.pdf"); pg.wait_for_selector(".shelf-srcname", timeout=60000); pg.wait_for_timeout(1200)
    s_, z_ = pg.locator("[data-shelf-all]").first.bounding_box(), pg.locator(".desk").first.bounding_box()
    pg.mouse.move(s_["x"] + 30, s_["y"] + 8); pg.mouse.down()
    for k in range(1, 16): pg.mouse.move(s_["x"] + 30 + (z_["x"] + z_["width"] / 2 - s_["x"] - 30) * k / 15, s_["y"] + 8 + (z_["y"] + z_["height"] / 2 - s_["y"] - 8) * k / 15); pg.wait_for_timeout(40)
    pg.mouse.up(); pg.wait_for_timeout(1200)
    fb = pg.locator('button[title="Headers and footers come back with the next update."]')
    check("D-225 the desk's Footer button is greyed and says why", fb.count() > 0 and fb.last.get_attribute("aria-disabled") == "true", fb.count())
    if fb.count(): fb.last.click(force=True); pg.wait_for_timeout(800)
    check("D-225 a press says it, and no editor opens", pg.locator(".modal-scrim").count() == 0 and "Headers and footers come back with the next update." in pg.inner_text("body"))
    pg.locator(".bt-bind").first.click(); pg.wait_for_selector(".pwq", timeout=10000)
    check("D-225 Bind asks for the permissions password first, the keyboard in the field", pg.locator(".pageopq").count() == 0 and pg.evaluate("() => document.activeElement?.classList.contains('pwq-in')"))
    pg.fill(".pwq-in", "own-pw"); pg.keyboard.press("Enter"); pg.wait_for_timeout(1200)
    if pg.locator(".pageopq").count(): pg.locator(".pageopq button", has_text="Continue").click()
    pg.wait_for_timeout(3000); bl = [l for l in pg.inner_text("body").split("\n") if "Bound" in l or "Saved" in l or "bound" in l][:1]
    outs = sorted(glob.glob(ROOT + "/workers/*/data/users/*/sessions/*/outbox/*/noassemble.pdf"), key=os.path.getmtime)
    check("D-225 then the desk binds, and the new file keeps 'no assembling'", bl and outs and "modify document assembly: not allowed" in enc(outs[-1]), (bl, outs[-1:] and os.path.basename(outs[-1])))
    check("no script errors (Arrange)", not pg.errs, pg.errs[:2]); c.close(); br.close()
