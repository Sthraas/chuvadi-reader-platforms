# Patch 49 on Linux, Linux Test's own checks (B-49 itself: t_patch48.py wt40's Word part).
#   n9b  N-9 (b), D-259: a Word file's words can be selected with the mouse (drag across the text), and Ctrl F then
#        fills Find with them, selected
# Usage: t_patch49.py <p38 fixture dir> <crash dir> <part>
#   env W40_DOCX: a .docx with "docx test page" in it (default /home/claude/mk/bl67w/link-out.docx, from mkfx_all.py)
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
exec(compile(open(os.path.join(HERE, "t_patch38.py")).read().split('\nif PART == "engine":')[0], "t_patch38-helpers", "exec"))
FIND = ("var i=[...document.querySelectorAll('input')].find(i=>i.offsetParent && /Find/.test(i.placeholder||''));"
        " if(!i) return null; return [i.placeholder, i.value, i.selectionStart, i.selectionEnd]")

if PART == "n9b":
    a = mk(1)
    try:
        a.launch()
        send_open(a, copy(os.environ.get("W40_DOCX", "/home/claude/mk/bl67w/link-out.docx"), "n-b.docx"))
        a.wait(lambda: active(a) == "n-b.docx", 30, "docx tab")
        a.wait(lambda: a.js("return /docx test page/.test(document.body.innerText)"), 30, "docx text"); time.sleep(1)
        # The paragraph holding the words; the drag starts on its first plain run (not the link: dragging a link moves it)
        r = a.js("var p=[...document.querySelectorAll('.dv-sheet p')].find(p=>/docx test page/.test(p.textContent)); if(!p) return null;"
                 " var s=p.querySelector('span.wv-run:not(.wv-link)')||p; var b=s.getBoundingClientRect(), q=p.getBoundingClientRect();"
                 " return [p.className, getComputedStyle(p).webkitUserSelect, b.left, b.top, b.height, q.left + p.scrollWidth]")
        P("paragraph [class, -webkit-user-select, run x, y, h, paragraph end]:", r)
        if r:
            x0, y = int(r[2] + 1), int(r[3] + r[4] / 2); x1 = int(min(r[5], r[2] + 260))
            a.xdo("mousemove", str(x0), str(y)); a.xdo("mousedown", "1"); time.sleep(0.2)
            for x in range(x0, x1, 20): a.xdo("mousemove", str(x), str(y)); time.sleep(0.03)
            a.xdo("mousemove", str(x1), str(y)); time.sleep(0.2); a.xdo("mouseup", "1"); time.sleep(0.6)
            sel = a.js("return String(window.getSelection())")
            P(f"dragged {x0}->{x1} at y {y}: selection {sel!r}")
            a.key("ctrl+f"); time.sleep(1.2)
            P("Ctrl F -> box [placeholder, value, selStart, selEnd]:", a.js(FIND))
    finally: fin(a)
