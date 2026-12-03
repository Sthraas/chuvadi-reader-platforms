"""W-2 page's words checked against what happens (W-12): after a worker dies, are the person's uploads really gone
(so "upload your files again" is true)? python3 w2_words_probe.py <dev base> <data root> <out> [engine]   (Web Test; tooling only)"""
import sys, os, time, signal, subprocess; sys.path.insert(0, "/home/claude/wt-verify/tests/web-e2e")
from pdfs import sign_in_as
from playwright.sync_api import sync_playwright
B, ROOT, OUT = sys.argv[1].rstrip('/'), sys.argv[2], sys.argv[3]
ENG = [sys.argv[4] if len(sys.argv) > 4 else 'chromium']
def check(n, ok, d=""): print(("PASS " if ok else "FAIL ") + f"[{ENG[0]}] {n}" + (f" — {d}" if d != "" else ""), flush=True)
W = os.path.join(ROOT, "workers")
def pdfs(): return sorted(os.path.relpath(os.path.join(d, f), W) for d, _, fs in os.walk(W) for f in fs if f.endswith(".pdf"))
with sync_playwright() as p:
    eng = sys.argv[4] if len(sys.argv) > 4 else "chromium"; b = getattr(p, eng).launch(); c = b.new_context(viewport={"width": 1440, "height": 900}); sign_in_as(c, B, f"w2w-{int(time.time()) % 100000}"); pg = c.new_page()
    pg.goto(B + "/"); pg.wait_for_selector("nav.leftbar >> text=Upload")
    with pg.expect_file_chooser() as fc: pg.click("nav.leftbar >> text=Upload")
    fc.value.set_files("/tmp/corpus/text-13.pdf"); pg.wait_for_selector(".rpage", timeout=60000); pg.wait_for_timeout(1000)
    before = pdfs(); pid = None
    for x in subprocess.run("pgrep -f ChuvadiReader.Web.dll", shell=True, capture_output=True, text=True).stdout.split():
        try: env = open(f"/proc/{x}/environ", "rb").read().decode(errors="replace")
        except OSError: continue
        if "Portal__Mode=Worker" in env and ROOT in env: pid = int(x)
    os.kill(pid, signal.SIGKILL); time.sleep(3)   # the page goes to the gateway's page by itself (Blazor's reconnect reloads it)
    body = pg.inner_text("body"); pg.screenshot(path=f"{OUT}/w2-page.png")
    print("INFO page:", body.replace("\n", " | ")[:400])
    check("the page says what happened and offers Start again", "Your documents were closed" in body and "Start again" in body)
    pg.get_by_role("link", name="Start again").or_(pg.get_by_role("button", name="Start again")).first.click(); pg.wait_for_selector("nav.leftbar >> text=Upload", timeout=30000); pg.wait_for_timeout(2000)
    after = pdfs(); recent = pg.locator("text=text-13.pdf").count()
    print("INFO uploads before:", before, "| after Start again:", after, "| text-13.pdf shown on Home:", recent)
    check("the uploads are gone, so 'upload your files again' is true", not after and recent == 0, (after, recent))
    b.close()
