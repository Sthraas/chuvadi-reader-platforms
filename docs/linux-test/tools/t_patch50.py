# Patch 50 on Linux, Linux Test's own checks; on builds before patch 50 each part shows the old behaviour.
#   at56     D-262: an empty file says "This file is empty", a file with no %PDF header "This isn't a PDF", both with
#            only Close; a damaged PDF (cut short) keeps Try to repair
#   del      D-264 (1): in Mark, Del removes the selected mark and Ctrl+Z brings it back; Backspace too
#   measure  D-263 (2): the Measure card says "Click two points on the page to measure."
#   missing  Arun's 22 Dec (B): with the engine missing, reading still works and one bar says the protected reader is
#            missing. Run it twice: APP=<build> (no bar) and APP=<copy of the build without ChuvadiReader.Engine*>.
# Usage: t_patch50.py <p38 fixture dir: plain.pdf> <crash dir> <part>
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
exec(compile(open(os.path.join(HERE, "t_patch38.py")).read().split('\nif PART == "engine":')[0], "t_patch38-helpers", "exec"))
CARD = ("return document.body.innerText.split('\\n').map(l=>l.trim())"
        ".filter(l=>/empty|isn.t a PDF|damaged|couldn.t|can.t be read|repair/i.test(l) && l.length < 200).slice(0,4)")
BTNS = ("return [...document.querySelectorAll('button')].filter(b=>b.offsetParent && /repair|close|try/i.test(b.innerText))"
        ".map(b=>b.innerText.trim()).filter((t,i,a)=>a.indexOf(t)==i)")

def open_any(a, path):
    n = os.path.basename(path); send_open(a, path)
    a.wait(lambda: active(a) == n, 30, n); time.sleep(3)

if PART == "at56":
    W = "/home/claude/mk/p50"; os.makedirs(W, exist_ok=True)
    empty = os.path.join(W, "empty.pdf"); open(empty, "wb").close()
    notpdf = os.path.join(W, "notpdf.pdf"); open(notpdf, "w").write("Hello, this is plain text, not a PDF.\n" * 20)
    src = open(PLAIN, "rb").read(); cut = os.path.join(W, "cut.pdf"); open(cut, "wb").write(src[: len(src) // 2])
    a = mk(1)
    try:
        a.launch()
        for f in (empty, notpdf, cut):
            open_any(a, f)
            P(f"{os.path.basename(f)} ({os.path.getsize(f)} bytes): cards {a.js(CARD)} | buttons {a.js(BTNS)}")
    finally: fin(a)

if PART in ("del", "measure"):
    a = mk(1)
    try:
        a.launch(); open_tab(a, copy(PLAIN, "p50-mark.pdf")); time.sleep(1)
        shapes = lambda: a.js("return document.querySelectorAll('.mk-layer .mk-shape').length")
        if PART == "measure":
            # Measure is a Read tool (key M in Read; the command bar's "Measure" in Mark)
            h.focus_main(); a.key("m"); time.sleep(1.2)
            P("Measure card:", a.js("return document.body.innerText.split('\\n').map(l=>l.trim()).filter(l=>/measure|two points/i.test(l)).slice(0,5)"))
        else:
            if not a.js("return [...document.querySelectorAll('.srail button')].some(b => b.offsetParent && (b.getAttribute('aria-label')||'').startsWith('Rectangle'))"):
                a.click(".lb-mode", 1); time.sleep(1.3)
            h.click_label(".srail", "Rectangle"); h.focus_main()
            pr = a.js("var r=document.querySelector('.rpage-wrap[data-page=\"0\"] .rpage').getBoundingClientRect(); return [r.left,r.top,r.width,r.height]")
            for key in ("Delete", "BackSpace"):
                x, y = int(pr[0] + 120), int(pr[1] + 140); n0 = shapes()
                a.xdo("mousemove", str(x), str(y)); a.xdo("mousedown", "1")
                for i in range(1, 9): a.xdo("mousemove", str(x + 14 * i), str(y + 9 * i)); time.sleep(0.04)
                a.xdo("mouseup", "1"); time.sleep(0.8)
                sel = a.js("return document.querySelectorAll('.mk-layer .mk-shape.selected, .mk-layer .mk-sel, .mk-handles, [class*=handle]').length")
                n1 = shapes(); a.key(key); time.sleep(0.8); n2 = shapes(); a.key("ctrl+z"); time.sleep(0.8); n3 = shapes()
                P(f"[{key}] shapes before draw {n0}, drawn {n1} (selection marks {sel}), after {key} {n2}, after Ctrl+Z {n3}")
                a.key("Escape"); time.sleep(0.3)
    finally: fin(a)

if PART == "missing":
    a = mk(1)
    try:
        app = os.environ.get("APP", "")
        P("engine files in the build:", sorted(f for f in os.listdir(app) if f.startswith("ChuvadiReader.Engine")))
        a.launch(); open_tab(a, copy(PLAIN, "p50-missing.pdf")); time.sleep(3)
        lines = a.js("return document.body.innerText.split('\\n').map(l=>l.trim()).filter(l=>/protected reader|reinstall/i.test(l))")
        P("bar lines:", lines, "| pages drawn:", a.js("return document.querySelectorAll('.rpage-wrap svg, .rpage-wrap img, .rpage-wrap canvas').length"))
    finally: fin(a)
