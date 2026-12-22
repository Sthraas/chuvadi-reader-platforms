# Patch 47 on Linux (D-255), Linux Test's own checks; on builds before patch 47 each part shows the old behaviour.
#   m36   keys typed straight after Ctrl F (no pause) all land in the Find box, in order
#   n8    words selected on a page, then Ctrl F: the box is filled with them and they are highlighted (selected), so
#         typing replaces them; Enter on the filled box searches the selection
#   at49  the Find box and the command bar's box don't capitalise, correct or spell-check
#   c36   finding 8: a heavy document read in the engine, scrolled through and closed: the app gives memory back
#         (app RSS before, with it open, and 5/15/30 s after closing)
# Usage: t_patch47.py <p38 fixture dir: big.pdf, plain.pdf> <crash dir> <part>
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
exec(compile(open(os.path.join(HERE, "t_patch38.py")).read().split('\nif PART == "engine":')[0], "t_patch38-helpers", "exec"))
FIND = ("var i=[...document.querySelectorAll('input')].find(i=>i.offsetParent && /Find in/.test(i.placeholder||''));"
        " if(!i) return null; return [i.value, i.selectionStart, i.selectionEnd, document.activeElement===i]")

if PART == "m36":
    a = mk(1)
    try:
        a.launch(); open_tab(a, copy(BIG, "m-a.pdf")); h.focus_main()
        for word in ("topmark", "zephyrine", "Page 12"):
            a.js("var i=[...document.querySelectorAll('input')].find(i=>/Find in/.test(i.placeholder||'')); if(i){i.value=''; i.dispatchEvent(new Event('input',{bubbles:true}));} return 1")
            a.key("Escape"); time.sleep(0.5); h.focus_main()
            a.xdo("key", "ctrl+f"); a.xdo("type", "--delay", "8", word); time.sleep(1.5)
            P(f"typed {word!r} straight after Ctrl F -> box: {a.js(FIND)}")
    finally: fin(a)

elif PART == "n8":
    a = mk(1)
    try:
        a.launch(); open_tab(a, copy(PLAIN, "n-a.pdf")); time.sleep(1)
        ok = a.js("var t=[...document.querySelectorAll('.rpage-wrap[data-page=\"0\"] text')].find(s=>/ROT/.test(s.textContent));"
                  " if(!t) return null; var r=document.createRange(); r.selectNodeContents(t); var s=getSelection(); s.removeAllRanges(); s.addRange(r); return s.toString()")
        P("selected on the page:", ok)
        a.key("ctrl+f"); time.sleep(1.2); P("Ctrl F -> box [value, selStart, selEnd, focused]:", a.js(FIND))
        a.key("Return"); time.sleep(1.5)
        P("  Enter -> count:", a.js("var c=document.querySelector('.find-count, [class*=findcount], [class*=find-count]'); return c ? c.textContent.trim() : null"))
        a.xdo("type", "zz"); time.sleep(0.6); P("  typed 'zz' -> box:", a.js(FIND))
    finally: fin(a)

elif PART == "at49":
    a = mk(1)
    try:
        a.launch(); open_tab(a, copy(PLAIN, "t-a.pdf")); a.key("ctrl+f"); time.sleep(1); a.key("Escape"); time.sleep(0.5)
        a.key("ctrl+k"); time.sleep(1)
        P("boxes:", a.js("return [...document.querySelectorAll('input')].filter(i=>i.offsetParent).map(i=>({ph:i.placeholder, autocapitalize:i.getAttribute('autocapitalize'), autocorrect:i.getAttribute('autocorrect'), spellcheck:i.getAttribute('spellcheck')}))"))
    finally: fin(a)

elif PART == "c36":
    a = mk(1)
    try:
        a.launch(); wait_engine(a, 20); open_tab(a, copy(PLAIN, "c-keep.pdf")); time.sleep(3); r0 = rss(a.proc.pid)
        open_tab(a, copy(os.environ.get("C36_FILE", BIG), "c-heavy.pdf"))
        # As the CI's 36c does (tools/linux/uitest.py): each sheet scrolled into view and waited for until it's drawn
        # (5-7 s a sheet here); scrolling past them faster abandons most draws and counts too little to be heavy.
        drawn = lambda k: a.js(f"var w=document.querySelector('.rpage-wrap[data-page=\"{k}\"]'); return !!(w && w.querySelector('svg, img, canvas'))")
        a.wait(lambda: drawn(0), 40, "sheet 1"); time.sleep(2)
        for k in range(1, 5):
            a.js(f"document.querySelector('.rpage-wrap[data-page=\"{k}\"]').scrollIntoView({{block:'start'}}); return 1")
            a.wait(lambda: drawn(k), 40, f"sheet {k + 1}")
        P("sheets drawn:", [drawn(k) for k in range(5)])
        time.sleep(2); r1 = rss(a.proc.pid); e1 = max([rss(p) or 0 for p, c in children(a.proc.pid) if "ChuvadiReader.E" in c] or [0])
        a.js("var t=[...document.querySelectorAll('.rtab')].find(t=>t.textContent.includes('c-heavy.pdf')); t.querySelector('.rtab-x').click(); return 1")
        after = []
        # A relief can come up to ~30 s after the close (MemoryRelief.MinGap): read at 5-40 s.
        for s in (5, 10, 20, 30, 40):
            time.sleep(s - (after[-1][0] if after else 0)); after.append((s, rss(a.proc.pid)))
        e2 = max([rss(p) or 0 for p, c in children(a.proc.pid) if "ChuvadiReader.E" in c] or [0])
        P(f"app RSS MB: before {r0}, heavy open and scrolled {r1}, after closing {after} | engine {e1} -> {e2}")
        try: P("  relief passes:", a.send("gc-count", timeout=10))
        except Exception as ex: P("  relief passes: ?", ex)
    finally: fin(a)
else:
    P("unknown part", PART)
