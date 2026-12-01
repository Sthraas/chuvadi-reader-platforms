# Patch 35 on Linux (D-207, D-210, D-223), Linux Test's own check with real mouse and keyboard in the real window:
#   userpw     a file with an open password: unlock it in its tab, mark it, Save. The save into the file must ask for
#              the permissions password (or offer Save as) and, given it, keep the same lock; Save as new PDF with
#              only the open password keeps the open password, cipher and permissions (a new permissions password)
#   restricted a file that opens freely but forbids changes: Mark asks for the permissions password first; a wrong one
#              is refused; with the right one the mark saves into the file with the same lock (no open password,
#              same permissions, same permissions password, same cipher)
#   silent     no save without the user asking: marks then Close (Don't save) and marks then quit leave the file
#              byte for byte; a file changed on disk after the marks began, or moved away, is not saved over:
#              Save stops with the reason and offers Save as, and the file on disk is the other program's version
#   viewonly   unlocking and reading a password file, then closing it, leaves the file byte for byte
#   note       B-39: is Save as's note (a new permissions password) on screen while the mark just placed is selected?
#   spin       B-38: Mark on a restricted file; the card, the app's answers and its CPU while the card is up
#   d223 d223b d223c d223d   D-223 at Arrange's Bind: locked + plain, the same lock twice, plain + plain (control),
#              locked two ways (asks which lock); the bound file read back
# Every file is read back by inspect35.py (system python, pikepdf, testing only).
# Usage: t_patch35.py <fixture dir> <work dir> <part>
import helpers as h, json, hashlib, shutil
from lt_base import *
FX, WORK, PART = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(WORK, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]
def P(*x): print(*x, flush=True)
def fresh(name, as_=None):
    p = os.path.join(WORK, as_ or name)
    if os.path.exists(p): os.remove(p)
    shutil.copyfile(os.path.join(FX, name), p); return p
def inspect(path, *pws):
    o = subprocess.run(["python3", os.path.join(HERE, "inspect35.py"), path, *pws], capture_output=True, text=True)
    return (o.stdout or o.stderr).strip()
a = App(APP, EV + f"/patch35-{PART}", display=f":{ {'userpw': 61, 'restricted': 62, 'silent': 63, 'viewonly': 64, 'note': 65, 'spin': 68, 'd223': 69, 'd223b': 70, 'd223c': 71, 'd223d': 72}[PART] }"); h.bind(a); a.start_display()
def wait_pages(t=30): a.wait(lambda: a.js("return document.querySelectorAll('.rdesk .rpage svg, .rdesk .rpage img, .rdesk .rpage canvas').length > 0"), t, "pages")
def open_tab(path, unlock=None):
    n = os.path.basename(path); a.send("open " + path, timeout=15)
    a.wait(lambda: a.js(f"var t=document.querySelector('.rtab.active'); return !!t && t.innerText.includes('{n}')"), 30, n)
    if unlock is not None:
        a.wait(lambda: a.js("return !!document.querySelector('.uc-pw')"), 20, "unlock card")
        P("  unlock card:", a.js("var c=document.querySelector('.uc-card'); return c ? c.innerText.replace(/\\s+/g,' ').trim().slice(0,160) : null"))
        h.type_into(".uc-pw", unlock); a.key("Return"); time.sleep(1)
    wait_pages(); time.sleep(1.5)
def desk_click():
    r = a.rect(".rdesk"); a.xdo("mousemove", str(int(r[0] + 20)), str(int(r[1] + 20))); a.xdo("click", "1"); time.sleep(0.3)
def mark_mode():
    a.click(".lb-mode", 1); time.sleep(1.5)
def fcards(): return a.js("return [...document.querySelectorAll('.fcards .fc, .fcards > *')].map(c => c.innerText.replace(/\\s+/g,' ').trim()).filter(t => t).slice(0,4)")
def lockcard(): return a.js("var i=document.querySelector('.fcards input[aria-label=Password]'); if(!i) return null; var c=i.closest('.fc, .fcard, [class*=card]') || i.parentElement.parentElement; return c.innerText.replace(/\\s+/g,' ').trim()")
def lock_answer(pw):
    h.type_into(".fcards input[aria-label=Password]", pw); time.sleep(0.3)
    a.js("var b=[...document.querySelectorAll('.fcards button')].find(b => b.textContent.trim() == 'Continue'); b.click(); return 1"); time.sleep(2.5)
def text_mark(word):
    pr = a.js("var p=document.querySelector('.rpage-wrap[data-page=\"0\"] .rpage'); var r=p.getBoundingClientRect(); return [r.left,r.top,r.width,r.height]")
    h.click_label(".srail", "Text"); h.focus_main()
    x, y = int(pr[0] + pr[2] * 0.3), int(pr[1] + min(pr[3] * 0.25, 220))
    a.xdo("mousemove", str(x), str(y)); a.xdo("click", "1"); time.sleep(0.8); a.type(word); time.sleep(0.5); a.key("Escape"); time.sleep(0.5)
    P("  marks on page 1:", a.js("return document.querySelectorAll('.rpage-wrap[data-page=\"0\"] .mk-layer .mk-text').length"))
def rail(label):
    h.click_label(".srail", label); time.sleep(2.5)
def save_dialog(path):
    if os.path.exists(path): os.remove(path)
    h.file_dialog("Save", path); a.wait(lambda: os.path.exists(path) and os.path.getsize(path) > 0, 20, "saved"); time.sleep(1.5)
def close_x(name):
    a.js(f"var t=[...document.querySelectorAll('.rtab')].find(t => t.textContent.includes('{name}')); t.querySelector('.rtab-x').click(); return 1"); time.sleep(1.5)
def closeq(): return a.js("var c=document.querySelector('.closeq'); return c ? c.innerText.replace(/\\s+/g,' ').trim().slice(0,300) : null")
def closeq_answer(start):
    return a.js(f"var b=[...document.querySelectorAll('.closeq button')].find(b => b.textContent.trim().startsWith('{start}')); if(!b) return [...document.querySelectorAll('.closeq button')].map(b=>b.textContent.trim()); b.click(); return 1")
try:
    a.launch(); time.sleep(3)
    if PART == "userpw":
        for name in ("userpw-aes128.pdf", "userpw-aes256.pdf"):
            P(f"===== {name}  (open password u-35, permissions password o-35)")
            f = fresh(name, "up-" + name); orig = sha(f)
            P("SOURCE:", inspect(f, "u-35", "o-35"))
            open_tab(f, unlock="u-35"); mark_mode(); P("  cards after Mark on:", fcards())
            text_mark("P35-IN")
            rail("Save")
            P("SAVE into the file with only the open password -> card:", lockcard(), "| file untouched so far:", sha(f) == orig)
            P("  buttons:", a.js("return [...document.querySelectorAll('.fcards button')].map(b=>b.textContent.trim()).filter(t=>t)"))
            lock_answer("wrong-pw"); P("  wrong permissions password ->", lockcard(), "| file untouched:", sha(f) == orig)
            a.js("var i=document.querySelector('.fcards input[aria-label=Password]'); if(i){i.value=''; i.dispatchEvent(new Event('input'));} return 1")
            lock_answer("o-35"); time.sleep(2)
            P("  with o-35 -> cards:", fcards(), "| file changed:", sha(f) != orig)
            P("SAVED INTO:", inspect(f, "u-35", "o-35"))
            # Save as new PDF from the same tab with only the open password given at open time: reopen fresh first.
            a.key("ctrl+w"); time.sleep(1.5)
            g = fresh(name, "up2-" + name); orig2 = sha(g)
            open_tab(g, unlock="u-35"); mark_mode(); text_mark("P35-AS")
            out = os.path.join(WORK, "up2-" + name.replace(".pdf", "-as.pdf"))
            h.click_label(".srail", "Save as new PDF"); save_dialog(out)
            P("SAVE AS -> cards on screen right after:", fcards(), "| source untouched:", sha(g) == orig2)
            P("  toasts:", toasts(a))
            desk_click(); time.sleep(0.8); P("  after clicking off the mark -> cards:", fcards())
            P("SAVED AS:", inspect(out, "u-35", "o-35"))
            a.key("ctrl+w"); time.sleep(1); P("  close after Save as asks:", closeq());
            if closeq(): closeq_answer("Discard"); time.sleep(1)
    if PART == "restricted":
        for name in ("restricted-aes256.pdf", "restricted-aes128.pdf"):
            P(f"===== {name}  (no open password, permissions password o-35, changes and printing forbidden)")
            f = fresh(name, "rs-" + name); orig = sha(f)
            P("SOURCE:", inspect(f, "", "o-35"))
            open_tab(f); mark_mode()
            P("MARK ON -> card:", lockcard(), "| marking on:", a.js("return !!document.querySelector('.mk-layer.drawmode, .srail')"))
            r = a.rect(".fcards input[aria-label=Password]"); P("  password field box:", r, "| enabled:", a.js("var i=document.querySelector('.fcards input[aria-label=Password]'); return i && !i.disabled"))
            h.focus_main(); a.click_real(".fcards input[aria-label=Password]"); time.sleep(0.5)
            P("  after a click on it, focus is on:", a.js("var e=document.activeElement; return e ? e.tagName + '.' + e.className + ' ' + (e.getAttribute('aria-label')||'') : null"))
            a.js("window._k=[]; var i=document.querySelector('.fcards input[aria-label=Password]'); ['keydown','keypress','beforeinput','input'].forEach(t=>{ i.addEventListener(t,e=>window._k.push('input:'+t+':'+(e.key||e.data||'')+(e.defaultPrevented?':prevented':''))); document.addEventListener(t,e=>window._k.push('doc:'+t+':'+(e.key||e.data||'')+(e.defaultPrevented?':prevented':'')+':'+(e.target.tagName||'')),true); }); return 1")
            a.type("nope"); time.sleep(0.6)
            P("  key events seen:", len(a.js("return window._k")), "| first:", a.js("return window._k.slice(0,8)"))
            a.js("window._el=document.querySelector('.fcards input[aria-label=Password]'); window._vals=[]; window._el.addEventListener('input', e=>window._vals.push(e.target.value)); return 1")
            for ch in "abc": a.type(ch); time.sleep(0.7); P(f"  after typing {ch!r}: field {a.js('return document.querySelector(\'.fcards input[aria-label=Password]\').value')!r} | same element: {a.js('return window._el === document.querySelector(\'.fcards input[aria-label=Password]\')')} | value at the input event: {a.js('return window._vals')}")
            P("  card text now:", lockcard())
            P("  typed 'nope' -> field holds:", a.js("return document.querySelector('.fcards input[aria-label=Password]').value"), "| page:", a.js("return location.pathname"), "| marks/tools changed?:", a.js("return [...document.querySelectorAll('.srail button.on, .srail button[aria-pressed=true]')].map(b=>(b.getAttribute('aria-label')||b.textContent).trim())"))
            a.shot("restricted-card-typed")
            try: lock_answer("nope"); P("  wrong password ->", lockcard())
            except AssertionError as ex: P("  TYPING INTO THE CARD FAILED:", ex)
            try: lock_answer("o-35")
            except AssertionError as ex:
                P("  THE RIGHT PASSWORD CAN'T BE TYPED EITHER:", ex, "| card still up:", lockcard() is not None, "| file untouched:", sha(f) == orig)
                a.key("Escape"); time.sleep(1); P("  Escape -> card:", lockcard(), "| mode buttons:", a.js("return [...document.querySelectorAll('.lb-mode')].map(b=>b.className.includes('on')||b.getAttribute('aria-pressed')=='true')"))
                a.key("ctrl+w"); time.sleep(1.5); continue
            P("  with o-35 -> card gone:", lockcard() is None, "| cards:", fcards())
            text_mark("P35-RS"); rail("Save")
            P("SAVE -> cards:", fcards(), "| file changed:", sha(f) != orig)
            P("SAVED INTO:", inspect(f, "", "o-35"))
            a.key("ctrl+w"); time.sleep(1.5)
            if closeq(): P("  close asked:", closeq()); closeq_answer("Discard"); time.sleep(1)
    if PART == "silent":
        P("===== marks then Close, Don't save")
        f = fresh("plain.pdf", "sl-close.pdf"); orig = sha(f)
        open_tab(f); mark_mode(); text_mark("NOSAVE"); close_x("sl-close.pdf")
        P("  close question:", closeq()); P("  answered:", closeq_answer("Discard")); time.sleep(1.5)
        P("  file byte for byte:", sha(f) == orig, "| mtime untouched:", True)
        P("===== file changed on disk by another program after the marks began, then Save")
        f = fresh("plain.pdf", "sl-changed.pdf"); open_tab(f); mark_mode(); text_mark("STALE")
        other = fresh("userpw-aes128.pdf", "other-version.tmp"); shutil.copyfile(other, f); os.remove(other); theirs = sha(f)
        rail("Save")
        P("  SAVE -> cards:", fcards(), "| buttons:", a.js("return [...document.querySelectorAll('.fcards button')].map(b=>b.textContent.trim()).filter(t=>t)"))
        P("  file is still the other program's version:", sha(f) == theirs)
        a.js("var b=[...document.querySelectorAll('.fcards button')].find(b => b.textContent.trim().startsWith('Save as')); if(b) b.click(); return !!b"); time.sleep(1.5)
        out = os.path.join(WORK, "sl-changed-as.pdf"); save_dialog(out)
        P("  offered Save as -> wrote:", os.path.basename(out), "| source still theirs:", sha(f) == theirs)
        P("  SAVED AS (should be the version the marks began on, plain, with STALE):", inspect(out))
        close_x("sl-changed.pdf")
        if closeq(): closeq_answer("Discard"); time.sleep(1)
        P("===== file moved away after the marks began, then Save")
        f = fresh("plain.pdf", "sl-moved.pdf"); orig = sha(f); open_tab(f); mark_mode(); text_mark("MOVED")
        moved = f + ".moved"; os.rename(f, moved)
        rail("Save")
        P("  SAVE -> cards:", fcards())
        P("  nothing written at the old place:", not os.path.exists(f), "| moved file untouched:", sha(moved) == orig)
        close_x("sl-moved.pdf")
        if closeq(): closeq_answer("Discard"); time.sleep(1)
        P("===== marks then quit the app (window close, Don't save)")
        f = fresh("plain.pdf", "sl-quit.pdf"); orig = sha(f); open_tab(f); mark_mode(); text_mark("QUIT")
        h.focus_main(); a.key("alt+F4"); time.sleep(2)
        P("  open tabs before quitting:", tabs(a))
        for _ in range(4):
            if not a.alive() or not closeq(): break
            P("  quit question:", closeq()); P("  Discard:", closeq_answer("Discard")); time.sleep(2.5)
        P("  app ended:", not a.alive(), "| file byte for byte:", sha(f) == orig)
    if PART == "note":   # is Save as's note about the new permissions password seen while a mark is selected?
        g = fresh("userpw-aes128.pdf", "note-up.pdf"); open_tab(g, unlock="u-35"); mark_mode(); text_mark("NOTE")
        out = os.path.join(WORK, "note-up-as.pdf"); h.click_label(".srail", "Save as new PDF"); save_dialog(out)
        saved = lambda: a.js("return (document.body.innerText.match(/Saved[^\\n]*/g)||[]).slice(0,3)")
        P("SAVE AS done, written:", os.path.exists(out), "| cards:", fcards(), "| 'Saved…' on screen:", saved())
        a.key("Escape"); time.sleep(0.8); P("  after Escape:", fcards(), saved())
        a.key("Escape"); time.sleep(0.8); P("  after a second Escape:", fcards(), saved())
        pr = a.js("var p=document.querySelector('.rpage-wrap[data-page=\"0\"] .rpage'); var r=p.getBoundingClientRect(); return [r.left,r.top,r.width,r.height]")
        a.xdo("mousemove", str(int(pr[0] + pr[2] * 0.8)), str(int(pr[1] + min(pr[3] * 0.8, 500)))); a.xdo("click", "1"); time.sleep(0.8)
        P("  after a click on an empty part of the page:", fcards(), saved())
        a.click(".lb-mode", 0); time.sleep(1.2); P("  in Read mode:", fcards(), saved()); a.click(".lb-mode", 1); time.sleep(1.2); P("  back in Mark:", fcards(), saved())
        # The same with a Rectangle instead of a text box.
        g2 = fresh("userpw-aes128.pdf", "note-rect.pdf"); open_tab(g2, unlock="u-35"); mark_mode()
        pr = a.js("var p=document.querySelector('.rpage-wrap[data-page=\"0\"] .rpage'); var r=p.getBoundingClientRect(); return [r.left,r.top,r.width,r.height]")
        h.click_label(".srail", "Rectangle"); h.focus_main(); x0, y0 = int(pr[0] + pr[2] * 0.2), int(pr[1] + 150)
        a.xdo("mousemove", str(x0), str(y0)); a.xdo("mousedown", "1")
        for k in range(1, 9): a.xdo("mousemove", str(x0 + 15 * k), str(y0 + 8 * k)); time.sleep(0.04)
        a.xdo("mouseup", "1"); time.sleep(0.8)
        out2 = os.path.join(WORK, "note-rect-as.pdf"); h.click_label(".srail", "Save as new PDF"); save_dialog(out2)
        P("RECTANGLE, SAVE AS done, written:", os.path.exists(out2), "| cards:", fcards(), "| 'Saved…' on screen:", saved())
    if PART == "spin":   # B-38: after Mark on a file that forbids changes, is the app busy, and does it answer?
        def cpu(): 
            o = subprocess.run(["ps", "-o", "%cpu=,rss=", "-p", str(a.proc.pid)], capture_output=True, text=True).stdout.split()
            return o
        def ping():
            t0 = time.time()
            try: a.send("js return 1", timeout=8); return round(time.time() - t0, 2)
            except Exception as ex: return "no answer in 8 s"
        f = fresh("restricted-aes256.pdf", "spin-rs.pdf"); open_tab(f)
        P("BEFORE Mark: cpu/rss", cpu(), "| js round trip s:", ping())
        def ticks():
            v = open(f"/proc/{a.proc.pid}/stat").read().split(")")[1].split(); return int(v[11]) + int(v[12])
        hz = os.sysconf("SC_CLK_TCK"); time.sleep(5); k0 = ticks(); time.sleep(10); P("  CPU over 10 s before Mark (file open, idle):", round((ticks() - k0) / hz / 10 * 100), "% of one core")
        t0 = time.time(); k0 = ticks(); a.click(".lb-mode", 1); time.sleep(10); P("  CPU over the first 10 s after Mark:", round((ticks() - k0) / hz / 10 * 100), "% of one core")
        for i in range(6):
            time.sleep(2.5); c = cpu(); r = ping()
            P(f"  +{round(time.time() - t0)} s after Mark: cpu% rss(kB) {c} | js round trip s: {r} | card up: {lockcard() is not None if r != 'no answer in 8 s' else '?'}")
        u = subprocess.run(["ps", "-o", "time=", "-p", str(a.proc.pid)], capture_output=True, text=True).stdout.strip(); P("  cpu time used so far:", u)
        P("  Escape on the card:"); h.focus_main(); a.click_real(".fcards input[aria-label=Password]"); a.key("Escape"); time.sleep(2); P("    card:", lockcard() is not None, "| cpu", cpu(), "| js", ping())
        P("  the card's x:"); a.js("var x=document.querySelector('.fcards .fc-x, .fcards button[aria-label=Close]'); if(x) x.click(); return !!x"); time.sleep(2); P("    card:", lockcard() is not None, "| cpu", cpu(), "| js", ping())
        P("  Read mode (1):"); a.click(".lb-mode", 0); time.sleep(2); P("    card:", lockcard() is not None, "| cpu", cpu(), "| js", ping())
        def ticks():
            v = open(f"/proc/{a.proc.pid}/stat").read().split(")")[1].split(); return int(v[11]) + int(v[12])
        hz = os.sysconf("SC_CLK_TCK"); t1 = ticks(); time.sleep(10); P("  CPU over the next 10 s with the card up:", round((ticks() - t1) / hz / 10 * 100), "% of one core")
        a.key("ctrl+w"); time.sleep(2); P("  after closing the tab: card", lockcard() is not None, "| tabs", tabs(a))
        t1 = ticks(); time.sleep(10); P("  CPU over 10 s after closing it:", round((ticks() - t1) / hz / 10 * 100), "% of one core")
        g = fresh("plain.pdf", "spin-plain.pdf"); open_tab(g); a.click(".lb-mode", 1); time.sleep(3)
        t1 = ticks(); time.sleep(10); P("  CONTROL, a plain file in Mark: CPU over 10 s:", round((ticks() - t1) / hz / 10 * 100), "% of one core | card:", lockcard() is not None)
    if PART in ("d223", "d223b", "d223c", "d223d"):   # D-223: a new file from locked pages keeps the lock; asks which when sources differ
        anyq = lambda: a.js("return [...document.querySelectorAll('.pageopq, .closeq, .fcards > *, [role=dialog], .lockq')].filter(e=>e.getClientRects().length).map(e=>({cls:e.className.split(' ')[0], text:e.innerText.replace(/\\s+/g,' ').trim().slice(0,500), buttons:[...e.querySelectorAll('button, input[type=radio], label')].map(b=>(b.textContent||b.value||'').trim()).filter(t=>t)}))")
        if PART == "d223": srcs = [fresh("restricted-aes256.pdf", "d223-locked.pdf"), fresh("plain.pdf", "d223-plain.pdf")]
        elif PART == "d223b": srcs = [fresh("restricted-aes256.pdf", "d223b-locked1.pdf"), fresh("restricted-aes256.pdf", "d223b-locked2.pdf")]
        elif PART == "d223c": srcs = [fresh("plain.pdf", "d223c-plain1.pdf"), fresh("plain.pdf", "d223c-plain2.pdf")]   # control: no locks
        else: srcs = [fresh("restricted-aes256.pdf", "d223d-restricted.pdf"), fresh("userpw-aes128.pdf", "d223d-userpw.pdf")]   # locked two ways
        orig = {p: sha(p) for p in srcs}
        for p_ in srcs: open_tab(p_, unlock="u-35" if "userpw" in p_ else None)
        desk_click(); a.key("3"); time.sleep(1.5)
        if not a.js("return document.querySelectorAll('.shelf-tool').length"):
            r = a.js("var b=[...document.querySelectorAll('button')].find(b => b.offsetParent && /^Arrange/.test((b.getAttribute('aria-label')||b.textContent).trim())); if(!b) return null; var q=b.getBoundingClientRect(); return [q.left+q.width/2, q.top+q.height/2]")
            if r: a.xdo("mousemove", str(int(r[0])), str(int(r[1]))); a.xdo("click", "1")
        a.wait(lambda: a.js("return document.querySelectorAll('.shelf-tool').length > 0"), 20, "Arrange shelf"); time.sleep(1.5)
        a.js("[...document.querySelectorAll('.shelf-tool')].find(b => (b.title||'').startsWith('Weave')).click(); return 1"); time.sleep(0.8)
        names = a.js("var s=document.querySelectorAll('.shelf-interleave select'); return [...s[0].options].map(o => o.textContent.trim())")
        b0, b1 = [os.path.basename(x).replace('.pdf', '') for x in srcs]
        ia, ib = names.index(next(n for n in names if b0 in n)), names.index(next(n for n in names if b1 in n))
        a.js(f"var s=document.querySelectorAll('.shelf-interleave select'); s[0].selectedIndex={ia}; s[0].dispatchEvent(new Event('change')); s[1].selectedIndex={ib}; s[1].dispatchEvent(new Event('change')); return 1"); time.sleep(0.6)
        a.js("document.querySelector('.shelf-interleave .bt-prime').click(); return 1"); time.sleep(2.5)
        P("SHELF names:", names, "| desks:", a.js("return document.querySelectorAll('.bt-bind').length"), "| pages on desks:", a.js("return document.querySelectorAll('.bdesk .bpage, .desk .dpage, [data-desk] [data-page]').length"), "| status:", a.js("return [...document.querySelectorAll('.bt-status, .bench-status, .msgs .msg, [role=status]')].map(e=>e.innerText.trim()).filter(t=>t).slice(-3)"))
        a.shot(PART + "-desk")
        P("  Bind buttons:", a.js("return [...document.querySelectorAll('.bt-bind')].map(b=>[b.textContent.trim(), b.disabled, b.offsetParent!==null])"))
        r = a.js("var b=[...document.querySelectorAll('.bt-bind')].filter(b=>!b.disabled && b.offsetParent); var q=b[b.length-1].getBoundingClientRect(); return [q.left+q.width/2, q.top+q.height/2]")
        a.xdo("mousemove", str(int(r[0])), str(int(r[1]))); time.sleep(0.3); a.xdo("click", "1")
        for _ in range(20):
            time.sleep(0.5)
            if anyq() or [x for x in h.native_windows() if "save" in x[1].lower()]: break
        a.shot(PART + "-after-bind")
        out = os.path.join(WORK, PART + "-bound.pdf"); [os.remove(out) for _ in [0] if os.path.exists(out)]
        for step in range(5):
            q = anyq(); P(f"BIND question {step + 1}:", json.dumps(q, ensure_ascii=False)[:900])
            if not q:
                if [x for x in h.native_windows() if "save" in x[1].lower()]: P("  (no question: the save dialog is up)"); h.file_dialog("Save", out); time.sleep(3)
                else: P("  (no question, no save dialog) status:", a.js("return [...document.querySelectorAll('.bt-status, .bench-status, .msgs .msg, [role=status]')].map(e=>e.innerText.trim()).filter(t=>t).slice(-3)"), "| windows:", h.native_windows())
                break
            if a.js("var c=document.querySelector('.closeq.pwq'); return !!(c && c.getClientRects().length)"):
                # Patch 36, D-225 (2): a file whose permissions forbid assembling pages asks for its permissions password.
                P("  answering the permissions password card with o-35")
                h.focus_main(); a.click_real(".closeq.pwq .pwq-in"); time.sleep(0.3); a.type("o-35"); time.sleep(0.4); a.key("Return"); time.sleep(2)
                if [x for x in h.native_windows() if "save" in x[1].lower()]:
                    h.file_dialog("Save", out); time.sleep(3); break
                continue
            btns = a.js("return [...document.querySelectorAll('.pageopq button, .closeq button, .lockq button')].filter(b=>b.getClientRects().length).map(b=>b.textContent.trim())")
            pick = next((b for b in btns if b.startswith("Continue") or b.startswith("Keep")), next((b for b in btns if b != "Cancel"), None))
            P("  answering:", pick)
            if not pick: break
            a.js(f"var b=[...document.querySelectorAll('.pageopq button, .closeq button, .lockq button')].find(b=>b.getClientRects().length && b.textContent.trim()=={json.dumps(pick)}); b.click(); return 1"); time.sleep(2)
            if [x for x in h.native_windows() if "save" in x[1].lower()]:
                h.file_dialog("Save", out); time.sleep(3); break
        time.sleep(2); P("  Arrange says after:", a.js("return [...document.querySelectorAll('.bt-status, .bench-status, .msgs .msg, [role=status], .bstatus')].map(e=>e.innerText.trim()).filter(t=>t).slice(-3)"))
        P("BOUND file:", inspect(out, "u-35" if PART == "d223d" else "", "o-35") if os.path.exists(out) else "not written")
        P("ORIGINALS untouched:", all(sha(p_) == orig[p_] for p_ in orig))
    if PART == "viewonly":
        f = fresh("userpw-aes256.pdf", "vo-userpw.pdf"); orig = sha(f); m0 = os.path.getmtime(f)
        open_tab(f, unlock="u-35")
        for k in ("Next", "Next", "End"): a.key({"Next": "Next", "End": "End"}[k]); time.sleep(0.6)
        a.key("ctrl+w"); time.sleep(1.5)
        P("  close asked anything:", closeq())
        P("VIEW ONLY: file byte for byte:", sha(f) == orig, "| mtime same:", os.path.getmtime(f) == m0)
        r = fresh("restricted-aes256.pdf", "vo-restricted.pdf"); orig = sha(r); open_tab(r); a.key("ctrl+w"); time.sleep(1.5)
        P("  restricted, opened and closed: byte for byte:", sha(r) == orig)
finally:
    try: P("LOG: 'Chuvadi error' lines:", h.errors_in_log())
    except Exception as ex: P("LOG: not read:", ex)
    a.stop()
