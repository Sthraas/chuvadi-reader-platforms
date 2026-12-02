# Build log 67 (patch 35) items not yet checked on Linux.
#   msgs     UI30/UI31: messages bottom-right; successes go after 6 s, errors and ones with an action after 15 s;
#            at most three at once (Copy file path x5, then Show in folder with no file manager)
#   narrow   D-214: below 760 px the side bar floats over the page and closes after a pick; above, it docks
#   links    BUG-01: a link out of a file (URI action) asks first; Cancel opens nothing
#   held     HO33: a tab that was still opening when the app died is held at the next start and offered, not reopened
# Usage: t_bl67.py <fixture dir with plain.pdf> <work dir> <part>
import helpers as h, json, signal, shutil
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
        def side(): return a.js("var s=document.querySelector('.rside, .sidebar, .rsidebar, aside'); if(!s) return null; var r=s.getBoundingClientRect(); var cs=getComputedStyle(s); return {cls:s.className, w:Math.round(r.width), x:Math.round(r.left), pos:cs.position, shown: r.width>0 && cs.display!='none' && cs.visibility!='hidden'}")
        def desk(): return a.js("var d=document.querySelector('.rdesk'); var r=d.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.width)]")
        for w in (1200, 800, 740, 600):
            h.resize_main(w, 900) if hasattr(h, "resize_main") else a.xdo("search", "--onlyvisible", "--name", "Chuvadi", "windowsize", str(w), "900")
            time.sleep(1.5)
            P(f"width {w}: innerWidth", a.js("return innerWidth"), "| side bar", side(), "| desk", desk())
        a.invoke("r.pages"); time.sleep(1.2); P("600 px, Pages & outline: side bar", side(), "| desk", desk())
        a.shot("narrow-open")
        pick = a.js("var t=[...document.querySelectorAll('.rside .thumb, .rside [data-page], .sidebar [data-page], aside [data-page]')]; if(t.length<2) return null; var q=t[1].getBoundingClientRect(); return [q.left+q.width/2, q.top+q.height/2]")
        P("  a page to pick:", pick)
        if pick:
            a.xdo("mousemove", str(int(pick[0])), str(int(pick[1]))); time.sleep(0.2); a.xdo("click", "1"); time.sleep(1.5)
            P("  after the pick: side bar", side())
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

elif PART == "held":
    # The stalling fixture (a named pipe) keeps a tab "opening"; the app is then killed, and started again.
    slow = "/tmp/chvd-stall/slow.pdf"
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
        a.shot("held-offer")
    finally: fin(a)
else:
    P("unknown part", PART)
