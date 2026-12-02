# Build log 67 (patch 35) items not yet checked on Linux.
#   msgs     UI30/UI31: messages bottom-right; successes go after 6 s, errors and ones with an action after 15 s;
#            at most three at once (Copy file path x5, then Show in folder with no file manager)
#   narrow   D-214: below 760 px the side bar floats over the page and closes after a pick; above, it docks
#   links    BUG-01: a link out of a file (URI action) asks first; Cancel opens nothing
#   press    BUG-19: Press on a locked file (open password; permissions only) keeps the lock
#   held     HO33: a tab that was still opening when the app died is held at the next start and offered, not reopened
# Usage: t_bl67.py <fixture dir with plain.pdf> <work dir> <part>
import helpers as h, json, signal, shutil, subprocess
from lt_base import *
FX, WORK, PART = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(WORK, exist_ok=True)
def P(*x): print(*x, flush=True)
def mk(run, env=None):
    a = App(APP, EV + f"/bl67-{PART}-{run}", display=":85", env=env); h.bind(a); a.start_display(); return a
def msgs(a): return a.js("return [...document.querySelectorAll('.msgs .msg')].map(m=>(m.classList.contains('err')?'ERR ':'OK ')+m.innerText.replace(/\\s+/g,' ').trim())")
def open_tab(a, path, t=30):
    n = os.path.basename(path); a.send("open " + path, timeout=15)
    a.wait(lambda: a.js(f"var t=document.querySelector('.rtab.active'); return !!t && t.innerText.includes({json.dumps(n)})"), t, n)
    a.wait(lambda: a.js("return document.querySelectorAll('.rdesk .rpage svg').length > 0"), t, "pages"); time.sleep(1)
def fin(a):
    try: P("LOG: 'Chuvadi error' lines:", h.errors_in_log())
    except Exception as ex: P("LOG: not read:", ex)
    a.stop()
def copy(src, name):
    p = os.path.join(WORK, name); shutil.copyfile(src, p); return p

if PART == "msgs":
    a = mk(1)
    try:
        a.launch(); time.sleep(2); open_tab(a, copy(os.path.join(FX, "plain.pdf"), "m-plain.pdf"))
        t0 = time.time()
        for i in range(5): a.invoke("doc.copypath"); time.sleep(0.25)
        P("after 5 x Copy file path: shown", len(msgs(a)), msgs(a))
        gone = None
        for i in range(120):
            time.sleep(0.1)
            if not msgs(a): gone = time.time() - t0; break
        P(f"all gone after {gone and round(gone,1)} s (successes: 6 s after the last)")
        t1 = time.time(); a.invoke("doc.reveal"); time.sleep(1.5); P("Show in folder:", msgs(a))
        if any(m.startswith("ERR") for m in msgs(a)):
            seen6 = None
            for i in range(250):
                time.sleep(0.1)
                if i == 75: seen6 = msgs(a)
                if not msgs(a): break
            P(f"  still shown at 8.5 s: {bool(seen6)}; gone after {round(time.time()-t1,1)} s (errors: 15 s)")
        # Mixed: an error then three successes -> only three shown, the oldest (the error) goes first.
        a.invoke("doc.reveal"); time.sleep(1.2)
        for i in range(3): a.invoke("doc.copypath"); time.sleep(0.25)
        P("error + 3 successes: shown", msgs(a))
        a.shot("msgs")
    finally: fin(a)

elif PART == "narrow":
    a = mk(1)
    try:
        a.launch(); time.sleep(2); open_tab(a, copy(os.path.join(FX, "plain.pdf"), "n-plain.pdf"))
        st = lambda: a.js("var l=document.querySelector('.leftbar'), c=document.querySelector('.shell-body > .content'); return {open: l.classList.contains('open'), bar: Math.round(l.getBoundingClientRect().width), content_left: Math.round(c.getBoundingClientRect().left), shadow: getComputedStyle(l).boxShadow != 'none', inner: innerWidth}")
        def size(w):
            win = a.windows("^Chuvadi$")[0]
            subprocess.run(["wmctrl", "-i", "-r", win, "-b", "remove,maximized_vert,maximized_horz"], env=a.env, capture_output=True); time.sleep(0.8)
            subprocess.run(["xdotool", "windowsize", win, str(w), "900"], env=a.env, capture_output=True); time.sleep(1.8)
        def mv(x, y):
            win = a.windows("^Chuvadi$")[0]
            subprocess.run(["xdotool", "mousemove", "--window", win, str(int(x)), str(int(y))], env=a.env, capture_output=True)
        def toggle():
            r = a.js("var b=document.querySelector('.lb-toggle'); var q=b.getBoundingClientRect(); return [q.left+q.width/2, q.top+q.height/2, getComputedStyle(b).display, b.title]")
            P("   toggle at", r)
            mv(r[0], r[1]); time.sleep(0.15); a.xdo("click", "1"); time.sleep(1.0)
            mv(400, 450); time.sleep(0.8)   # off the bar, so a hover doesn't widen it
        for w in (1200, 700):
            size(w); P(f"window {w}: before", st())
            if not st()["open"]: toggle()
            P(f"  opened: {st()}"); a.shot(f"narrow-{w}-open")
            pick = a.js("var b=[...document.querySelectorAll('.leftbar .lb-btn:not(.lb-toggle)')].find(b=>!b.disabled && /Library|Home|Reader/.test(b.textContent)); if(!b) return null; var q=b.getBoundingClientRect(); return [q.left+q.width/2, q.top+q.height/2, b.textContent.trim()]")
            if pick:
                mv(pick[0], pick[1]); time.sleep(0.15); a.xdo("click", "1"); time.sleep(1.2)
                mv(400, 450); time.sleep(0.8)
                P(f"  after picking '{pick[2]}': {st()}")
            a.js("Blazor.navigateTo('/reader'); return 1"); time.sleep(1.5)
        size(1200); P("back to 1200 (the remembered choice):", st())
    finally: fin(a)

elif PART == "links":
    # A Markdown file with a web link (the viewers' path, BUG-01), and a PDF with a link annotation (for information).
    MD = os.path.join(WORK, "link-out.md"); open(MD, "w").write("# Links\n\nSee [the test page](https://example.org/chvd-link-test) for more.\n")
    bindir = os.path.join(WORK, "bin"); os.makedirs(bindir, exist_ok=True); rec = os.path.join(WORK, "opened.txt")
    if os.path.exists(rec): os.remove(rec)
    for n in ("xdg-open", "gio", "gnome-open"):
        p = os.path.join(bindir, n); open(p, "w").write(f"#!/bin/sh\necho \"{n} $@\" >> {rec}\n"); os.chmod(p, 0o755)
    opened = lambda: open(rec).read().strip() if os.path.exists(rec) else "none"
    a = mk(1, env={"PATH": bindir + ":" + os.environ["PATH"]})
    try:
        a.launch(); time.sleep(2)
        a.send("open " + MD, timeout=15); time.sleep(4)
        frame = a.js("var f=document.querySelector('iframe'); return f ? f.className || 'iframe' : null")
        P("viewer:", frame, "| links in page:", a.js("return document.querySelectorAll('a[href^=\"https\"]').length"))
        r = a.js("var e=[...document.querySelectorAll('a')].find(a=>a.textContent.includes('the test page')); if(!e) return null; var q=e.getBoundingClientRect(); return [q.left+q.width/2, q.top+q.height/2]")
        if r is None:  # inside an iframe: find it there
            r = a.js("var f=document.querySelector('iframe'); if(!f) return null; var d=f.contentDocument; if(!d) return 'cross'; var e=[...d.querySelectorAll('a')].find(a=>a.textContent.includes('the test page')); if(!e) return null; var q=e.getBoundingClientRect(), o=f.getBoundingClientRect(); return [o.left+q.left+q.width/2, o.top+q.top+q.height/2]")
        P("link at:", r)
        if isinstance(r, list):
            t0 = time.time(); a.xdo("mousemove", str(int(r[0])), str(int(r[1]))); time.sleep(0.3); a.xdo("click", "1"); time.sleep(1.2)
            P("after a click: messages", msgs(a), "| buttons", a.js("return [...document.querySelectorAll('.msgs .msg-a')].map(b=>b.textContent.trim())"), "| opened:", opened())
            a.shot("link-ask")
            s8 = None
            for i in range(200):
                time.sleep(0.1)
                if abs(time.time() - t0 - 9) < 0.06: s8 = msgs(a)
                if not msgs(a): break
            P(f"  question still shown at 9 s: {bool(s8)}; gone after {round(time.time()-t0,1)} s (with an action: 15 s); opened: {opened()}")
            a.xdo("mousemove", str(int(r[0])), str(int(r[1]))); time.sleep(0.3); a.xdo("click", "1"); time.sleep(1.2)
            ok = a.js("var b=document.querySelector('.msgs .msg-a'); if(!b) return null; var q=b.getBoundingClientRect(); return [q.left+q.width/2, q.top+q.height/2]")
            if ok:
                a.xdo("mousemove", str(int(ok[0])), str(int(ok[1]))); time.sleep(0.2); a.xdo("click", "1"); time.sleep(2)
                P("  pressed Open: opened:", opened(), "| messages", msgs(a))
    finally: fin(a)

elif PART == "press":
    # BUG-19/PR15: Press on a locked file keeps the lock. Sources: p35's userpw-aes128 (open u-35, permissions o-35)
    # and restricted-aes256 (no open password, permissions o-35).
    def inspect(path, upw=""):
        no = subprocess.run(["qpdf", "--check", path], capture_output=True, text=True)
        r = subprocess.run(["qpdf", "--show-encryption", f"--password={upw}", path], capture_output=True, text=True)
        keep = ("R =", "User password", "print high", "print low", "modify document assembly", "extract for any", "modify other")
        enc = "; ".join(l.strip() for l in r.stdout.splitlines() if l.strip().startswith(keep))
        own = subprocess.run(["qpdf", "--show-encryption", "--password=o-35", path], capture_output=True, text=True)
        return f"opens without a password: {no.returncode in (0, 3)} | owner o-35 accepted: {'owner password' in own.stdout.lower()} | {enc}"
    for src, upw in (("userpw-aes128.pdf", "u-35"), ("restricted-aes256.pdf", None)):
        f = copy(os.path.join(FX, src), "press-" + src)
        for old in [x for x in os.listdir(WORK) if x.startswith("press-" + src[:-4]) and x != os.path.basename(f)]: os.remove(os.path.join(WORK, old))
        P(f"===== {src}: source:", inspect(f, upw or ""))
        a = mk(src[:6])
        try:
            a.launch(); time.sleep(2)
            n = os.path.basename(f); a.send("open " + f, timeout=15)
            a.wait(lambda: a.js(f"var t=document.querySelector('.rtab.active'); return !!t && t.innerText.includes({json.dumps(n)})"), 30, n)
            if upw:
                a.wait(lambda: a.js("return !!document.querySelector('.uc-pw')"), 20, "unlock card")
                h.type_into(".uc-pw", upw); a.key("Return"); time.sleep(1)
            a.wait(lambda: a.js("return document.querySelectorAll('.rdesk .rpage svg').length > 0"), 30, "pages"); time.sleep(1)
            before = set(os.listdir(WORK))
            a.invoke("doc.press"); time.sleep(1.2)
            P("  Press card:", a.js("var d=[...document.querySelectorAll('.rdlg')].pop(); return d ? d.innerText.replace(/\\s+/g,' ').trim().slice(0,220) : null"))
            a.js("var b=[...document.querySelectorAll('.rdlg-go')].find(b=>b.textContent.includes('Press')); b.click(); return 1")
            for i in range(60):
                time.sleep(0.5)
                if not a.js("var b=[...document.querySelectorAll('.rdlg-go')].find(b=>b.textContent.includes('pressing')); return !!b"): break
            time.sleep(1)
            P("  after Press:", a.js("var d=[...document.querySelectorAll('.rdlg')].pop(); return d ? d.innerText.replace(/\\s+/g,' ').trim().slice(-260) : null"))
            outs = [os.path.join(r, x) for r, _, fs in os.walk(a.home) for x in fs if x.endswith("-pressed.pdf")]
            P("  pressed files:", [o.replace(a.home, "~") for o in outs])
            for o in outs: P("  RESULT:", inspect(o, upw or ""))
        finally: fin(a)

elif PART == "held":
    # The stalling fixture (a named pipe) keeps a tab "opening"; the app is then killed, and started again.
    slow = "/tmp/chvd-stall/slow." + (sys.argv[4] if len(sys.argv) > 4 else "pdf")
    a = mk(1)
    try:
        a.launch(); time.sleep(2); open_tab(a, copy(os.path.join(FX, "plain.pdf"), "h-plain.pdf"))
        a.send("open " + slow, timeout=15); time.sleep(3)
        P("before the kill: tabs", tabs(a), "| opening:", a.js("return !!document.querySelector('.rslow, .slow-open, .rempty')"))
        a.proc.send_signal(signal.SIGKILL); a.proc.wait(10); P("app killed")
        time.sleep(1)
        a.launch(); time.sleep(4)
        P("next start: tabs", tabs(a))
        P("  offer:", a.js("return [...document.querySelectorAll('.held, .rheld, .msgs .msg, .closeq, .choiceq, [role=alert], [role=status]')].map(e=>e.innerText.replace(/\\s+/g,' ').trim()).filter(t=>t).slice(0,4)"))
        name = os.path.basename(slow)
        r = a.js(f"var t=[...document.querySelectorAll('.rtab')].find(t=>t.innerText.includes({json.dumps(name)})); if(!t) return null; var q=t.getBoundingClientRect(); return [q.left+q.width/2, q.top+q.height/2]")
        if r:
            a.xdo("mousemove", str(int(r[0])), str(int(r[1]))); time.sleep(0.2); a.xdo("click", "1"); time.sleep(2)
            P(f"  on {name}'s tab:", a.js("return [...document.querySelectorAll('.rempty, .rheld, .slow-open, [class*=slow]')].map(e=>e.innerText.replace(/\\s+/g,' ').trim()).filter(t=>t).slice(0,3)"))
            P("  buttons:", a.js("return [...document.querySelectorAll('.rempty button')].map(b=>b.textContent.trim())"))
        a.shot("held-offer")
    finally: fin(a)
else:
    P("unknown part", PART)
