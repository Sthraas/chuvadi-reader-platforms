# Patch 37 on Linux (WT-34, D-230: on the portal a session file never opens a path). On the desktop nothing should
# change: Arrange's Save session… writes the sources' paths, and Open session… opens the files a session names.
#   session   two PDFs woven onto a desk; Session… → Save session… (GTK dialog); the file read back; the desks
#             cleared by restarting with a fresh profile; Open session… → the same file; desks and pages back.
#             Then a session naming a file that was moved away: it is skipped and said, the rest opens.
# Usage: t_patch37.py <fixture dir> <work dir> <part>
import helpers as h, json, hashlib, shutil
from lt_base import *
FX, WORK, PART = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(WORK, exist_ok=True)
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]
def P(*x): print(*x, flush=True)
def fresh(name, as_):
    p = os.path.join(WORK, as_)
    if os.path.exists(p): os.remove(p)
    shutil.copyfile(os.path.join(FX, name), p); return p
def mk(run):
    # The previous run's Xvfb on :82 must be gone before the next starts, or the new one fails and the app finds no display.
    for _ in range(50):
        if not os.path.exists("/tmp/.X82-lock") and not os.path.exists("/tmp/.X11-unix/X82"): break
        time.sleep(0.2)
    a = App(APP, EV + f"/patch37-{PART}-{run}", display=":82"); h.bind(a); a.start_display(); return a
def open_tab(a, path):
    n = os.path.basename(path); a.send("open " + path, timeout=15)
    a.wait(lambda: a.js(f"var t=document.querySelector('.rtab.active'); return !!t && t.innerText.includes('{n}')"), 30, n)
    a.wait(lambda: a.js("return document.querySelectorAll('.rdesk .rpage svg, .rdesk .rpage img, .rdesk .rpage canvas').length > 0"), 30, "pages"); time.sleep(1.5)
def to_arrange(a):
    r = a.js("var e=document.querySelector('.rdesk') || document.querySelector('main'); var r=e.getBoundingClientRect(); return [r.left, r.top]")
    a.xdo("mousemove", str(int(r[0] + 20)), str(int(r[1] + 20))); a.xdo("click", "1"); time.sleep(0.3)
    h.focus_main(); a.xdo("key", "3"); time.sleep(1.5)
    if not a.js("return location.pathname").startswith("/bench"): a.js("Blazor.navigateTo('/bench'); return 1"); time.sleep(2)
    a.wait(lambda: a.js("return document.querySelectorAll('.shelf-tool, .srail').length > 0"), 20, "Arrange"); time.sleep(1)
def desks(a): return a.js("return [...document.querySelectorAll('.bt-bind')].length")
def desk_pages(a): return a.js("return document.querySelectorAll('.bdesk .bpage, .desk .dpage, [data-desk] [data-page], .bpg').length")
def status(a): return a.js("return [...document.querySelectorAll('.bt-status, .bench-status, .bstatus, .msgs .msg, [role=status]')].map(e=>e.innerText.replace(/\\s+/g,' ').trim()).filter(t=>t).slice(-3)")
def session_menu(a, item):
    h.click_label(".srail", "Session…"); time.sleep(1)
    r = a.js(f"var b=[...document.querySelectorAll('.bench-sessionpop button')].find(b=>b.textContent.includes({json.dumps(item)})); if(!b) return null; if(b.disabled) return 'disabled'; var q=b.getBoundingClientRect(); return [q.left+q.width/2, q.top+q.height/2]")
    P(f"  Session… → {item}:", "found" if isinstance(r, list) else r)
    if isinstance(r, list): a.xdo("mousemove", str(int(r[0])), str(int(r[1]))); time.sleep(0.2); a.xdo("click", "1"); time.sleep(1.5)
if PART == "session":
    s1, s2 = fresh("plain.pdf", "s37-a.pdf"), fresh("plain.pdf", "s37-b.pdf")
    sess = os.path.join(WORK, "s37-session.json"); [os.remove(sess) for _ in [0] if os.path.exists(sess)]
    a = mk(1)
    try:
        a.launch(); time.sleep(3); open_tab(a, s1); open_tab(a, s2); to_arrange(a)
        a.js("[...document.querySelectorAll('.shelf-tool')].find(b => (b.title||'').startsWith('Weave')).click(); return 1"); time.sleep(0.8)
        names = a.js("var s=document.querySelectorAll('.shelf-interleave select'); return [...s[0].options].map(o => o.textContent.trim())")
        ia, ib = names.index(next(n for n in names if "s37-a" in n)), names.index(next(n for n in names if "s37-b" in n))
        a.js(f"var s=document.querySelectorAll('.shelf-interleave select'); s[0].selectedIndex={ia}; s[0].dispatchEvent(new Event('change')); s[1].selectedIndex={ib}; s[1].dispatchEvent(new Event('change')); return 1"); time.sleep(0.6)
        a.js("document.querySelector('.shelf-interleave .bt-prime').click(); return 1"); time.sleep(2.5)
        P("RUN 1: desks:", desks(a), "| status:", status(a))
        session_menu(a, "Save session…"); h.file_dialog("Save", sess); time.sleep(2)
        P("  Save session -> written:", os.path.exists(sess), "| status:", status(a))
        if os.path.exists(sess):
            d = json.load(open(sess)); txt = open(sess).read()
            P("  the file names the sources by path:", s1 in txt, s2 in txt, "| top-level keys:", list(d)[:8] if isinstance(d, dict) else type(d).__name__)
    finally:
        try: P("LOG: 'Chuvadi error' lines:", h.errors_in_log())
        except Exception as ex: P("LOG: not read:", ex)
        a.stop()
    # A fresh profile: no desks, no tabs. Open the session file.
    a = mk(2)
    try:
        a.launch(); time.sleep(3); a.js("Blazor.navigateTo('/bench'); return 1"); time.sleep(2.5)
        P("RUN 2 (fresh profile): desks before:", desks(a))
        session_menu(a, "Open session…"); h.file_dialog("Open", sess); time.sleep(3)
        P("  Open session -> desks:", desks(a), "| status:", status(a))
        P("  sources on the shelf:", a.js("var s=document.querySelectorAll('.shelf-interleave select'); return s.length ? [...s[0].options].map(o=>o.textContent.trim()) : [...document.querySelectorAll('.shelf-file, .shelf-src, .shelf .sname')].map(e=>e.textContent.trim())"))
        a.shot("session-opened")
        # The same session after one of its files was moved away.
        moved = s2 + ".moved"; os.rename(s2, moved)
        session_menu(a, "Open session…"); h.file_dialog("Open", sess); time.sleep(3)
        P("  With s37-b.pdf moved away -> desks:", desks(a), "| status:", status(a))
        os.rename(moved, s2)
        P("  sources untouched:", sha(s1) == sha(os.path.join(FX, "plain.pdf")), sha(s2) == sha(os.path.join(FX, "plain.pdf")))
    finally:
        try: P("LOG: 'Chuvadi error' lines:", h.errors_in_log())
        except Exception as ex: P("LOG: not read:", ex)
        a.stop()
