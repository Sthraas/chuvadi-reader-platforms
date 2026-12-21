"""D-223 on the portal (patch 35): pages from two PDFs locked in different ways, put on two desks in Arrange and
combined, ask "Which lock should the new file have?"; Cancel writes nothing; the chosen lock and its permissions
are kept. python3 d223_probe.py <dev base> <out> <engine> <data root>   (fixtures/p35: a.pdf "a-pw", b.pdf "b-pw" no printing)   (Web Test chat; test tooling only)"""
import sys, os, subprocess, time; sys.path.insert(0,"/home/claude/wt-verify/tests/web-e2e")
from pdfs import sign_in_as
from playwright.sync_api import sync_playwright
B, OUT, eng, ROOT = sys.argv[1].rstrip('/'), sys.argv[2], sys.argv[3], sys.argv[4]; P=os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures/p35/")
def check(n, ok, d=""): print(("PASS " if ok else "FAIL ") + f"[{eng}] {n}" + (f" — {d}" if d != "" else ""), flush=True)
with sync_playwright() as p:
    b=getattr(p,eng).launch(); c=b.new_context(viewport={"width":1440,"height":900},accept_downloads=True)
    sign_in_as(c,B,f"d223-{eng}-{int(time.time())%100000}"); pg=c.new_page(); pg.goto(B+"/"); pg.wait_for_selector("nav.leftbar >> text=Upload")
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)[:120]))
    dls=[]; pg.on("download", lambda d: dls.append(d))
    for f,pw in (("a","a-pw"),("b","b-pw")):
        with pg.expect_file_chooser() as fc: pg.click("nav.leftbar >> text=Upload")
        fc.value.set_files(P+f+".pdf"); pg.wait_for_selector("input[type=password]", timeout=30000)
        i=pg.locator("input[type=password]").first; i.fill(pw); i.press("Enter"); pg.wait_for_selector(".rpage", timeout=30000); pg.wait_for_timeout(1500)
    # each file's pages onto its own desk
    for k,(tab) in enumerate(("a.pdf","b.pdf")):
        pg.locator(f"text={tab}").first.click(); pg.wait_for_timeout(1500)
        pg.locator("nav.leftbar >> text=Arrange").click(); pg.wait_for_timeout(2500)
        if k==1: pg.locator("main button[title='Add another desk']").first.click(); pg.wait_for_timeout(1000)
        src=pg.locator("[data-shelf-all]").nth(k); zone=pg.locator("text=Drag pages here").last
        sb=src.bounding_box(); zb=zone.bounding_box(); n=pg.locator("[data-shelf-all]").count()
        pg.mouse.move(sb["x"]+30, sb["y"]+8); pg.mouse.down()
        for t in range(1,16): pg.mouse.move(sb["x"]+30+(zb["x"]+zb["width"]/2-sb["x"]-30)*t/15, sb["y"]+8+(zb["y"]+zb["height"]/2-sb["y"]-8)*t/15); pg.wait_for_timeout(40)
        pg.mouse.up()
        pg.wait_for_timeout(1200)
        print(f"INFO [{eng}] {tab}: shelf thumbs {n}; status:", (pg.inner_text("footer") if pg.locator("footer").count() else "")[-80:])
    pg.screenshot(path=f"{OUT}/d223-desks-{eng}.png")
    def combine():
        pg.locator("button[title='Combine into one']").first.click(); pg.wait_for_timeout(1500)
        if pg.locator("button:text-is('Continue')").count(): pg.locator("button:text-is('Continue')").first.click(); pg.wait_for_timeout(1500)
        pg.wait_for_selector(".choiceq", timeout=10000)
    combine(); q=pg.locator(".choiceq").inner_text()
    print(f"INFO [{eng}] card: {q.replace(chr(10),' | ')[:400]}")
    check("two locks: the person is asked which lock the new file gets", "Which lock should the new file have?" in q and "a.pdf" in q and "b.pdf" in q, q[:120])
    pg.screenshot(path=f"{OUT}/d223-card-{eng}.png")
    import glob
    def newest(): fs=glob.glob(ROOT+"/workers/*/data/users/*/sessions/*/outbox/*/Combined*.pdf"); return max(fs,key=os.path.getmtime) if fs else None
    pre=newest(); pg.locator(".choiceq button:text-is('Cancel')").click(); pg.wait_for_timeout(2500)
    check("Cancel: no card, nothing written", pg.locator(".choiceq").count()==0 and len(dls)==0 and newest()==pre, (len(dls), newest()))
    import glob
    def newest(): fs=glob.glob(ROOT+"/workers/*/data/users/*/sessions/*/outbox/*/Combined*.pdf"); return max(fs,key=os.path.getmtime) if fs else None
    before=newest(); t0=time.time()
    combine(); pg.locator(".choiceq-option", has_text="The lock of b.pdf").click()
    sv=None
    for _ in range(30):
        n=newest()
        if n and n!=before and os.path.getmtime(n)>=t0-1: sv=n; break
        pg.wait_for_timeout(500)
    line=[]
    for _ in range(20):  # the status line can lag the file under load (Firefox, in the queue): watch for it up to 5 s
        line=[l for l in pg.inner_text("body").split("\n") if "Combined" in l][:1]
        if line: break
        pg.wait_for_timeout(250)
    check("picking a lock combines the desks", sv is not None and line, (line, sv))
    if sv:
        req=subprocess.run(["qpdf","--requires-password",sv]).returncode==0
        ob=subprocess.run(["qpdf","--password=b-pw","--check",sv],capture_output=True).returncode==0
        oa=subprocess.run(["qpdf","--password=a-pw","--check",sv],capture_output=True).returncode==0
        enc=subprocess.run(["qpdf","--password=b-pw","--show-encryption",sv],capture_output=True,text=True).stdout
        txt=subprocess.run(["pdftotext","-upw","b-pw",sv,"-"],capture_output=True,text=True).stdout
        check("the new file needs a password; b's opens it, a's doesn't", req and ob and not oa, (req,ob,oa))
        check("and keeps b's permissions (no printing)", "print low resolution: not allowed" in enc, [l for l in enc.split("\n") if "print" in l])
        check("and holds both files' pages", "A page 1" in txt and "B page 2" in txt, txt.split())
    check("no script errors", not errs, errs[:3])
    b.close()
