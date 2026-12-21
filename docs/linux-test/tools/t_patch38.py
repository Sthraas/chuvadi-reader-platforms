# Patch 38 on Linux (engine step 1, D-202/D-219): files are read in a separate engine process.
# The crash is made by signalling the engine process (ChuvadiReader.Engine, the app's child), so no hostile file is
# needed; the synthetic files from mkcrash.py are opened too.
#   engine    the engine starts after the first screen, is the app's child, carries the 1 GB heap cap; with
#             CHVD_NO_ENGINE=1 there is no engine and pages still draw
#   crash     tab A (plain) and tab B (big.pdf); the engine is killed while B opens -> B gets the bar (Try again,
#             Close the file); A keeps working; switching to B does not reopen it; Try again opens it
#   again     the same file stops the engine twice -> the "each time" text
#   draw      the engine is killed while a page of an open file is being drawn -> the banner above the pages; the
#             pages already drawn stay; Try again draws again
#   hang      the engine is frozen (SIGSTOP) during an open -> after the 30 s limit, "It took too long."
#   mem       the deflate bomb (k7) under the 1 GB heap cap: memory refusal, the engine stays, the app stays
#   backoff   three engine deaths inside a minute -> the fourth start waits about 5 s; the app stays usable
#   parent    the app is killed -> the engine is gone within 2 s
#   synth     every mkcrash.py file opens or is refused, the app and the other tab stay up
#   scroll    big.pdf scrolled through: app and engine RSS sampled (BUG-20, the caps)
#   vstall    (patch 40) a Word/Excel file that never delivers (the /tmp/chvd-stall pipes) is read in the engine: after
#             the 30 s limit its tab says so; the app and the other tab stay
#   vkill     (patch 40) the engine killed while a Word file opens -> the viewer's tab says the reader stopped; Try again
#   job       (patch 41) Press on big.pdf; its job engine (Purpose "tool") is killed mid-job -> the card says it failed,
#             the viewing engine and the pages are untouched
#   sig41     (patch 41) the deep form-field file (B-42): the signature check runs in the engine, the app stays small
# Usage: t_patch38.py <fixture dir: big.pdf, plain.pdf> <crash dir: mkcrash.py output> <part>
import helpers as h, json, signal, shutil
from lt_base import *
FX, CR, PART = sys.argv[1], sys.argv[2], sys.argv[3]
def P(*x): print(*x, flush=True)
def mk(run, env=None):
    # The previous run's Xvfb may still hold :83; a new one started then fails and the app finds no display.
    for _ in range(100):
        if not os.path.exists("/tmp/.X83-lock"): break
        time.sleep(0.1)
    a = App(APP, EV + f"/patch38-{PART}-{run}", display=":83", env=env); h.bind(a); a.start_display(); return a

def children(pid):
    out = []
    for d in os.listdir("/proc"):
        if not d.isdigit(): continue
        try:
            st = open(f"/proc/{d}/stat").read()
            ppid = int(st.rsplit(")", 1)[1].split()[1])
            comm = st[st.index("(") + 1:st.rindex(")")]
            if ppid == pid: out.append((int(d), comm))
        except Exception: pass
    return out
def engine_pid(a):
    for p, c in children(a.proc.pid):
        try: cmd = open(f"/proc/{p}/cmdline").read()
        except Exception: continue
        if "ChuvadiReader.Engine" in cmd or c.startswith("ChuvadiReader.E"): return p
    return None
def wait_engine(a, t=15, other_than=None):
    end = time.time() + t
    while time.time() < end:
        p = engine_pid(a)
        if p and p != other_than: return p
        time.sleep(0.1)
    return None
def rss(pid):
    try:
        for l in open(f"/proc/{pid}/status"):
            if l.startswith("VmRSS:"): return int(l.split()[1]) // 1024
    except Exception: return None
def envof(pid, key):
    try:
        for kv in open(f"/proc/{pid}/environ", "rb").read().split(b"\0"):
            if kv.startswith(key.encode() + b"="): return kv.decode().split("=", 1)[1]
    except Exception as ex: return f"? {ex}"
def sig(pid, s):
    try: os.kill(pid, s); return True
    except Exception as ex: P("  signal failed:", ex); return False
def stopped(a): return a.js("return [...document.querySelectorAll('.rstopped')].map(e=>e.innerText.replace(/\\s+/g,' ').trim())")
def active(a): return a.js("var t=document.querySelector('.rtab.active .rtab-name'); return t ? t.textContent.trim() : null")
def pages_drawn(a): return a.js("return document.querySelectorAll('.rdesk .rpage svg, .rdesk .rpage img, .rdesk .rpage canvas').length")
def err_ui(a): return a.js("return [...document.querySelectorAll('.rempty, .rerr, .rrecover-banner')].map(e=>e.innerText.replace(/\\s+/g,' ').trim()).filter(t=>t).slice(0,3)")
def send_open(a, path): a.send("open " + path, timeout=15)
def open_tab(a, path, t=30):
    n = os.path.basename(path); send_open(a, path)
    a.wait(lambda: active(a) == n, t, n)
    a.wait(lambda: pages_drawn(a) > 0, t, "pages"); time.sleep(1)
def switch(a, name):
    r = a.js(f"var t=[...document.querySelectorAll('.rtab')].find(t=>t.innerText.includes({json.dumps(name)})); if(!t) return null; t.scrollIntoView({{block:'nearest',inline:'nearest'}}); var q=t.getBoundingClientRect(); return [q.left+q.width/2, q.top+q.height/2]")
    if r: a.xdo("mousemove", str(int(r[0])), str(int(r[1]))); time.sleep(0.15); a.xdo("click", "1"); time.sleep(1.2)
    return r is not None
def click_text(a, sel, text):
    r = a.js(f"var b=[...document.querySelectorAll({json.dumps(sel)})].find(b=>b.textContent.trim()==={json.dumps(text)}); if(!b) return null; var q=b.getBoundingClientRect(); return [q.left+q.width/2, q.top+q.height/2]")
    P(f"  click '{text}':", "found" if r else "NOT FOUND")
    if r: a.xdo("mousemove", str(int(r[0])), str(int(r[1]))); time.sleep(0.15); a.xdo("click", "1")
    return r is not None
def wait_for(pred, t, step=0.1):
    t0 = time.time()
    while time.time() - t0 < t:
        v = pred()
        if v: return time.time() - t0, v
        time.sleep(step)
    return None, None
def scroll_desk(a, dy):
    a.js(f"var d=document.querySelector('.rdesk'); d.scrollBy(0,{dy}); return 1")
def fin(a):
    try: P("LOG: 'Chuvadi error' lines:", h.errors_in_log())
    except Exception as ex: P("LOG: not read:", ex)
    P("app alive at end:", a.alive()); a.stop()

PLAIN, BIG = os.path.join(FX, "plain.pdf"), os.path.join(FX, "big.pdf")
WORK = "/home/claude/mk/p38w"; os.makedirs(WORK, exist_ok=True)
def copy(src, name):
    p = os.path.join(WORK, name); shutil.copyfile(src, p); return p

if PART == "engine":
    a = mk(1)
    try:
        t0 = time.time(); a.launch(); app = a.proc.pid
        dt, e = wait_for(lambda: engine_pid(a), 20)
        P(f"engine started {dt and round(dt,1)} s after launch: pid {e}; children of the app: {children(app)}")
        if e:
            P("  cmdline:", open(f"/proc/{e}/cmdline").read().replace("\0", " ")[:200])
            P("  DOTNET_GCHeapHardLimit:", envof(e, "DOTNET_GCHeapHardLimit"), "| rss MB:", rss(e))
            rc = json.load(open(os.path.join(os.path.dirname(open(f'/proc/{e}/cmdline').read().split(chr(0))[0]), "ChuvadiReader.Engine.runtimeconfig.json"))) if os.path.exists(os.path.join(APP, "ChuvadiReader.Engine.runtimeconfig.json")) else None
            P("  runtimeconfig configProperties:", rc and rc.get("runtimeOptions", {}).get("configProperties"))
        open_tab(a, copy(PLAIN, "e-plain.pdf")); P("  plain opened, pages drawn:", pages_drawn(a), "| engine rss MB:", rss(e) if e else None, "| app rss MB:", rss(app))
    finally: fin(a)
    a = mk(2, env={"CHVD_NO_ENGINE": "1"})
    try:
        a.launch(); time.sleep(4)
        P("CHVD_NO_ENGINE=1: engine pid:", engine_pid(a), "| children:", children(a.proc.pid))
        open_tab(a, copy(PLAIN, "e-plain2.pdf")); P("  pages drawn in the app:", pages_drawn(a))
    finally: fin(a)

elif PART in ("crash", "again"):
    a = mk(1)
    try:
        a.launch(); e = wait_engine(a, 20); P("engine pid:", e)
        A = copy(PLAIN, "c-a.pdf"); B = copy(BIG, "c-b.pdf")
        open_tab(a, A); P("tab A open, pages:", pages_drawn(a))
        rounds = 2 if PART == "again" else 1
        for rnd in range(1, rounds + 1):
            if rnd > 1:   # no engine until the next request: start one from tab A, then come back to B
                switch(a, "c-a.pdf"); scroll_desk(a, 300); time.sleep(0.5); scroll_desk(a, -300)
                e = wait_engine(a, 30); switch(a, "c-b.pdf"); time.sleep(0.5)
            time.sleep(5)   # let A's own requests (thumbnails, pages) finish, so B's open is the one the engine reads
            e = wait_engine(a, 30); P(f"ROUND {rnd}: engine pid {e}; SIGSTOP, then open B, then SIGKILL")
            sig(e, signal.SIGSTOP); time.sleep(0.3)
            if rnd == 1: send_open(a, B)
            else: click_text(a, ".rstopped button", "Try again")
            time.sleep(3); sig(e, signal.SIGKILL); t0 = time.time()   # 3 s: the open saves the tab list before it asks the engine
            dt, bar = wait_for(lambda: stopped(a), 3)
            # Since CR21 (patch 39) only the file being read is blamed: a request still waiting its turn opens again
            # quietly on the new engine. Kill each new engine until B's own request is the one cut (at most 3 more).
            extra = 0
            while not bar and extra < 3:
                e2 = wait_engine(a, 10, other_than=e)
                if not e2: break
                sig(e2, signal.SIGSTOP); time.sleep(1.5)   # hold B's own request in flight on it, then cut it
                sig(e2, signal.SIGKILL); e = e2; extra += 1; t0 = time.time()
                dt, bar = wait_for(lambda: stopped(a), 5)
            P(f"  extra kills before the bar: {extra}")
            P(f"  bar after {dt and round(dt,2)} s:", bar, "| active tab:", active(a))
            P("  buttons:", a.js("return [...document.querySelectorAll('.rstopped button')].map(b=>b.textContent.trim())"))
            a.shot(f"bar-round{rnd}")
        P("app alive:", a.alive())
        if switch(a, "c-a.pdf"):
            P("switched to A: active", active(a), "| pages:", pages_drawn(a), "| bar on A:", stopped(a))
            scroll_desk(a, 400); time.sleep(0.5); P("  A scrolls; pages:", pages_drawn(a))
        e2 = wait_engine(a, 30); P("engine now:", e2)
        switch(a, "c-b.pdf"); time.sleep(2)
        P("back to B (no reopen expected): bar:", stopped(a), "| pages:", pages_drawn(a))
        if PART == "crash":
            click_text(a, ".rstopped button", "Try again")
            dt, ok = wait_for(lambda: pages_drawn(a) > 0 and not stopped(a), 30)
            P(f"Try again -> pages after {dt and round(dt,1)} s: {pages_drawn(a)} | bar: {stopped(a)}")
            a.shot("try-again")
            send_open(a, copy(PLAIN, "c-c.pdf")); time.sleep(3); P("a third file opens afterwards:", active(a), pages_drawn(a))
    finally: fin(a)

elif PART == "draw":
    a = mk(1)
    try:
        a.launch(); wait_engine(a, 20)
        B = copy(BIG, "d-b.pdf"); open_tab(a, B); time.sleep(2)
        before = pages_drawn(a); P("B open, pages drawn:", before, "| page count:", a.js("return document.querySelectorAll('.rdesk .rpage').length"))
        e = engine_pid(a); sig(e, signal.SIGSTOP); P("engine", e, "frozen; scrolling far")
        scroll_desk(a, 30000); time.sleep(1.5); sig(e, signal.SIGKILL)
        dt, bar = wait_for(lambda: stopped(a), 15)
        P(f"banner after {dt and round(dt,2)} s:", bar, "| pages still drawn:", pages_drawn(a))
        a.shot("draw-banner")
        click_text(a, ".rstopped button", "Try again")
        dt, _ = wait_for(lambda: not stopped(a), 30); time.sleep(3)
        P(f"Try again: bar gone after {dt and round(dt,1)} s; pages drawn: {pages_drawn(a)}")
    finally: fin(a)

elif PART == "hang":
    a = mk(1)
    try:
        a.launch(); e = wait_engine(a, 20)
        A = copy(PLAIN, "h-a.pdf"); open_tab(a, A)
        e = engine_pid(a); sig(e, signal.SIGSTOP); P("engine", e, "frozen; opening B"); t0 = time.time()
        send_open(a, copy(BIG, "h-b.pdf"))
        dt, bar = wait_for(lambda: stopped(a), 60, 0.5)
        P(f"bar after {dt and round(dt,1)} s (limit 30 s):", bar)
        P("frozen engine still there:", os.path.exists(f"/proc/{e}"), "| app alive:", a.alive())
        switch(a, "h-a.pdf"); P("A still works: pages", pages_drawn(a))
    finally: fin(a)

elif PART == "mem":
    a = mk(1)
    try:
        a.launch(); e = wait_engine(a, 20)
        open_tab(a, copy(PLAIN, "m-a.pdf")); e = engine_pid(a); app = a.proc.pid
        peak = {"e": 0, "a": 0}; import threading; run = [True]
        def mon():
            while run[0]:
                ep = engine_pid(a) or e
                peak["e"] = max(peak["e"], rss(ep) or 0); peak["a"] = max(peak["a"], rss(app) or 0); time.sleep(0.1)
        th = threading.Thread(target=mon, daemon=True); th.start()
        send_open(a, os.path.join(CR, "k7-flate-bomb.pdf"))
        wait_for(lambda: active(a) == "k7-flate-bomb.pdf", 15)
        dt, ui = wait_for(lambda: active(a) == "k7-flate-bomb.pdf" and (stopped(a) or err_ui(a) or pages_drawn(a) > 0), 90, 0.5)
        time.sleep(8); run[0] = False
        P(f"after {dt and round(dt,1)} s: bar {stopped(a)} | error UI {err_ui(a)} | pages {pages_drawn(a)}")
        P(f"peak RSS MB: engine {peak['e']}, app {peak['a']} | engine same pid: {engine_pid(a) == e} ({e} -> {engine_pid(a)})")
        switch(a, "m-a.pdf"); P("other tab works: pages", pages_drawn(a))
    finally: fin(a)

elif PART == "backoff":
    a = mk(1)
    try:
        a.launch(); wait_engine(a, 20); open_tab(a, copy(PLAIN, "b-a.pdf"))
        starts = []
        for i in range(1, 5):
            e = wait_engine(a, 90); t_seen = time.time()
            starts.append(t_seen); P(f"death {i}: engine {e} (seen {round(t_seen - starts[0], 1)} s)")
            if i == 4: break
            sig(e, signal.SIGSTOP); send_open(a, copy(BIG, f"b-{i}.pdf")); time.sleep(1); sig(e, signal.SIGKILL)
            wait_for(lambda: stopped(a), 15)
            switch(a, "b-a.pdf")  # the next request starts the next engine
            a.js("var d=document.querySelector('.rdesk'); d && d.scrollBy(0,50); return 1")
            t_dead = time.time(); dt, ne = wait_for(lambda: (p := engine_pid(a)) and p != e and p, 90)
            P(f"  next engine after {dt and round(dt,1)} s")
            P("  app usable while waiting: active", active(a), "pages", pages_drawn(a))
    finally: fin(a)

elif PART == "parent":
    a = mk(1)
    try:
        a.launch(); e = wait_engine(a, 20); open_tab(a, copy(PLAIN, "p-a.pdf"))
        P("app", a.proc.pid, "engine", e, "; SIGKILL the app")
        a.proc.kill(); dt, gone = wait_for(lambda: not os.path.exists(f"/proc/{e}") or open(f"/proc/{e}/stat").read().split(")")[1].split()[0] == "Z", 10)
        P(f"engine gone after {dt and round(dt,2)} s (bound 2 s)")
    finally:
        try: a.stop()
        except Exception: pass

elif PART == "synth":
    a = mk(1)
    try:
        a.launch(); wait_engine(a, 20); open_tab(a, copy(PLAIN, "s-a.pdf"))
        for f in sorted(os.listdir(CR)):
            if not f.endswith(".pdf") or f.startswith("ok-") or f.startswith("k7"): continue
            e0 = engine_pid(a); send_open(a, os.path.join(CR, f))
            dt, _ = wait_for(lambda: active(a) == f and (pages_drawn(a) > 0 or stopped(a) or err_ui(a)), 45, 0.3)
            time.sleep(1)
            P(f"{f}: {dt and round(dt,1)} s | pages {pages_drawn(a)} | bar {stopped(a)} | error {err_ui(a)} | engine {e0}->{engine_pid(a)} | app alive {a.alive()}")
        switch(a, "s-a.pdf"); P("first tab still works: pages", pages_drawn(a))
    finally: fin(a)

elif PART == "scroll":
    a = mk(1)
    try:
        a.launch(); wait_engine(a, 20); app = a.proc.pid
        B = copy(BIG, "r-b.pdf"); open_tab(a, B); e = engine_pid(a)
        n = a.js("return document.querySelectorAll('.rdesk .rpage').length"); P("pages in file:", n)
        H = a.js("return document.querySelector('.rdesk').scrollHeight"); samples = []
        for y in range(0, H + 2000, 700):
            a.js(f"document.querySelector('.rdesk').scrollTo(0,{y}); return 1"); time.sleep(0.6)
            samples.append((y, rss(app), rss(engine_pid(a) or e)))
        P("RSS MB (app, engine) every ~10 steps:", [(s[1], s[2]) for s in samples[::10]])
        P("max app", max(s[1] or 0 for s in samples), "max engine", max(s[2] or 0 for s in samples), "| end app", samples[-1][1], "engine", samples[-1][2])
        kept = lambda: a.js("return document.querySelectorAll('.rdesk .rpage').length - document.querySelectorAll('.rdesk .rpage .rpage-load').length")
        P("drawn pages kept at the end (BUG-20 says 24):", kept(), "| stand-ins:", a.js("return document.querySelectorAll('.rdesk .rpage .rpage-load').length"))
        a.js("document.querySelector('.rdesk').scrollTo(0,0); return 1"); time.sleep(4)
        P("back at the top: drawn pages kept", kept(), "| app RSS", rss(app), "| engine RSS", rss(engine_pid(a) or e))
    finally: fin(a)
elif PART in ("vstall", "vkill"):
    a = mk(1)
    try:
        a.launch(); wait_engine(a, 20); open_tab(a, copy(PLAIN, "v-a.pdf"))
        if PART == "vstall":
            for f in ("/tmp/chvd-stall/slow.docx", "/tmp/chvd-stall/slow.xlsx"):
                send_open(a, f); t0 = time.time(); wait_for(lambda: active(a) == os.path.basename(f), 10, 0.1)
                dt, ui = wait_for(lambda: a.js("return [...document.querySelectorAll('.rstopped, .rempty, .verr, .vm-err')].map(e=>e.innerText.replace(/\\s+/g,' ').trim()).filter(t=>t && !t.startsWith('Opening')).slice(0,2)"), 60, 0.5)
                P(f"{os.path.basename(f)}: after {dt and round(dt,1)} s: {ui} | app alive {a.alive()} | engine {engine_pid(a)}")
        else:
            e = engine_pid(a); sig(e, signal.SIGSTOP)
            D = copy(os.path.join(FX, "sample.docx") if os.path.exists(os.path.join(FX, "sample.docx")) else "/home/claude/mk/bl67w/link-out.docx", "v-doc.docx")
            send_open(a, D); time.sleep(1.5); sig(e, signal.SIGKILL)
            dt, ui = wait_for(lambda: stopped(a) or a.js("return [...document.querySelectorAll('.rempty, .verr, .vm-err')].filter(e=>e.offsetParent).map(e=>e.innerText.replace(/\\s+/g,' ').trim()).filter(t=>t).slice(0,2)"), 20, 0.2)
            P(f"Word tab after the engine was killed: {dt and round(dt,2)} s: {ui}")
            P("  buttons:", a.js("return [...document.querySelectorAll('.rstopped button, .rempty button, .vm-err button')].map(b=>b.textContent.trim())"))
            if click_text(a, ".rstopped button, .rempty button", "Try again"):
                time.sleep(4); P("  after Try again:", a.js("return [...document.querySelectorAll('.rstopped, .rempty')].map(e=>e.innerText.slice(0,80))"), "| viewer text:", a.js("var v=document.querySelector('.docx-page, .dv-page, .viewer, .mdv-scroll'); return v ? v.innerText.slice(0,80) : null"))
        switch(a, "v-a.pdf"); P("the PDF tab still works: pages", wait_for(lambda: pages_drawn(a), 8, 0.3)[1])
    finally: fin(a)

elif PART == "job":
    a = mk(1)
    try:
        a.launch(); wait_engine(a, 20); B = copy(BIG, "j-big.pdf"); open_tab(a, B); view = engine_pid(a)
        a.invoke("doc.press"); time.sleep(1.2)
        a.js("var b=[...document.querySelectorAll('.rdlg-go')].find(b=>b.textContent.includes('Press')); b && b.click(); return 1")
        dt, jobs = wait_for(lambda: [p for p, c in children(a.proc.pid) if p != view and ("ChuvadiReader.E" in c)], 15, 0.05)
        P(f"job engines after {dt and round(dt,2)} s: {jobs} (viewing engine {view})")
        if jobs:
            sig(jobs[0], signal.SIGKILL); time.sleep(3)
            P("  Press card:", a.js("var d=[...document.querySelectorAll('.rdlg')].pop(); return d ? d.innerText.replace(/\\s+/g,' ').trim().slice(-200) : null"))
        P("viewing engine unchanged:", engine_pid(a) == view, "| pages:", pages_drawn(a), "| app alive:", a.alive())
    finally: fin(a)

elif PART == "sig41":
    a = mk(1)
    try:
        a.launch(); wait_engine(a, 20); app = a.proc.pid; peak = {"a": 0, "e": 0}
        send_open(a, os.path.join(CR, "k11-field-deep.pdf"))
        for i in range(60):
            time.sleep(0.25); peak["a"] = max(peak["a"], rss(app) or 0)
            peak["e"] = max(peak["e"], max([rss(p) or 0 for p, c in children(app) if "ChuvadiReader.E" in c] or [0]))
            if not a.alive(): break
        P(f"k11 (B-42): app alive {a.alive()} rc {a.proc.poll()} | peak RSS app {peak['a']} MB, engines {peak['e']} MB")
        if a.alive(): P("  signatures UI:", a.js("return [...document.querySelectorAll('.sigbadge, .rsig, [class*=sig]')].map(e=>e.innerText.trim()).filter(t=>t).slice(0,3)"))
    finally: fin(a)
else:
    P("unknown part", PART)
