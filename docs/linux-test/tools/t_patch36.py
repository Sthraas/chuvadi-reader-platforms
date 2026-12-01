# Patch 36 on Linux, Linux Test's own check with real mouse and keyboard in the real window:
#   d225a   D-225 (1): headers and footers held. Protect's stamp card says they come back; Arrange's Footer button
#           and the desk menu's Header / footer are greyed and answer a press with the reason; a watermark still saves
#   merge   D-225 (2) at Tools > Merge: a file whose permissions forbid assembling pages asks for its permissions
#           password first; a wrong one asks again with the reason; Cancel stops with nothing written; the right one
#           goes on and the merged file keeps the source's permissions (read back)
#   split   D-225 (2) at Tools > Split (extract page 1) of the same kind of file
#   bind    D-225 (2) at Arrange's Bind (restricted + plain)
#   wt32    WT-32: Merge with a file still locked by an open password nobody gave stops at once, before any question
#   at33    AT-33: Tamil and emoji in a text mark, Save as new PDF: the refusal shows and no save dialog opens;
#           the same for the stamp's Save as with a Tamil watermark
#   b40     B-40: the Excel sheet pager, the number box and the outline with a hidden sheet (D-214's switch off)
# Every PDF written is read back by inspect35.py (system python, pikepdf, testing only).
# Usage: t_patch36.py <fixture dir> <work dir> <part> [layout.xlsx]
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
a = App(APP, EV + f"/patch36-{PART}", display=f":{ {'d225a': 73, 'merge': 74, 'split': 75, 'bind': 76, 'wt32': 77, 'at33': 78, 'b40': 79, 'b39': 80, 'stampcard': 81}[PART] }"); h.bind(a); a.start_display()
def wait_pages(t=30): a.wait(lambda: a.js("return document.querySelectorAll('.rdesk .rpage svg, .rdesk .rpage img, .rdesk .rpage canvas').length > 0"), t, "pages")
def open_tab(path, unlock=None, pdf=True):
    n = os.path.basename(path); a.send("open " + path, timeout=15)
    a.wait(lambda: a.js(f"var t=document.querySelector('.rtab.active'); return !!t && t.innerText.includes('{n}')"), 30, n)
    if unlock is not None:
        a.wait(lambda: a.js("return !!document.querySelector('.uc-pw')"), 20, "unlock card")
        h.type_into(".uc-pw", unlock); a.key("Return"); time.sleep(1)
    if pdf and unlock != "": wait_pages()
    time.sleep(1.5)
def desk_click():
    r = a.js("var e=document.querySelector('.rdesk') || document.querySelector('main'); var r=e.getBoundingClientRect(); return [r.left, r.top]")
    a.xdo("mousemove", str(int(r[0] + 20)), str(int(r[1] + 20))); a.xdo("click", "1"); time.sleep(0.3)
def key(k): h.focus_main(); a.xdo("key", k); time.sleep(0.8)
def msgs(): return a.js("return [...document.querySelectorAll('.msgs .msg, [class*=toast], [role=status], .tool-status, .tstatus, .bt-status, .bstatus')].map(e => e.innerText.replace(/\\s+/g,' ').trim()).filter(t => t).slice(-4)")
def fcards(): return a.js("return [...document.querySelectorAll('.fcards .fc, .fcards > *')].map(c => c.innerText.replace(/\\s+/g,' ').trim()).filter(t => t).slice(0,4)")
pwq = lambda: a.js("var c=document.querySelector('.closeq.pwq'); return c && c.getClientRects().length ? {title: c.querySelector('.closeq-title').textContent.trim(), text: c.querySelector('.closeq-text').textContent.replace(/\\s+/g,' ').trim(), err: (c.querySelector('.closeq-err')||{}).textContent||null, buttons: [...c.querySelectorAll('button')].map(b => [b.textContent.trim(), b.disabled]), focus: document.activeElement && document.activeElement.classList.contains('pwq-in')} : null")
opcard = lambda: a.js("var c=document.querySelector('.pageopq'); return c && c.getClientRects().length ? {title: c.querySelector('.closeq-title').textContent.trim(), buttons: [...c.querySelectorAll('button')].map(b => b.textContent.trim())} : null")
choiceq = lambda: a.js("var c=document.querySelector('.choiceq'); return c && c.getClientRects().length ? c.innerText.replace(/\\s+/g,' ').trim().slice(0,300) : null")
def save_up(): return [x for x in h.native_windows() if "save" in x[1].lower()]
def pw_answer(pw):
    # Typed with the real keyboard into the card's field (focus starts there), then Return.
    h.focus_main(); a.click_real(".closeq.pwq .pwq-in"); time.sleep(0.3)
    a.key("ctrl+a"); a.key("BackSpace"); a.type(pw); time.sleep(0.5)
    P("    field holds", len(a.js("return document.querySelector('.closeq.pwq .pwq-in').value")), "characters | Continue enabled:", a.js("var b=[...document.querySelectorAll('.closeq.pwq button')].find(b=>b.textContent.trim()=='Continue'); return b && !b.disabled"))
    a.key("Return"); time.sleep(2)
def btn_click(scope, text):
    return a.js(f"var b=[...document.querySelectorAll('{scope} button')].find(b => b.getClientRects().length && b.textContent.trim().startsWith({json.dumps(text)})); if(!b) return null; b.click(); return 1")
def walk_questions(out, max_steps=6):
    """Answer what comes after the password: the page-operation question (Continue), D-223's lock choice (the first),
    then the save dialog."""
    for step in range(max_steps):
        time.sleep(1)
        if save_up(): P("  save dialog up"); h.file_dialog("Save", out); time.sleep(3); return True
        if pwq(): P("  password card again:", json.dumps(pwq())); return False
        if opcard(): P("  page-operation question:", opcard()["title"]); btn_click(".pageopq", "Continue"); continue
        if choiceq(): P("  lock choice:", choiceq()); a.js("var c=document.querySelector('.choiceq'); var r=c.querySelector('input[type=radio]'); if(r) r.click(); var b=[...c.querySelectorAll('button')].find(b=>b.getClientRects().length && b.textContent.trim()!='Cancel'); if(b) b.click(); return 1"); continue
    P("  nothing more came up | messages:", msgs()); return False
try:
    a.launch(); time.sleep(3)
    if PART == "d225a":
        f = fresh("plain.pdf", "hf-plain.pdf"); open_tab(f); desk_click(); key("4"); time.sleep(0.8)
        h.click_label(".srail", "Stamp"); time.sleep(1.5)
        P("PROTECT stamp card, Header / footer part:", a.js("var c=[...document.querySelectorAll('.fcards .fc, .fcards > *')].find(c=>c.innerText.includes('Header')); if(!c) return null; var t=c.innerText; return t.slice(t.indexOf('Header / footer'), t.indexOf('Header / footer') + 200).replace(/\\s+/g,' ')"))
        P("  header/footer fields or switches in the card:", a.js("return [...document.querySelectorAll('.fcards label.fc-toggle')].map(l=>l.textContent.trim()).filter(t=>/Header|Footer/.test(t))"))
        h.type_into(".fcards input[placeholder^='Watermark']", "DRAFT-36"); time.sleep(1)
        P("  watermark preview on page 1:", a.js("return document.querySelectorAll('.rpage-wrap[data-page=\"0\"] .stamp-prev, .rpage-wrap[data-page=\"0\"] [class*=wm]').length"))
        out = os.path.join(WORK, "hf-wm-as.pdf"); [os.remove(out) for _ in [0] if os.path.exists(out)]
        clicked = a.js("var b=[...document.querySelectorAll('.fcards button')].find(b=>b.getClientRects().length && /Save as/.test(b.textContent)); if(!b) return [...document.querySelectorAll('.fcards button')].map(b=>b.textContent.trim()); b.click(); return 1")
        P("  stamp's Save as:", clicked); time.sleep(1.5)
        if save_up(): h.file_dialog("Save", out); time.sleep(3)
        P("  watermark saved:", os.path.exists(out), "| text:", subprocess.run(["pdftotext", "-l", "1", out, "-"], capture_output=True, text=True).stdout.replace("\n", " ")[:120] if os.path.exists(out) else None, "| messages:", msgs())
        P("  source untouched:", sha(f) == sha(os.path.join(FX, "plain.pdf")))
        # Arrange
        g = fresh("plain.pdf", "hf-plain2.pdf"); open_tab(g); desk_click(); key("3"); time.sleep(1.5)
        a.wait(lambda: a.js("return document.querySelectorAll('.shelf-tool').length > 0"), 20, "Arrange shelf"); time.sleep(1)
        a.js("var t=[...document.querySelectorAll('.shelf-tool')].find(b => /Open|tab/i.test(b.title||'')); return t ? t.title : null")
        P("ARRANGE desks:", a.js("return document.querySelectorAll('.bt-bind').length"))
        if not a.js("return document.querySelectorAll('.bt-bind').length"):
            a.js("[...document.querySelectorAll('.shelf-tool')].find(b => (b.title||'').startsWith('Weave')).click(); return 1"); time.sleep(0.8)
            a.js("var s=document.querySelectorAll('.shelf-interleave select'); s[1].selectedIndex=Math.min(1, s[1].options.length-1); s[1].dispatchEvent(new Event('change')); return 1"); time.sleep(0.4)
            a.js("document.querySelector('.shelf-interleave .bt-prime').click(); return 1"); time.sleep(2.5)
        fb = a.js("var b=[...document.querySelectorAll('button')].find(b=>b.getClientRects().length && b.textContent.trim()=='Footer'); if(!b) return null; var r=b.getBoundingClientRect(); return {cls:b.className, ariaDisabled:b.getAttribute('aria-disabled'), disabled:b.disabled, title:b.title, opacity:getComputedStyle(b).opacity, x:r.left+r.width/2, y:r.top+r.height/2}")
        P("  Footer button:", json.dumps({k: v for k, v in (fb or {}).items() if k not in ('x', 'y')}))
        if fb:
            a.xdo("mousemove", str(int(fb["x"])), str(int(fb["y"]))); time.sleep(0.3); a.xdo("click", "1"); time.sleep(1)
            P("  press on Footer -> messages:", msgs(), "| a header/footer card opened:", a.js("return !!document.querySelector('.hf-card, .bench-hf, [class*=hfpop]')"))
        a.shot("d225a-arrange")
    if PART in ("merge", "split", "bind"):
        r = fresh("restricted-aes256.pdf", f"{PART}-restricted.pdf"); p_ = fresh("plain.pdf", f"{PART}-plain.pdf"); orig = {x: sha(x) for x in (r, p_)}
        P("SOURCE restricted:", inspect(r, "", "o-35"))
        open_tab(r); open_tab(p_)
        out = os.path.join(WORK, f"{PART}-out.pdf"); [os.remove(out) for _ in [0] if os.path.exists(out)]
        def start():
            if PART == "merge":
                a.js("document.querySelector('.tbtn-go').click(); return 1")
            elif PART == "split":
                a.js("document.querySelector('.tbtn-go').click(); return 1")
            else:
                rr = a.js("var b=[...document.querySelectorAll('.bt-bind')].filter(b=>!b.disabled && b.getClientRects().length); var q=b[b.length-1].getBoundingClientRect(); return [q.left+q.width/2, q.top+q.height/2]")
                a.xdo("mousemove", str(int(rr[0])), str(int(rr[1]))); time.sleep(0.3); a.xdo("click", "1")
            time.sleep(2)
        if PART == "merge":
            a.send("invoke doc.merge"); time.sleep(2)
            a.js("[...document.querySelectorAll('button.tbtn')].find(b => b.textContent.includes('Add open documents')).click(); return 1"); time.sleep(1)
            P("MERGE entries:", a.js("return (document.body.innerText.match(/merge-[a-z]+\\.pdf/g) || []).filter((v, i, x) => x.indexOf(v) === i)"))
        elif PART == "split":
            a.js("var t=[...document.querySelectorAll('.rtab')].find(t => t.textContent.includes('split-restricted')); t.click(); return 1"); time.sleep(1.5)
            a.send("invoke doc.split"); time.sleep(2)
            if not a.js("return document.querySelectorAll('input[name=splitmode]').length"): a.js("Blazor.navigateTo('/split'); return 1"); time.sleep(2.5)
            a.js("var b=[...document.querySelectorAll('button.tbtn')].find(b => b.textContent.includes('Use current')); if (b) b.click(); return 1"); time.sleep(1.5)
            P("SPLIT source:", a.js("var e=document.querySelector('.ssource-name'); return e ? e.textContent.trim() : null"))
            a.js("var r=[...document.querySelectorAll('input[name=splitmode]')][1]; r.click(); return 1"); time.sleep(0.8)
        else:
            desk_click(); key("3"); time.sleep(1.5)
            a.wait(lambda: a.js("return document.querySelectorAll('.shelf-tool').length > 0"), 20, "Arrange shelf"); time.sleep(1.5)
            a.js("[...document.querySelectorAll('.shelf-tool')].find(b => (b.title||'').startsWith('Weave')).click(); return 1"); time.sleep(0.8)
            names = a.js("var s=document.querySelectorAll('.shelf-interleave select'); return [...s[0].options].map(o => o.textContent.trim())")
            ia, ib = names.index(next(n for n in names if "bind-restricted" in n)), names.index(next(n for n in names if "bind-plain" in n))
            a.js(f"var s=document.querySelectorAll('.shelf-interleave select'); s[0].selectedIndex={ia}; s[0].dispatchEvent(new Event('change')); s[1].selectedIndex={ib}; s[1].dispatchEvent(new Event('change')); return 1"); time.sleep(0.6)
            a.js("document.querySelector('.shelf-interleave .bt-prime').click(); return 1"); time.sleep(2.5)
        start()
        q = pwq(); P(f"{PART.upper()} -> first question:", json.dumps(q, ensure_ascii=False), "| page-op question too:", opcard() is not None, "| save dialog:", bool(save_up()))
        a.shot(PART + "-pwq")
        if q:
            pw_answer("wrong-36"); P("  wrong password ->", json.dumps(pwq(), ensure_ascii=False), "| save dialog:", bool(save_up()))
            a.key("Escape"); time.sleep(1.5)
            P("  Escape -> card:", pwq() is not None, "| page-op question:", opcard() is not None, "| save dialog:", bool(save_up()), "| written:", os.path.exists(out), "| messages:", msgs())
            start(); P("  started again -> card:", pwq() is not None)
            btn_click(".closeq.pwq", "Cancel"); time.sleep(1.5)
            P("  Cancel -> card:", pwq() is not None, "| save dialog:", bool(save_up()), "| written:", os.path.exists(out))
            start(); P("  started a third time -> card:", pwq() is not None)
            pw_answer("o-35"); P("  with o-35 -> card gone:", pwq() is None)
            walk_questions(out)
        P(f"{PART.upper()} OUTPUT:", inspect(out, "", "o-35") if os.path.exists(out) else "not written")
        P("ORIGINALS untouched:", all(sha(x) == orig[x] for x in orig))
    if PART == "wt32":
        u = fresh("userpw-aes128.pdf", "wt-userpw.pdf"); p_ = fresh("plain.pdf", "wt-plain.pdf"); orig = {x: sha(x) for x in (u, p_)}
        open_tab(p_)
        n = os.path.basename(u); a.send("open " + u, timeout=15)
        a.wait(lambda: a.js(f"var t=document.querySelector('.rtab.active'); return !!t && t.innerText.includes('{n}')"), 30, n); time.sleep(2)
        P("LOCKED tab, not unlocked; unlock card up:", a.js("return !!document.querySelector('.uc-pw')"))
        a.send("invoke doc.merge"); time.sleep(2)
        a.js("[...document.querySelectorAll('button.tbtn')].find(b => b.textContent.includes('Add open documents')).click(); return 1"); time.sleep(1)
        P("MERGE entries:", a.js("return (document.body.innerText.match(/wt-[a-z]+\\.pdf/g) || []).filter((v, i, x) => x.indexOf(v) === i)"))
        out = os.path.join(WORK, "wt-merged.pdf"); [os.remove(out) for _ in [0] if os.path.exists(out)]
        if a.js("return document.querySelectorAll('.mentry, .merge-list li, .tlist li').length") or True:
            a.js("var b=document.querySelector('.tbtn-go'); if(b && !b.disabled) b.click(); return b ? b.disabled : null"); time.sleep(2.5)
        P("  Merge & Save -> page-op question:", opcard() is not None, "| password card:", pwq() is not None, "| save dialog:", bool(save_up()), "| messages:", msgs())
        a.shot("wt32-merge")
        if opcard(): btn_click(".pageopq", "Cancel")
        if save_up(): a.xdo("key", "Escape")
        P("  written:", os.path.exists(out), "| originals untouched:", all(sha(x) == orig[x] for x in orig))
    if PART == "at33":
        f = fresh("plain.pdf", "at-plain.pdf"); open_tab(f); a.click(".lb-mode", 1); time.sleep(1.5)
        pr = a.js("var p=document.querySelector('.rpage-wrap[data-page=\"0\"] .rpage'); var r=p.getBoundingClientRect(); return [r.left,r.top,r.width,r.height]")
        h.click_label(".srail", "Text"); h.focus_main()
        a.xdo("mousemove", str(int(pr[0] + pr[2] * 0.3)), str(int(pr[1] + 200))); a.xdo("click", "1"); time.sleep(0.8)
        a.type("Hi "); time.sleep(0.3)
        # Tamil and an emoji through the real keyboard (xdotool maps them to spare keys).
        a.xdo("type", "--delay", "80", "தமிழ் 😀"); time.sleep(0.8); a.key("Escape"); time.sleep(0.6)
        P("TEXT MARK holds:", a.js("return [...document.querySelectorAll('.rpage-wrap[data-page=\"0\"] .mk-layer .mk-text')].map(e=>e.innerText)"))
        out = os.path.join(WORK, "at-as.pdf"); [os.remove(out) for _ in [0] if os.path.exists(out)]
        h.click_label(".srail", "Save as new PDF"); time.sleep(3)
        P("  Save as new PDF -> save dialog:", bool(save_up()), "| cards:", fcards(), "| messages:", msgs())
        if save_up(): h.file_dialog("Save", out); time.sleep(3)
        P("  written:", os.path.exists(out), "| files in work dir named at-*:", sorted(x for x in os.listdir(WORK) if x.startswith("at-")))
        rail_save = h.click_label(".srail", "Save"); time.sleep(2.5)
        P("  Save into the file -> cards:", fcards(), "| source untouched:", sha(f) == sha(os.path.join(FX, "plain.pdf")))
        a.shot("at33-mark")
        # Stamp's Save as with a Tamil watermark
        g = fresh("plain.pdf", "at-stamp.pdf"); open_tab(g); a.click(".lb-mode", 0); time.sleep(0.8); desk_click(); key("4"); time.sleep(0.8)
        h.click_label(".srail", "Watermark"); time.sleep(1.5)
        h.focus_main(); a.click_real(".fcards input[placeholder^='Watermark']"); time.sleep(0.3); a.xdo("type", "--delay", "80", "வரைவு"); time.sleep(1)
        P("STAMP watermark field:", a.js("var i=document.querySelector(\".fcards input[placeholder^='Watermark']\"); return i ? i.value : null"))
        out2 = os.path.join(WORK, "at-stamp-as.pdf"); [os.remove(out2) for _ in [0] if os.path.exists(out2)]
        P("  stamp's Save as:", a.js("var b=[...document.querySelectorAll('.fcards button')].find(b=>b.getClientRects().length && /Save as/.test(b.textContent)); if(!b) return [...document.querySelectorAll('.fcards button')].map(b=>b.textContent.trim()); b.click(); return 1")); time.sleep(3)
        P("  -> save dialog:", bool(save_up()), "| cards:", fcards(), "| messages:", msgs())
        if save_up(): h.file_dialog("Save", out2); time.sleep(3)
        P("  written:", os.path.exists(out2), "| source untouched:", sha(g) == sha(os.path.join(FX, "plain.pdf")))
        a.shot("at33-stamp")
    if PART == "b40":
        X = sys.argv[4]; x = os.path.join(WORK, "b40-layout.xlsx"); shutil.copyfile(X, x)
        open_tab(x, pdf=False); time.sleep(2)
        st = lambda: a.js("return [document.querySelector('.tb-pg-box').value, (document.querySelector('.tb-pg-total')||{}).textContent, [...document.querySelectorAll('.xv-tab')].filter(t=>t.classList.contains('on')||t.classList.contains('active')||t.getAttribute('aria-selected')=='true').map(t=>t.innerText.trim().split(/\\s+/)[0]), (document.querySelector('.xv-cell[data-a=\"A1\"]')||{innerText:''}).innerText.trim()]")
        P("START:", st())
        P("  sheet tabs:", a.js("return [...document.querySelectorAll('.xv-tab')].map(t=>t.innerText.trim())"))
        for lab in ("Next", "Next", "Next", "Previous", "Previous", "Previous"):
            a.js(f"var b=document.querySelector('.tb-pager button[aria-label^=\"{lab}\"]'); b.click(); return 1"); time.sleep(1.2); P(f"  {lab}:", st())
        P("OUTLINE / sheet list:", a.js("return [...document.querySelectorAll('.xv-tabs [role=tab], .xv-tab, .outline li, .toc li')].map(e=>e.textContent.trim()).slice(0,10)"))
        for v in ("3", "4", "9", "abc", "2"):
            h.focus_main(); a.click_real(".tb-pg-box"); a.key("ctrl+a"); a.type(v); a.key("Return"); time.sleep(1.2); P(f"  number box {v!r} ->", st())
        a.shot("b40-excel")
    if PART == "b39":   # B-39 after patch 36: a text box just placed, then Save as new PDF; when does its card come back?
        g = fresh("userpw-aes128.pdf", "b39-up.pdf"); open_tab(g, unlock="u-35"); a.click(".lb-mode", 1); time.sleep(1.5)
        pr = a.js("var p=document.querySelector('.rpage-wrap[data-page=\"0\"] .rpage'); var r=p.getBoundingClientRect(); return [r.left,r.top,r.width,r.height]")
        h.click_label(".srail", "Text"); h.focus_main()
        a.xdo("mousemove", str(int(pr[0] + pr[2] * 0.3)), str(int(pr[1] + 200))); a.xdo("click", "1"); time.sleep(0.8); a.type("B39"); time.sleep(0.4); a.key("Escape"); time.sleep(0.6)
        focus = lambda: a.js("var e=document.activeElement; return e ? (e.tagName + '.' + (e.className||'').toString().slice(0,40) + (e.isContentEditable ? ' editable' : '')) : null")
        P("PLACED: cards:", fcards(), "| focus:", focus())
        a.js("window._cards=[]; window._t0=performance.now(); new MutationObserver(()=>{ var c=[...document.querySelectorAll('.fcards .fc, .fcards > *')].map(c=>c.innerText.replace(/\\s+/g,' ').trim().slice(0,30)).filter(t=>t); var k=JSON.stringify(c); if(window._cards.length==0 || window._cards[window._cards.length-1][1]!=k) window._cards.push([Math.round(performance.now()-window._t0), k]); }).observe(document.body,{subtree:true,childList:true,characterData:true}); window._foc=[]; document.addEventListener('focusin', e=>window._foc.push([Math.round(performance.now()-window._t0), e.target.tagName+'.'+(e.target.className||'').toString().slice(0,30)]), true); window.addEventListener('focus', ()=>window._foc.push([Math.round(performance.now()-window._t0),'window focus'])); return 1")
        out = os.path.join(WORK, "b39-as.pdf"); [os.remove(x) for x in (out, os.path.join(WORK, "b39-as2.pdf")) if os.path.exists(x)]
        h.click_label(".srail", "Save as new PDF"); time.sleep(1.5); h.file_dialog("Save", out)
        for i in range(8):
            time.sleep(0.75); P(f"  +{0.75 * (i + 1):.2f} s: written {os.path.exists(out)} | cards {[c[:40] for c in fcards()]} | page has focus {a.js('return document.hasFocus()')} | focus {focus()}")
        P("AFTER SAVE AS: written:", os.path.exists(out), "| cards:", fcards(), "| focus:", focus())
        P("  card changes (ms, cards):", a.js("return window._cards"))
        P("  focus changes (ms, element):", a.js("return window._foc"))
        # The same, with the text box deselected first (a click on the desk outside the page)
        a.js("var e=document.activeElement; if(e) e.blur(); return 1"); desk_click(); time.sleep(0.8)
        P("DESELECTED first by a desk click: cards:", fcards(), "| focus:", focus())
        out2 = os.path.join(WORK, "b39-as2.pdf"); h.click_label(".srail", "Save as new PDF"); time.sleep(1.5); h.file_dialog("Save", out2); time.sleep(3)
        P("  SAVE AS again: written:", os.path.exists(out2), "| cards:", fcards())
    if PART == "stampcard":   # D-225 (1): the stamp card's Header / footer part, as text, and the desk menu in Arrange
        f = fresh("plain.pdf", "sc-plain.pdf"); open_tab(f); desk_click(); key("4"); time.sleep(0.8)
        h.click_label(".srail", "Stamp"); time.sleep(1.5)
        P("STAMP card:", fcards())
        P("  inputs in the card:", a.js("return [...document.querySelectorAll('.fcards input, .fcards [contenteditable]')].map(i=>i.placeholder||i.type||'editable')"))
finally:
    try: P("LOG: 'Chuvadi error' lines:", h.errors_in_log())
    except Exception as ex: P("LOG: not read:", ex)
    a.stop()
