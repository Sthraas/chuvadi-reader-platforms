"""W-2 (1c00a328) timing: kill a person's worker, wait D seconds doing nothing, then reload. Is the person told
("Your documents were closed")? python3 w2_timing_probe.py <dev base> <data root> <engine> <delays…>   (Web Test; tooling only)"""
import sys, os, time, signal, subprocess; sys.path.insert(0, "/home/claude/wt-verify/tests/web-e2e")
from pdfs import sign_in_as
from playwright.sync_api import sync_playwright
B, ROOT, eng = sys.argv[1].rstrip('/'), sys.argv[2], sys.argv[3]; DELAYS = [float(x) for x in sys.argv[4:]]
W = os.path.join(ROOT, "workers")
def ws(): return set(os.listdir(W)) if os.path.isdir(W) else set()
def worker(folder):
    for x in subprocess.run("pgrep -f ChuvadiReader.Web.dll", shell=True, capture_output=True, text=True).stdout.split():
        try: env = open(f"/proc/{x}/environ", "rb").read().decode(errors="replace")
        except OSError: continue
        try: cmd = open(f"/proc/{x}/cmdline", "rb").read().decode(errors="replace")
        except OSError: continue
        if "Portal__Mode=Worker" in env and folder in env + cmd: return int(x)
with sync_playwright() as p:
    b = getattr(p, eng).launch()
    for d in DELAYS:
        c = b.new_context(viewport={"width": 1440, "height": 900}); sign_in_as(c, B, f"w2t-{eng}-{int(time.time()*1000) % 10**7}"); pg = c.new_page()
        seen = []; pg.on("framenavigated", lambda f: seen.append(f.url) if f == pg.main_frame else None)
        w0 = ws(); pg.goto(B + "/"); pg.wait_for_selector("nav.leftbar >> text=Upload")
        with pg.expect_file_chooser() as fc: pg.click("nav.leftbar >> text=Upload")
        fc.value.set_files("/tmp/corpus/text-13.pdf"); pg.wait_for_selector(".rpage", timeout=60000); pg.wait_for_timeout(800)
        mine = (ws() - w0).pop(); n0 = len(seen); os.kill(worker(mine), signal.SIGKILL); time.sleep(d)
        mid = pg.inner_text("body")[:200].replace("\n", " | "); navs = len(seen) - n0
        told_before = "Your documents were closed" in pg.inner_text("body")
        pg.reload(); pg.wait_for_timeout(3500); body = pg.inner_text("body")
        told = "Your documents were closed" in body
        print(f"{'PASS' if told or told_before else 'FAIL'} [{eng}] wait {d:>4} s: told before reload {told_before}, after reload {told}; the page navigated by itself {navs}× during the wait; before reload: {mid[:90]!r}; after: {body[:70].replace(chr(10), ' | ')!r}", flush=True)
        c.close()
    b.close()
