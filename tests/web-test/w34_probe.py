"""W-3 and W-4 (D-202 section 6) on the portal, end to end.
W-3: a person whose worker dies three times in a minute gets "The reader is taking a short break" (503, Retry-After)
     on the next start, and recovers after it; another person is not affected.
W-4: a file that stopped the person's engine twice is refused when uploaded again, under another name too, with
     "This file stopped the portal's reader twice…"; another person can still open it.
Engines and workers are ended with SIGKILL from outside (test tooling).
Usage: python3 w34_probe.py <base-url> <data root> <publish dir> <out folder> <deep pdf>"""
import sys, os, time, signal, shutil, subprocess
sys.path.insert(0, "/home/claude/wt-verify/tests/web-e2e")
from pdfs import sign_in_as, sign_out
from playwright.sync_api import sync_playwright

B, ROOT, PUB, OUT, DEEP = sys.argv[1].rstrip("/"), sys.argv[2], sys.argv[3].rstrip("/"), sys.argv[4], sys.argv[5]
W = os.path.join(ROOT, "workers")
def check(n, ok, d=""): print(f"{'PASS' if ok else 'FAIL'} [chromium] {n}" + (f" — {d}" if not ok else ""), flush=True)
def ws(): return set(os.listdir(W)) if os.path.isdir(W) else set()
def pids(pattern): return [int(x) for x in subprocess.run(["pgrep", "-f", pattern], capture_output=True, text=True).stdout.split()]
def worker(folder):
    for x in pids("ChuvadiReader.Web.dll"):
        try:
            env = open(f"/proc/{x}/environ", "rb").read().decode(errors="replace"); cmd = open(f"/proc/{x}/cmdline", "rb").read().decode(errors="replace")
        except OSError: continue
        if "Portal__Mode=Worker" in env and folder in env + cmd: return x
def children(pid):
    out = subprocess.run(["ps", "-eo", "pid,ppid,args"], capture_output=True, text=True).stdout.splitlines()[1:]
    return [int(l.split()[0]) for l in out if int(l.split()[1]) == pid and PUB + "/ChuvadiReader.Engine" in l]
def upload(pg, path):
    pg.goto(B + "/", wait_until="commit"); pg.wait_for_selector("input[type=file]", state="attached", timeout=60000); pg.wait_for_timeout(800)
    pg.set_input_files("input[type=file]", path)

with sync_playwright() as p:
    b = p.chromium.launch()
    # ---------- W-3 ----------
    w0 = ws(); ca = b.new_context(viewport={"width": 1440, "height": 900}); sign_in_as(ca, B, "w3-a"); pa = ca.new_page()
    upload(pa, "/tmp/corpus/text-13.pdf"); pa.wait_for_selector(".rpage", timeout=60000)
    mine = (ws() - w0).pop()
    def start_again():
        btn = pa.locator("button:has-text('Start again'), a:has-text('Start again')")
        if btn.count(): btn.first.click()
    deaths = []
    for i in range(4):  # 3 in a minute -> the next start waits 5 s; the 4th -> 20 s
        for _ in range(40):
            if worker(mine): break
            time.sleep(0.5)
        os.kill(worker(mine), signal.SIGKILL); deaths.append(time.time()); time.sleep(1.0)
        pa.goto(B + "/", wait_until="commit"); pa.wait_for_timeout(1500)
        told = "Your documents were closed" in pa.inner_text("body")
        if i < 3:
            if i == 2: pa.wait_for_timeout(6000)  # let the 5 s wait pass
            start_again(); pa.wait_for_timeout(2500)
    check("W-2 still comes first: after the death the person is told their documents were closed", told)
    resp = ca.request.get(B + "/", max_redirects=0); start_again(); pa.wait_for_timeout(1500)
    body = pa.inner_text("body"); pa.screenshot(path=f"{OUT}/w3-break.png")
    check("W-3 four deaths in a minute: Start again gives 'The reader is taking a short break' with how long",
          "taking a short break" in body, body[:200].replace("\n", " | "))
    import re as _re
    check("WT-41 (D-260): break page says 'ready in N seconds; this page tries again by itself' and shows no clock time",
          bool(_re.search(r"ready in \d+ seconds; this page tries again by itself", body)) and "UTC" not in body
          and not _re.search(r"\d{1,2}:\d{2}:\d{2}", body), body[:300].replace("\n", " | "))
    check("... answered 503 with Retry-After", resp.status == 503 and "retry-after" in {k.lower() for k in resp.headers}, (resp.status, resp.headers.get("retry-after")))
    print(f"INFO break page: {body[:220]!r}", flush=True)
    cb = b.new_context(viewport={"width": 1440, "height": 900}); sign_in_as(cb, B, "w3-b"); pb = cb.new_page()
    upload(pb, "/tmp/corpus/text-3.pdf"); ok_b = True
    try: pb.wait_for_selector(".rpage", timeout=60000)
    except Exception: ok_b = False
    check("... another person is not affected (opens a document meanwhile)", ok_b and "short break" not in pb.inner_text("body"))
    back = None
    for _ in range(45):  # the page refreshes itself when the wait is over
        pa.wait_for_timeout(2000)
        if "short break" not in pa.inner_text("body") and worker(mine): back = time.time() - deaths[-1]; break
    check("... and the person is back by themselves after the wait, no click (about 20 s after the last death)", back is not None and 15 <= back <= 60, back and round(back))
    sign_out(ca, B); sign_out(cb, B)
    # ---------- W-4 ----------
    w0 = ws(); cc = b.new_context(viewport={"width": 1440, "height": 900}); sign_in_as(cc, B, "w4-c"); pc = cc.new_page()
    errs = []; pc.on("pageerror", lambda e: errs.append(str(e)[:100]))
    upload(pc, "/tmp/corpus/text-3.pdf"); pc.wait_for_selector(".rpage", timeout=60000)
    mine = (ws() - w0).pop(); wc = worker(mine); kills = 0
    for i in range(2):
        before = set(children(wc)); upload(pc, DEEP); t0 = time.time()
        while time.time() - t0 < 40:  # kill it mid-read: its memory climbs past 300 MB while it reads the deep file
            busy = [x for x in children(wc) if int(open(f"/proc/{x}/statm").read().split()[1]) * 4096 > 300 * 2**20]
            if busy: [os.kill(x, signal.SIGKILL) for x in busy]; kills += 1; break
            time.sleep(0.05)
        pc.wait_for_timeout(6000)
    print(f"INFO engine kills while the deep file opened: {kills}; page says: {[l for l in pc.inner_text('body').splitlines() if 'stop' in l.lower() or 'reader' in l.lower()][:3]}", flush=True)
    renamed = os.path.join(OUT, "renamed-copy.pdf"); shutil.copy(DEEP, renamed)
    upload(pc, renamed); pc.wait_for_timeout(8000); body = pc.inner_text("body"); pc.screenshot(path=f"{OUT}/w4-refused.png")
    check("W-4 after two stops the same file under another name is refused, saying why",
          "stopped the portal's reader twice" in body, [l for l in body.splitlines() if "stop" in l.lower() or "open" in l.lower()][:4])
    check("... and C's session goes on (not the W-2 page or signed out)", "Your documents were closed" not in body and "/signed-out" not in pc.url)
    cd = b.new_context(viewport={"width": 1440, "height": 900}); sign_in_as(cd, B, "w4-d"); pd = cd.new_page()
    upload(pd, renamed); pd.wait_for_timeout(8000); body_d = pd.inner_text("body")
    check("W-4 another person can still open that file", "stopped the portal's reader twice" not in body_d and pd.locator(".rpage").count() > 0, body_d[:150].replace("\n", " | "))
    check("no script errors on C's page", not errs, errs[:2])
    sign_out(cc, B); sign_out(cd, B); b.close()
