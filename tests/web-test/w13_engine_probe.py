"""W-13 (D-247 (a)) on the portal: the engine runs beside the portal, one per person, started with the first document;
a crafted file (B-42, a form-field tree 25,000 levels deep) ends only that person's engine, not their worker or anyone
else's session; engines go when their person's session ends.
Usage: python3 w13_engine_probe.py <base-url> <publish dir> <out folder> [depth]"""
import sys, time, subprocess, os
sys.path.insert(0, "/home/claude/wt-verify/tests/web-e2e")
from pdfs import sign_in_as, sign_out
from playwright.sync_api import sync_playwright

B, PUB, OUT = sys.argv[1], sys.argv[2].rstrip("/"), sys.argv[3]
DEPTH = int(sys.argv[4]) if len(sys.argv) > 4 else 25000
def check(n, ok, d=""): print(f"{'PASS' if ok else 'FAIL'} [chromium] {n}" + (f" — {d}" if not ok else ""), flush=True)
def engines():
    out = subprocess.run(["ps", "-eo", "pid,rss,args"], capture_output=True, text=True).stdout.splitlines()
    return [(int(l.split()[0]), int(l.split()[1]) // 1024) for l in out if (PUB + "/ChuvadiReader.Engine") in l]


def deep_pdf(path, depth):  # the same file as the Foundation's EngineMemoryTests.DeepFieldTree
    objs = ["<< /Type /Catalog /Pages 2 0 R /AcroForm << /Fields [5 0 R] >> >>", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << >> /Annots [{5 + depth - 1} 0 R] >>",
            "<< /Length 17 >>\nstream\n0 0 m 100 100 l S\nendstream"]
    for i in range(depth):
        me = 5 + i; parent = f" /Parent {me - 1} 0 R" if i else ""
        objs.append(f"<< /T (f{i}) /Kids [{me + 1} 0 R]{parent} >>" if i < depth - 1 else
                    f"<< /T (leaf) /FT /Tx /V (x) /Type /Annot /Subtype /Widget /Rect [72 700 300 720] /P 3 0 R{parent} >>")
    pdf = "%PDF-1.7\n"; offs = []
    for i, o in enumerate(objs):
        offs.append(len(pdf)); pdf += f"{i + 1} 0 obj\n{o}\nendobj\n"
    x = len(pdf); pdf += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n" + "".join(f"{o:010d} 00000 n \n" for o in offs)
    pdf += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{x}\n%%EOF\n"
    open(path, "w").write(pdf)


def open_file(pg, path):
    pg.goto(B + "/", wait_until="commit"); pg.wait_for_selector("text=Upload a file…", timeout=30000)
    with pg.expect_file_chooser() as fc: pg.locator("text=Upload a file…").first.click()
    fc.value.set_files(path)


deep = f"{OUT}/deep-{DEPTH}.pdf"; deep_pdf(deep, DEPTH)
with sync_playwright() as p:
    b = p.chromium.launch()
    before = {pid for pid, _ in engines()}
    ca = b.new_context(viewport={"width": 1440, "height": 900}); sign_in_as(ca, B, "w13-a"); pa = ca.new_page()
    open_file(pa, "/tmp/corpus/text-13.pdf"); pa.wait_for_selector(".rpage", timeout=60000); pa.wait_for_timeout(2000)
    a_eng = {pid for pid, _ in engines()} - before
    check("W-13 the first document starts an engine for its person", len(a_eng) == 1, f"new engines {a_eng}")
    cb = b.new_context(viewport={"width": 1440, "height": 900}); sign_in_as(cb, B, "w13-b"); pb = cb.new_page()
    errs = []; pb.on("pageerror", lambda e: errs.append(str(e)[:100]))
    open_file(pb, "/tmp/corpus/text-3.pdf"); pb.wait_for_selector(".rpage", timeout=60000); pb.wait_for_timeout(2000)
    b_eng = {pid for pid, _ in engines()} - before - a_eng
    check("... and another person gets an engine of their own", len(b_eng) == 1, f"new engines {b_eng}")
    t0 = time.time(); peak = 0
    with pb.expect_file_chooser() as fc: pb.locator("button[aria-label^='Upload'], button[title^='Upload']").first.click()
    fc.value.set_files(deep)
    for _ in range(60):  # watch B's engine for up to a minute
        pb.wait_for_timeout(1000); live = dict(engines())
        if b_eng and next(iter(b_eng)) in live: peak = max(peak, live[next(iter(b_eng))])
        else: break
    gone = not (b_eng & {pid for pid, _ in engines()})
    body = pb.inner_text("body"); pb.screenshot(path=f"{OUT}/w13-deep-b.png")
    print(f"INFO deep file: B's engine {'ended' if gone else 'still running'} after {time.time() - t0:.0f} s, peak {peak} MB; "
          f"page says: {[l for l in body.splitlines() if any(w in l.lower() for w in ('stopped', 'couldn', 'closed', 'engine', 'try again'))][:3]}")
    check("B-42 the crafted file does not take B's session down (B's tab still works, not the signed-out or W-2 page)",
          "/signed-out" not in pb.url and "Your documents were closed" not in body and pb.locator(".rpage").count() > 0, pb.url)
    pb.mouse.click(700, 450); pb.keyboard.press("4"); pb.wait_for_timeout(8000)  # Protect: the signature check walks the field tree (step 55's stack overflow)
    sig_ok = "/signed-out" not in pb.url and "Your documents were closed" not in pb.inner_text("body"); pb.screenshot(path=f"{OUT}/w13-deep-protect.png")
    check("B-42 the signature check on the crafted file doesn't end B's session (the walk runs in the engine)", sig_ok, pb.url)
    print(f"INFO after Protect: B's engine {'running' if b_eng & {pid for pid, _ in engines()} else 'ended'}; engines now {dict(engines())}")
    t1 = time.time()
    while time.time() - t1 < 150 and (b_eng & {pid for pid, _ in engines()}): pb.wait_for_timeout(5000)
    check("the crafted file's engine ends on its own once unused, giving its memory back (within 150 s)", not (b_eng & {pid for pid, _ in engines()}), f"{time.time() - t1:.0f} s")
    pa.mouse.click(700, 450); pa.keyboard.press("End"); pa.wait_for_timeout(4000)  # engines stop when unused and start again on demand
    a_body = pa.inner_text("body"); pa.screenshot(path=f"{OUT}/w13-a-after.png")
    check("... and A is untouched: A's document still shows and draws (an engine starts again on demand)", pa.locator(".rpage").count() > 0 and "Your documents were closed" not in a_body, (pa.url, a_body[:200].replace(chr(10), " | ")))
    check("no script errors on B's page", not errs, errs[:2])
    pa.wait_for_timeout(1000); mine = {pid for pid, _ in engines()} - before
    sign_out(ca, B); sign_out(cb, B); pa.wait_for_timeout(8000)
    left = mine & {pid for pid, _ in engines()}
    check("W-13 both engines go when their people sign out", not left, f"still running {left}")
    b.close()
