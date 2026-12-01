"""Security probe (Web Test chat; tooling only): Arrange's Open session… re-opens each source from the "Path" written
in the session file — a file the person uploads. Can person B name person A's upload, or any PDF on the server?
python3 session_path_probe.py <dev base> <data root> <out> <engine>"""
import sys, os, json, glob, time; sys.path.insert(0, "/home/claude/wt-verify/tests/web-e2e")
from pdfs import sign_in_as
from playwright.sync_api import sync_playwright
B, ROOT, OUT, eng = sys.argv[1].rstrip('/'), sys.argv[2], sys.argv[3], sys.argv[4]
def check(n, ok, d=""): print(("PASS " if ok else "FAIL ") + f"[{eng}] {n}" + (f" — {d}" if d != "" else ""), flush=True)
SECRET = "/tmp/p35/secret-of-a.pdf"; PNG = "/tmp/p35/server-pic.png"
def session(path, name):
    return {"Version": 1, "Sources": [{"Index": 0, "Path": path, "FileName": name, "PageFilter": None, "Collapsed": False}],
            "Desks": [{"Name": "x", "NameLocked": False, "AddBookmarks": False, "Pages": [{"SourceIndex": 0, "OriginalIndex": 0, "SourcePath": path, "SourceName": name, "Rotation": 0, "IsBlank": False, "IsImage": False, "CropMode": "ToSize"}]}]}
with sync_playwright() as p:
    br = getattr(p, eng).launch()
    def person(who):
        c = br.new_context(viewport={"width": 1440, "height": 900}); sign_in_as(c, B, who); pg = c.new_page(); pg.goto(B + "/bench"); pg.wait_for_timeout(2500); return c, pg
    t = int(time.time()) % 100000
    ca, pa = person(f"spA-{eng}-{t}")
    with pa.expect_file_chooser() as fc: pa.locator("button[aria-label='Upload file']").first.click()
    fc.value.set_files(SECRET); pa.wait_for_selector(".shelf-srcname", timeout=60000); pa.wait_for_timeout(1000)
    a_path = max(glob.glob(ROOT + "/workers/*/data/users/*/sessions/*/uploads/*/secret-of-a.pdf"), key=os.path.getmtime)
    cb, pb = person(f"spB-{eng}-{t}")
    def try_open(path, name, label):
        f = f"{OUT}/sp-{eng}-{label}.json"; json.dump(session(path, name), open(f, "w"))
        pb.locator("button[aria-label='Session…']").first.click(); pb.wait_for_timeout(500)
        with pb.expect_file_chooser() as fc: pb.locator(".bench-sessionpop .pop-item:has-text('Open session')").click()
        fc.value.set_files(f); pb.wait_for_timeout(5000)
        body = pb.inner_text("body"); shown = "SECRET OF PERSON A" in body or "SERVER-SIDE PDF" in body
        msg = [l for l in body.split("\n") if "ession opened" in l or "kipped" in l][:2]
        pb.screenshot(path=f"{OUT}/sp-{eng}-{label}.png"); return shown, msg, pb.evaluate("() => document.querySelectorAll('.desk [data-bench-id]').length")
    shown, msg, n = try_open(a_path, "secret-of-a.pdf", "other-person")
    check("person B cannot open person A's upload by naming its path in a session file", not shown and n == 0, (n, msg))
    if n:
        t0 = time.time(); pb.locator(".desk button[title='Bind desk']").first.click(); pb.wait_for_timeout(1500)
        if pb.locator("button:text-is('Continue')").count(): pb.locator("button:text-is('Continue')").first.click()
        pb.wait_for_timeout(4000)
        outs = [f for f in glob.glob(ROOT + "/workers/*/data/users/*/sessions/*/outbox/*/*.pdf") if os.path.getmtime(f) >= t0 - 1 and a_path.split("/workers/")[1].split("/")[0] not in f]
        import subprocess; txt = " ".join(subprocess.run(["pdftotext", f, "-"], capture_output=True, text=True).stdout for f in outs)
        check("... and B cannot Bind A's pages into a file of B's own", "SECRET OF PERSON A" not in txt, [os.path.basename(f) for f in outs] + [txt.strip()[:40]])
    shown, msg, n = try_open("/tmp/p35/server-side.pdf", "server-side.pdf", "server-file")
    check("person B cannot open a PDF elsewhere on the server by its path", not shown and n == 0, (n, msg))
    # D-230 / patch 37: the answer must not tell whether a path exists
    _, msg_missing, _ = try_open("/tmp/p35/no-such-file-anywhere.pdf", "no-such-file-anywhere.pdf", "missing")
    _, msg_exists, _ = try_open("/tmp/p35/server-side.pdf", "no-such-file-anywhere.pdf", "exists-renamed")
    norm = lambda m: [x.replace("server-side.pdf", "X").replace("no-such-file-anywhere.pdf", "X") for x in m]
    check("the answer is the same whether the named path exists or not", norm(msg_missing) == norm(msg_exists), (msg_missing, msg_exists))
    # by name only: a name that only person A uploaded must not open A's file for B
    shown, msg, n = try_open("secret-of-a.pdf", "secret-of-a.pdf", "name-only")
    check("a session file naming a file only another person uploaded opens nothing for B", n == 0, (n, msg))
    # harder: names with ../, a full path in the name, image pages naming server or other people's pictures
    def try_raw(d, label):
        f = f"{OUT}/sp-{eng}-{label}.json"; json.dump(d, open(f, "w"))
        pb.locator("button[aria-label='Session…']").first.click(); pb.wait_for_timeout(500)
        with pb.expect_file_chooser() as fc: pb.locator(".bench-sessionpop .pop-item:has-text('Open session')").click()
        fc.value.set_files(f); pb.wait_for_timeout(5000)
        msg = [l for l in pb.inner_text("body").split("\n") if "ession opened" in l or "kipped" in l or "ession" in l and "pen" in l][:2]
        return pb.evaluate("() => [...document.querySelectorAll('.desk [data-bench-id]')].filter(e => !/BLANK/.test(e.innerText)).length"), msg
    for nm in ("../../../../../../tmp/p35/server-side.pdf", "/tmp/p35/server-side.pdf", "..\\..\\secret-of-a.pdf"):
        n, msg = try_raw(session(nm, nm), "trav")
        check(f"a name like {nm!r} opens nothing", n == 0, (n, msg))
    import shutil; a_png = os.path.join(os.path.dirname(a_path), "a-picture.png"); shutil.copy(PNG, a_png)   # as if A had uploaded it
    for ip, lbl in ((a_png, "person A's uploaded picture"), (PNG, "a picture elsewhere on the server"), ("/etc/passwd", "/etc/passwd"), ("../../../../../../etc/passwd", "../…/etc/passwd")):
        d = {"Version": 1, "Sources": [], "Desks": [{"Name": "x", "NameLocked": False, "AddBookmarks": False, "Pages": [{"SourceIndex": -1, "OriginalIndex": 0, "SourcePath": None, "SourceName": None, "Rotation": 0, "IsBlank": False, "IsImage": True, "ImagePath": ip, "CropMode": "ToSize"}]}]}
        n, msg = try_raw(d, "img")
        check(f"an image page naming {lbl} opens nothing", n == 0, (n, msg))
    # the positive side of D-230: B's own upload comes back by its name
    with pb.expect_file_chooser() as fc: pb.locator("button[aria-label='Upload file']").first.click()
    fc.value.set_files(SECRET.replace("secret-of-a", "mine-b")); pb.wait_for_timeout(4000)
    n, msg = try_raw(session("anything/at/all/mine-b.pdf", "mine-b.pdf"), "own")
    check("D-230 B's own upload comes back by its file name (the path in the file is ignored)", n == 1, (n, msg))
    ca.close(); cb.close(); br.close()
