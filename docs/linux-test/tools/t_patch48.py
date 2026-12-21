# Patch 48 on Linux, Linux Test's own checks; on builds before patch 48 each part shows the old behaviour.
#   wt40  Find opened again shows the last search's words highlighted (selected), so typing replaces them and
#         Enter searches again: in a PDF's Find and in a viewer's (Word)
#   (36c, the memory relief after closing a heavy drawing: t_patch47.py c36 with C36_FILE=<make-heavy-pdfs cad.pdf>)
# Usage: t_patch48.py <p38 fixture dir: big.pdf, plain.pdf> <crash dir> <part>
#   env W40_DOCX: a .docx with the word "docx" in it (default /home/claude/mk/bl67w/link-out.docx, from mkfx_all.py)
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
exec(compile(open(os.path.join(HERE, "t_patch38.py")).read().split('\nif PART == "engine":')[0], "t_patch38-helpers", "exec"))
FIND = ("var i=[...document.querySelectorAll('input')].find(i=>i.offsetParent && /Find/.test(i.placeholder||''));"
        " if(!i) return null; return [i.placeholder, i.value, i.selectionStart, i.selectionEnd, document.activeElement===i]")
COUNT = ("var c=document.querySelector('.find-count, [class*=findcount], [class*=find-count]');"
         " return c ? c.textContent.trim() : null")

def again(a, label, word):
    a.key("ctrl+f"); time.sleep(1.2); a.xdo("type", "--delay", "20", word); time.sleep(0.6); a.key("Return"); time.sleep(1.5)
    P(f"[{label}] searched {word!r}: box {a.js(FIND)} | count {a.js(COUNT)}")
    a.key("Escape"); time.sleep(0.8); h.focus_main()
    a.key("ctrl+f"); time.sleep(1.2)
    P(f"[{label}] Find opened again -> box [placeholder, value, selStart, selEnd, focused]: {a.js(FIND)}")
    a.key("Return"); time.sleep(1.5); P(f"[{label}]   Enter -> count {a.js(COUNT)}")
    a.xdo("type", "zz"); time.sleep(0.6); P(f"[{label}]   typed 'zz' -> box {a.js(FIND)}")
    a.key("Escape"); time.sleep(0.8)

if PART == "wt40":
    a = mk(1)
    try:
        a.launch(); open_tab(a, copy(PLAIN, "w-a.pdf")); time.sleep(1); h.focus_main()
        again(a, "PDF", "ROT")
        send_open(a, copy(os.environ.get("W40_DOCX", "/home/claude/mk/bl67w/link-out.docx"), "w-b.docx"))
        a.wait(lambda: active(a) == "w-b.docx", 30, "docx tab")
        a.wait(lambda: a.js("return /docx test page/.test(document.body.innerText)"), 30, "docx text"); time.sleep(1); h.focus_main()
        again(a, "Word", "docx")
    finally: fin(a)
