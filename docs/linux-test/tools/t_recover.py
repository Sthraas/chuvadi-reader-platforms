# Linux page recovery (build log 77, BUG-21/BUG-25 as on Windows), Linux Test's own check with the real mouse:
#   reopen  a PDF with an unsaved rectangle and a Word tab; WebKit's page processes killed -> the native panel
#           (Reopen the window, Close Chuvadi); Reopen pressed with the mouse -> a new page, same tabs, the rectangle
#           still there and unsaved, the engine untouched, the Word tab still reads
#   repeat  two losses inside 10 minutes -> the second panel adds the repeat advice (screenshots compared)
#   close   a loss with an unsaved mark, then Close Chuvadi -> a native question (Reopen the window / Close and lose
#           the changes / Cancel); Cancel keeps the app; Close and lose ends it and the file is untouched
#   hang    the page process frozen (SIGSTOP) -> "isn't responding" with Keep waiting (state 2); after SIGCONT, Keep
#           waiting brings the same page back with its state
# Usage: t_recover.py <fixture dir: plain.pdf, sample.docx> <part>    (system python3 with Pillow finds the buttons)
import os, sys, json, time, signal, subprocess, hashlib, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import helpers as h
from lt_base import *
FX, PART = sys.argv[1], sys.argv[2]
def P(*x): print(*x, flush=True)
WORK = "/home/claude/mk/recw"; os.makedirs(WORK, exist_ok=True)
def copy(src, name):
    p = os.path.join(WORK, name); shutil.copyfile(src, p); return p
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]
a = App(APP, EV + f"/recover-{PART}", display=":86"); h.bind(a); a.start_display()

def tabs(): return a.js("return [...document.querySelectorAll('.rtab .rtab-name')].map(x=>x.textContent.trim())")
def state():
    try: return int(a.send("recovery-state", timeout=5))
    except Exception as ex: return f"? {ex}"
def webprocs():
    out = subprocess.run(["pgrep", "-f", "WebKitWebProcess"], capture_output=True, text=True).stdout.split()
    return [int(x) for x in out]
def engine():
    for p in subprocess.run(["pgrep", "-P", str(a.proc.pid)], capture_output=True, text=True).stdout.split():
        try:
            if "ChuvadiReader.Engine" in open(f"/proc/{p}/cmdline").read(): return int(p)
        except Exception: pass
def buttons(shot):
    """Native GTK buttons on the panel, from a screenshot: the blue (suggested) one, and the rest of its row."""
    code = ("import sys,json; from PIL import Image; im=Image.open(sys.argv[1]).convert('RGB'); w,h=im.size; px=im.load()\n"
            "pts=[(x,y) for y in range(0,h,2) for x in range(0,w,2) if px[x,y][2]>180 and px[x,y][0]<90 and px[x,y][1]>100]\n"
            "print(json.dumps([min(p[0] for p in pts),min(p[1] for p in pts),max(p[0] for p in pts),max(p[1] for p in pts)] if pts else None))")
    return json.loads(subprocess.run(["python3", "-c", code, shot], capture_output=True, text=True).stdout or "null")
def dialogs():
    """Top-level windows other than the main window (wmctrl; the question has no title): [(id, x, y, w, h)]."""
    out = []
    for l in subprocess.run(["wmctrl", "-lG"], env=a.env, capture_output=True, text=True).stdout.splitlines():
        f = l.split()
        if len(f) >= 6 and int(f[4]) < 1500: out.append((f[0], int(f[2]), int(f[3]), int(f[4]), int(f[5])))
    return out
def click(x, y): a.xdo("mousemove", str(int(x)), str(int(y))); time.sleep(0.2); a.xdo("click", "1")
def mark_mode():
    if not a.js("return [...document.querySelectorAll('.srail button')].some(b => b.offsetParent && (b.getAttribute('aria-label')||'').startsWith('Rectangle'))"):
        a.click(".lb-mode", 1); time.sleep(1.3)
shapes = lambda: a.js("return document.querySelectorAll('.mk-layer .mk-shape').length")
def draw():
    mark_mode(); h.click_label(".srail", "Rectangle"); h.focus_main()
    pr = a.js("var r=document.querySelector('.rpage-wrap[data-page=\"0\"] .rpage').getBoundingClientRect(); return [r.left,r.top,r.width,r.height]")
    x, y = int(pr[0] + 120), int(pr[1] + 140); n = shapes()
    a.xdo("mousemove", str(x), str(y)); a.xdo("mousedown", "1")
    for i in range(1, 9): a.xdo("mousemove", str(x + 14 * i), str(y + 9 * i)); time.sleep(0.04)
    a.xdo("mouseup", "1"); time.sleep(0.7); a.key("Escape"); time.sleep(0.3)
    return shapes() == n + 1
def open_tab(path):
    n = os.path.basename(path); a.send("open " + path, timeout=15)
    a.wait(lambda: a.js(f"var t=document.querySelector('.rtab.active'); return !!t && t.innerText.includes('{n}')"), 30, n); time.sleep(2)
def show(name):
    a.js(f"var t=[...document.querySelectorAll('.rtab')].find(t => t.textContent.includes('{name}')); t.click(); return 1"); time.sleep(2)
def lose(tag):
    procs = webprocs()
    for p in procs: os.kill(p, signal.SIGKILL)
    a.wait(lambda: state() == 1, 10, "the panel"); time.sleep(0.8)
    shot = a.shot(f"panel-{tag}"); b = buttons(shot)
    P(f"  [{tag}] page processes killed {len(procs)} -> state {state()} | Reopen button at {b} | app alive {a.alive()}")
    return shot, b

try:
    if PART in ("reopen", "repeat", "close"):
        a.launch(); A = copy(os.path.join(FX, "plain.pdf"), "rec-a.pdf"); D = copy(os.path.join(FX, "sample.docx"), "rec-b.docx")
        open_tab(A); open_tab(D); show("rec-a.pdf"); ok = draw(); before = tabs(); e0 = engine(); s0 = sha(A)
        P("START: tabs", before, "| rectangle drawn (unsaved):", ok, "| engine", e0)
    if PART == "reopen":
        shot, b = lose("1")
        click((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) if b else a.send("recovery-press reopen")
        a.wait(lambda: state() == 0, 10, "the panel to go")
        a.wait(lambda: (tabs() or []) == before, 30, "the same tabs"); time.sleep(1)
        P("REOPEN (mouse):", "found the button" if b else "BUTTON NOT FOUND, used the driver",
          "| tabs", tabs(), "| Blazor error bar:", a.error_ui_visible(), "| engine same:", engine() == e0)
        show("rec-a.pdf"); mark_mode()
        P("  rec-a.pdf: rectangles", shapes(), "| file untouched:", sha(A) == s0,
          "| Marks card:", a.js("var c=document.querySelector('.card, .rcard'); return c ? c.innerText.replace(/\\s+/g,' ').slice(0,60) : null"))
        show("rec-b.docx"); P("  rec-b.docx: error card", a.js("return [...document.querySelectorAll('.vm-err, .rempty, .rstopped')].filter(e=>e.offsetParent).length"),
          "| status bar:", a.js("var s=document.querySelector('.statusbar, .sbar, footer'); return s ? s.innerText.replace(/\\s+/g,' ').slice(0,80) : null"))
        a.send("open " + A); time.sleep(1); P("  the new page answers: active", a.js("var t=document.querySelector('.rtab.active .rtab-name'); return t && t.textContent"))
    elif PART == "repeat":
        shot1, b = lose("1"); click((b[0] + b[2]) / 2, (b[1] + b[3]) / 2); a.wait(lambda: state() == 0, 10, "the panel to go")
        a.wait(lambda: (tabs() or []) == before, 30, "tabs back"); time.sleep(2)
        shot2, b2 = lose("2")
        cmp = subprocess.run(["python3", "-c", "import sys; from PIL import Image, ImageChops; a=Image.open(sys.argv[1]).convert('L'); b=Image.open(sys.argv[2]).convert('L'); d=ImageChops.difference(a,b).getbbox(); print(d)", shot1, shot2], capture_output=True, text=True).stdout.strip()
        P("REPEAT: second panel differs from the first in", cmp, "| Reopen button first", b, "second", b2, "(screenshots panel-1, panel-2)")
    elif PART == "close":
        shot, b = lose("1")
        cx, cy = (b[2] + 12 + 62, (b[1] + b[3]) / 2) if b else (905, 589)
        click(cx, cy); time.sleep(1.5); a.shot("close-question")
        d = dialogs(); P("CLOSE CHUVADI with an unsaved mark -> question windows:", d, "| alive", a.alive())
        if d:
            i, x, y, w, hh = d[0]
            click(x + w * 5 / 6, y + hh * 0.45); time.sleep(1.5)
            P("  Cancel -> alive", a.alive(), "| question gone:", not dialogs(), "| panel state", state())
            click(cx, cy); time.sleep(1.5); d = dialogs(); i, x, y, w, hh = d[0]
            click(x + w / 2, y + hh * 0.45); time.sleep(3)
            P("  Close and lose the changes -> app ended:", not a.alive(), "| file untouched:", sha(A) == s0)
    elif PART == "hang":
        a.launch(); A = copy(os.path.join(FX, "plain.pdf"), "rec-h.pdf"); open_tab(A); before = tabs()
        procs = webprocs(); P("page processes:", procs)
        for p in procs: os.kill(p, signal.SIGSTOP)
        t0 = time.time(); dt = None
        while time.time() - t0 < 60:
            if state() == 2: dt = time.time() - t0; break
            click(960, 500); a.xdo("click", "5"); time.sleep(1)   # input for WebKit to wait on
        a.shot("not-responding"); P(f"FROZEN: state 2 (isn't responding, Keep waiting) after {dt and round(dt, 1)} s | alive {a.alive()}")
        for p in procs: os.kill(p, signal.SIGCONT)
        time.sleep(1); a.send("recovery-press wait"); time.sleep(2)
        P("  SIGCONT + Keep waiting -> state", state(), "| tabs", tabs(), "same:", tabs() == before, "| pages drawn",
          a.js("return document.querySelectorAll('.rdesk .rpage svg, .rdesk .rpage img, .rdesk .rpage canvas').length"))
    P("LOG: 'Chuvadi error' lines:", h.errors_in_log())
finally:
    P("app alive at end:", a.alive()); a.stop()
