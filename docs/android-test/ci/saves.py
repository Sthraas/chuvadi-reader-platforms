#!/usr/bin/env python3
"""Save suite (test tooling only): every case opens a WRITABLE file through the system picker (the
grant a person's own pick gives), changes it by touch, saves, and reads the saved file back.

  SV-1 text box → Save (in place where offered) and Save as new PDF; text present; original untouched by Save as
  SV-2 rectangle → Save as; the saved page carries the new mark
  SV-3 a filled form: values shown stay in the saved file (the Reader has no "Fill form" tool yet — greyed on Windows too)
  SV-4 redaction box → Save redacted copy; the covered text is gone from the file, the rest stays
  SV-5 Arrange: long-press drag two pages to a desk, reorder, bind; saved pages in the desk's order
  SV-6 print → Android dialog → PDF: vector

    saves.py <out-dir> <fixtures-dir>
"""
import json
import os
import re
import subprocess
import sys
import time

from pypdf import PdfReader

from lib import Cdp, PKG, Results, adb, component, dismiss_system_dialogs, portrait_rotation, screencap, set_rotation, sh, ui_dump

OUT, FX = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
R = Results(OUT, "saves")
cdp = Cdp()
COMP = component()
n = [0]
_wv = [None]


def shot(name):
    n[0] += 1
    dismiss_system_dialogs()
    return screencap(os.path.join(OUT, f"{n[0]:02d}-{name}.png"))


def wv(fresh=False):
    if _wv[0] and not fresh:
        return _wv[0]
    for _ in range(4):
        m = re.search(r'class="android.webkit.WebView"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', ui_dump())
        if m:
            _wv[0] = tuple(map(int, m.groups()))
            return _wv[0]
        time.sleep(1)
    return _wv[0] or (0, 0, 0, 0)


def to_screen(x, y):
    b = wv()
    d = cdp.js("devicePixelRatio")
    return int(b[0] + x * d), int(b[1] + y * d)


VIS = "const vis = e => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && r.bottom > 0 && r.top < innerHeight; };"
FIND = "((labels, sel) => { " + VIS + r"""
  const name = e => [e.getAttribute('aria-label'), e.getAttribute('title'), e.innerText, e.value].filter(t => t).map(t => t.trim().toLowerCase().replace(/\s+/g, ' '));
  const pool = [...document.querySelectorAll(sel || 'button, a, [role=button], [role=tab], [role=menuitem]')].filter(vis);
  for (const want of labels) { const w = want.toLowerCase();
    const hits = pool.filter(e => name(e).some(t => t.startsWith(w)));
    hits.sort((a, b) => a.getBoundingClientRect().width * a.getBoundingClientRect().height - b.getBoundingClientRect().width * b.getBoundingClientRect().height);
    if (hits[0]) { const r = hits[0].getBoundingClientRect(); const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
      const top = document.elementFromPoint(cx, cy);
      return {label: want, text: name(hits[0])[0], x: cx, y: cy, disabled: !!hits[0].disabled, covered: !(top === hits[0] || hits[0].contains(top) || (top && top.contains(hits[0])))}; } }
  return null; })(%s, %s)"""
LABELS = "(() => { " + VIS + " return [...document.querySelectorAll('button, [role=button]')].filter(vis).map(e => (e.getAttribute('aria-label') || e.getAttribute('title') || e.innerText || '').trim().replace(/\\s+/g, ' ').slice(0, 30)).filter(t => t); })()"


def find(*labels, sel=None):
    return cdp.js(FIND % (json.dumps(list(labels)), json.dumps(sel)))


def labels():
    try:
        return cdp.js(LABELS)[:60]
    except Exception:
        return None


def tap(*names, sel=None):
    """Finger tap on a control; if a sheet or card covers it, close that by its own Close control and try again."""
    hit = None
    for attempt in range(3):
        hit = find(*names, sel=sel)
        if not hit:
            return None
        if hit["covered"] and attempt < 2:
            c = cdp.js("(() => { " + VIS + " const e = [...document.querySelectorAll('.fcard [aria-label^=Close], .fcard [title^=Close], .fcard .fcard-x, .ph-handle, .ph-sheet-a, .ph-sheet [aria-label=Close], .chvd-card [aria-label=Close], .mk-card [aria-label=Close], .ph-scrim')].find(vis);"
                       " if (!e) return null; const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
            if c:
                q = to_screen(c[0], c[1])
                sh(f"input tap {q[0]} {q[1]}")
            else:
                cdp.js("document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true}))")
            time.sleep(1.2)
            continue
        if hit["covered"]:
            hit["cover_controls"] = cdp.js(f"(() => {{ const t = document.elementFromPoint({hit['x']}, {hit['y']}); const c = t && t.closest('section, [role=dialog]'); return c ? [...c.querySelectorAll('button')].map(b => (b.getAttribute('aria-label') || b.title || b.innerText || '').trim().slice(0, 24)) : null; }})()")
            hit["covered_by"] = cdp.js(f"(() => {{ const t = document.elementFromPoint({hit['x']}, {hit['y']}); if (!t) return null; const c = t.closest('section, [role=dialog], .ph-sheet, .chvd-card') || t; return (c.tagName + '.' + (c.className || '')).toString().slice(0, 80) + ' / ' + (c.getAttribute('aria-label') || ''); }})()")
        sx, sy = to_screen(hit["x"], hit["y"])
        sh(f"input tap {sx} {sy}")
        time.sleep(1.2)
        return hit
    return hit


def tap_xy(x, y):
    sx, sy = to_screen(x, y)
    sh(f"input tap {sx} {sy}")
    time.sleep(1.2)


def touch(*args):
    subprocess.run([sys.executable, os.path.join(HERE, "touch.py"), *map(str, args)], check=False, timeout=60)
    time.sleep(1)


def longdrag(a, b, changed):
    """Long-press and drag a → b. Android's own `input draganddrop` first (rotation-aware); the raw
    touch script as a second way if `changed()` says nothing moved."""
    touch("longdrag", a[0], a[1], b[0], b[1], 800, 1200)     # rotation-aware since round 11 (the Android chat's fix)
    time.sleep(1)
    if changed():
        return "touch.py longdrag"
    sh(f"input draganddrop {a[0]} {a[1]} {b[0]} {b[1]} 1500")
    time.sleep(1.5)
    return "input draganddrop" if changed() else "neither moved it"


def phone():
    return cdp.js("document.documentElement.getAttribute('data-shell')") == "phone"


def page_pt(page_index, x_pt, y_pt, w_pt=595.28, h_pt=841.89):
    r = cdp.js(f"(() => {{ const s = [...document.querySelectorAll('.rpage-wrap .rpage, .rd-page, .rpage')].filter(e => e.getBoundingClientRect().width > 0)[{page_index}];"
               f" const r = s.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }})()")
    return r[0] + x_pt / w_pt * r[2], r[1] + (h_pt - y_pt) / h_pt * r[3]


def ui_tap_text(*texts):
    xml = ui_dump()
    for t in texts:
        m = re.search(r'(?:text|content-desc)="%s"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"' % re.escape(t), xml)
        if m:
            x1, y1, x2, y2 = map(int, m.groups())
            sh(f"input tap {(x1 + x2) // 2} {(y1 + y2) // 2}")
            return t
    return None


def in_picker():
    return "documentsui" in ui_dump()


def picker_choose(name, tries=22):
    """In Android's picker: Downloads, list view (full names), scroll to the file, tap it."""
    seen, went = [], 0
    for _ in range(tries):
        xml = ui_dump()
        if "documentsui" not in xml:
            seen.append("not the picker")
            time.sleep(1.5)
            continue
        m = re.search(r'text="%s"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"' % re.escape(name), xml)
        if m:
            x1, y1, x2, y2 = map(int, m.groups())
            sh(f"input tap {(x1 + x2) // 2} {(y1 + y2) // 2}")
            return True, seen
        seen.append(sorted(set(re.findall(r'text="((?:sv-|at-)[^"]+)"', xml)))[:10])
        if "Files in Downloads" not in xml and went < 3:
            went += 1                                   # the picker reopens in the last folder used (e.g. at-bind)
            ui_tap_text("Show roots")
            time.sleep(1.2)
            ui_tap_text("Downloads", "Download")
        elif ui_tap_text("List view"):
            pass                                        # the grid cuts long names short
        else:
            w, h = map(int, re.findall(r"(\d+)x(\d+)", sh("wm size"))[-1])
            if h < w and portrait_rotation() == 1:
                w, h = h, w
            sh(f"input swipe {w // 2} {int(h * 0.75)} {w // 2} {int(h * 0.4)} 300")
        time.sleep(1.5)
    return False, seen


def pick_open(name):
    r = _pick_open(name)
    if not r["opened"]:
        shot("pick-retry")
        if in_picker():
            sh("input keyevent KEYCODE_BACK")
            time.sleep(1)
        r = _pick_open(name)
        r["second_try"] = True
    return r


def _pick_open(name):
    """Home › Open → system picker → the file. The picker's grant is read + write, as for a person."""
    cdp.js("Blazor.navigateTo('/')")
    time.sleep(1.5)
    hit = tap("Open a document", sel=".ph-fab") if phone() else tap("Choose a document to open", "Open (Ctrl O)", "Open")
    time.sleep(2.5)
    ok, seen = picker_choose(name)
    if not ok:
        shot("picker-file-not-found")
    if not ok and in_picker():
        sh("input keyevent KEYCODE_BACK")
    stem = name.rsplit(".", 1)[0]
    opened = cdp.wait(f"(() => {{ const t = ((document.querySelector('.rtab.active .rtab-name') || document.querySelector('.ph-t')) || {{}}).textContent || '';"
                      f" return t.trim().startsWith('{stem}') && document.querySelectorAll('.rpage svg').length > 0; }})()", 40)
    return {"button": hit, "picked": ok, "opened": bool(opened), "picker_showed": None if ok else seen[-4:]}


def push(fixture, name):
    adb("push", os.path.join(FX, fixture), f"/sdcard/Download/{name}")
    sh(f"am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d 'file:///sdcard/Download/{name}' >/dev/null")
    return sh(f"md5sum /sdcard/Download/{name}").split()[0]


def md5(name):
    return (sh(f"md5sum '/sdcard/Download/{name}'").split() or [None])[0]


def mark_time():
    sh("touch /data/local/tmp/at-mark")
    time.sleep(1.1)


def new_pdfs():
    rows = sh("find /storage/emulated/0/ -type f -name '*.pdf' -newer /data/local/tmp/at-mark 2>/dev/null")
    return [l.strip() for l in rows.splitlines() if l.strip()]


def save_picker(as_name=None, tries=22):
    """ACTION_CREATE_DOCUMENT picker (waits up to ~30 s for it): go to Downloads if asked, accept the suggested name."""
    for _ in range(tries):
        xml = ui_dump()
        if "documentsui" in xml:
            m = re.search(r'(?:text|content-desc)="(SAVE|Save)"[^>]*enabled="true"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', xml)
            if m:
                x1, y1, x2, y2 = map(int, m.groups()[1:])
                sh(f"input tap {(x1 + x2) // 2} {(y1 + y2) // 2}")
                time.sleep(4)
                return True
            ui_tap_text("Downloads") or ui_tap_text("Show roots")
        time.sleep(1.2)
    return False


def read(path, local):
    lp = os.path.join(OUT, local)
    adb("pull", path, lp)
    try:
        r = PdfReader(lp)
        return r, [(p.extract_text() or "") for p in r.pages]
    except Exception as e:
        return None, [f"<unreadable: {e}>"]


def mode(name):
    return tap(name, sel=".ph-nav-b, .lb-btn")


def tool(*names):
    return tap(*names, sel=".ph-tool") if phone() else tap(*names, sel=".rb")


def save_as():
    """Save as new PDF → picker → the new file's path."""
    mark_time()
    put_away = None
    card_up = bool(cdp.js(FCARD)) if phone() else None
    pre = find("Save as new PDF", "Save as", sel=".ph-fab, .rb, .ph-row, button")
    if phone() and card_up and (not pre or pre.get("covered")):
        put_away = card_away()
    hit = tap("Save as new PDF", "Save as", sel=".ph-fab, .rb, .ph-row, button")
    if not hit and phone():
        tap("More", sel=".ph-ib")
        hit = tap("Save as new PDF", "Save as", sel=".ph-sheet *")
    # What the app says at once (a refusal comes before any picker since patch 36, and a message fades): 3 s, every 0.3 s
    heard = []
    for _ in range(10):
        t = cdp.js("[...document.querySelectorAll('.msg .msg-t, .fcard, .ph-sheet, .rpage-toast, [role=alert], [role=status]')].map(e => (e.innerText || '').trim()).filter(t => /saved|couldn|nothing was|can't be saved/i.test(t))") or []
        for x in t:
            if x not in heard:
                heard.append(x[:300])
        time.sleep(0.3)
    picker = save_picker(tries=(8 if any(re.search(r"can't be saved|nothing was", h, re.I) for h in heard) else 22))
    # BUG-23/24: what the app says about this save, read every half second for 6 s from the moment the picker returns
    for _ in range(12):
        t = cdp.js("[...document.querySelectorAll('.msg .msg-t, .fcard, .ph-sheet, .rpage-toast')].map(e => (e.innerText || '').trim()).filter(t => /saved|couldn|nothing was/i.test(t))") or []
        for x in t:
            if x not in heard:
                heard.append(x[:200])
        time.sleep(0.5)
    files = new_pdfs()
    return {"button": hit, "picker": picker, "files": files, "app_says": (says() or []) + heard, "mark_card_up": card_up, "save_reachable_with_card_up": bool(pre and not pre.get("covered")) if card_up else None, "mark_card_put_away_by": put_away}


FCARD = "(() => { " + VIS + " const e = [...document.querySelectorAll('.fcard')].find(vis); if (!e) return null; const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()"


def card_away():
    """Phone: a selected mark's property card sits over the Save button. Put it away the ways a person would try."""
    c = cdp.js(FCARD)
    if not c:
        return "no card"
    x = cdp.js("(() => { " + VIS + " const e = [...document.querySelectorAll('.fcard')].find(vis); const b = e && [...e.querySelectorAll('button')].find(b => /close|×|✕/i.test((b.getAttribute('aria-label') || '') + (b.title || '') + (b.innerText || '').trim())); if (!b) return null; const r = b.getBoundingClientRect(); return {x: r.left + r.width / 2, y: r.top + r.height / 2}; })()")
    if x:
        tap_xy(x["x"], x["y"])
        time.sleep(1.2)
        if not cdp.js(FCARD):
            return "the card's own ×"
    a = to_screen(c[0] + c[2] / 2, c[1] + 14)
    b = to_screen(c[0] + c[2] / 2, c[1] + c[3] - 10)
    sh(f"input swipe {a[0]} {a[1]} {b[0]} {b[1]} 300")
    time.sleep(1.2)
    if not cdp.js(FCARD):
        return "swipe down on the card"
    r = cdp.js("(() => { const e = [...document.querySelectorAll('.rpage-wrap .rpage')].filter(e => e.getBoundingClientRect().width > 0)[0].getBoundingClientRect(); return [e.left, e.top, e.width, e.height]; })()")
    q = to_screen(r[0] + r[2] * 0.92, max(r[1], 0) + 70)
    sh(f"input tap {q[0]} {q[1]}")
    time.sleep(1.2)
    if not cdp.js(FCARD):
        return "tap on an empty part of the page"
    return "nothing put it away (swipe down on it, tap on the page)"


def says():
    """Any message the app is showing (toast / status / alert), for the record."""
    try:
        return cdp.js("[...document.querySelectorAll('.msg .msg-t, .toast, [role=status], [role=alert], .rpage-toast, .bench-status-open')].map(e => (e.innerText || '').trim()).filter(t => t).slice(0, 4)")
    except Exception:
        return None


def page_marks(reader, i=0):
    """What a saved page carries beyond the original: annotations, content bytes, form XObjects."""
    pg = reader.pages[i]
    c = pg.get("/Contents")
    c = c.get_object() if c is not None else None
    streams = [x.get_object() for x in c] if isinstance(c, list) else ([c] if c is not None else [])
    n = 0
    for st in streams:
        try:
            n += len(st.get_data())
        except Exception:
            pass
    res = pg.get("/Resources")
    xo = res.get_object().get("/XObject") if res is not None else None
    annots = pg.get("/Annots")
    return {"annots": len(annots.get_object()) if annots is not None else 0, "content_len": n,
            "xobjects": sorted(xo.get_object().keys()) if xo is not None else [], "rotate": pg.get("/Rotate")}


def differs(a, b):
    return a["annots"] != b["annots"] or a["content_len"] != b["content_len"] or a["xobjects"] != b["xobjects"]


def health(after):
    """Is the device still well? Recorded after every case: three phone runs ended with a device that stopped answering."""
    t0 = time.time()
    try:
        h = {"loadavg": adb("shell", "cat /proc/loadavg", timeout=25).strip(),
             "mem_available_kB": adb("shell", "grep MemAvailable /proc/meminfo", timeout=25).split()[1:2],
             "app_pss_kB": (re.findall(r"TOTAL PSS:\s+(\d+)", adb("shell", f"dumpsys meminfo {PKG}", timeout=40)) or [None])[0],
             "anr_or_frozen": [l.strip()[:140] for l in adb("shell", "dumpsys activity processes | grep -i -E 'notResponding=true|crashing=true'", timeout=40).splitlines()][:4],
             "input_tap_seconds": None}
        t1 = time.time()
        adb("shell", "input keyevent KEYCODE_UNKNOWN", timeout=40)
        h["input_tap_seconds"] = round(time.time() - t1, 1)
        h["seconds"] = round(time.time() - t0, 1)
        ok = h["input_tap_seconds"] < 10 and not h["anr_or_frozen"]
    except Exception as e:
        h, ok = {"error": repr(e)[:200], "seconds": round(time.time() - t0, 1)}, False
    R.check(f"device health after {after}", True if ok else False, h)
    return ok


def case(name, fn):
    try:
        fn()
        health(name)
    except Exception as e:
        # Recover whatever happened (round 18: adb itself stopped answering), so one case can't end the suite.
        try:
            shot(name + "-error")
        except Exception:
            pass
        try:
            ctl = labels()
        except Exception:
            ctl = None
        R.check(f"{name}: the case ran to the end", False, {"error": repr(e)[:300], "controls": ctl})
        try:
            cdp.close()
        except Exception:
            pass
        try:
            subprocess.run(["adb", "reconnect"], capture_output=True, timeout=30)
            try:
                subprocess.run(["adb", "wait-for-device"], capture_output=True, timeout=120)
            except subprocess.TimeoutExpired:
                # R27–R28b, tablet 36: adb stopped answering mid-suite while the emulator ran on. Restart the
                # host's adb server (test tooling) and reconnect before giving up on the rest of the suite.
                subprocess.run(["adb", "kill-server"], capture_output=True, timeout=30)
                time.sleep(3)
                subprocess.run(["adb", "start-server"], capture_output=True, timeout=60)
                subprocess.run(["adb", "wait-for-device"], capture_output=True, timeout=180)
                subprocess.run(["adb", "forward", "--remove-all"], capture_output=True, timeout=30)
            sh("am force-stop com.google.android.documentsui", timeout=30)
            for _ in range(2):
                if PKG not in sh("dumpsys activity activities | grep -m1 topResumedActivity", timeout=30):
                    sh("input keyevent KEYCODE_BACK", timeout=30)
                    time.sleep(1)
            sh(f"am start -n {COMP}", timeout=60)
            time.sleep(2)
            cdp.connect(90)
        except Exception as e2:
            R.check(f"{name}: recovered the device for the next case", False, {"error": repr(e2)[:200]})


set_rotation(portrait_rotation())
sh(f"pm clear {PKG}")              # fresh app: no tabs or theme left by other suites
sh(f"am start -W -n {COMP}")
cdp.connect(60)
cdp.wait("!!(window.Blazor && Blazor.navigateTo) && document.getElementById('app').children.length > 0", 60)
ORIG = {}
for fx, nm in (("doc-12p.pdf", "sv-text.pdf"), ("doc-12p.pdf", "sv-shape.pdf"), ("form-filled.pdf", "sv-form.pdf"),
               ("doc-12p.pdf", "sv-redact.pdf"), ("doc-12p.pdf", "sv-arrange.pdf"), ("doc-12p.pdf", "sv-print.pdf"),
               ("doc-12p.pdf", "sv-pass.pdf"), ("doc-12p.pdf", "sv-compress.pdf"), ("doc-12p.pdf", "sv-flatten.pdf"), ("rotated.pdf", "sv-rotated.pdf"), ("doc-12p.pdf", "sv-zoom.pdf"), ("doc-12p.pdf", "sv-close.pdf"), ("doc-12p.pdf", "sv-pinch.pdf"), ("doc-12p.pdf", "sv-more.pdf")):
    ORIG[nm] = push(fx, nm)
if bool(json.load(open(os.path.join(HERE, "run.json"))).get("r18")) if os.path.exists(os.path.join(HERE, "run.json")) else False:
    for fx, nm in (("enc-user.pdf", "sv-locked.pdf"), ("doc-12p.pdf", "sv-tamil.pdf"), ("doc-12p.pdf", "sv-pgno.pdf"), ("doc-12p.pdf", "sv-back.pdf"),
                   ("doc-12p.pdf", "sv-back2.pdf"), ("doc-12p.pdf", "sv-guard.pdf"), ("doc-12p.pdf", "sv-guard2.pdf"), ("doc-12p.pdf", "sv-gone.pdf")):
        ORIG[nm] = push(fx, nm)
    for fx, nm in (("enc-nochange.pdf", "sv-nochange.pdf"), ("enc-user.pdf", "sv-locked2.pdf"), ("doc-12p.pdf", "sv-hf.pdf")):
        ORIG[nm] = push(fx, nm)
    ORIG["sv-nothing.pdf"] = push("doc-12p.pdf", "sv-nothing.pdf")
time.sleep(3)


def sv1_text():
    o = pick_open("sv-text.pdf")
    R.check("SV-0 Home › Open › system picker opens the file", o["opened"], o)
    mode("Mark")
    tool("Mark: Text", "Text")
    x, y = page_pt(0, 300, 420)
    tap_xy(x, y)
    first = cdp.js("document.activeElement && document.activeElement.tagName")
    if first != "TEXTAREA":   # AT-17: the caret isn't in the new box; a second tap on it is needed
        bx = cdp.js("(() => { const e = document.querySelector('textarea.mk-ta, textarea'); if (!e) return null; const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
        if bx:
            tap_xy(bx[0], bx[1])
    R.check("AT-17 Mark › Text: the caret is in the new box after the first tap", first == "TEXTAREA", {"focused_after_first_tap": first})
    for ch in "chuvadimark":
        sh(f"input text {ch}")
        time.sleep(0.2)
    typed = cdp.js("document.activeElement && (document.activeElement.value || '')")
    sh("input keyevent KEYCODE_BACK")   # keyboard away
    time.sleep(1.2)
    shot("sv1-typed")
    R.check("SV-1a text typed into the box", typed == "chuvadimark", {"typed": typed})
    # Save in place (where the form factor offers it)
    hit = None if phone() else tap("Save (Ctrl S)", "Save", sel=".rb")
    if hit:
        time.sleep(4)
        picker_showed = in_picker()
        if picker_showed:
            sh("input keyevent KEYCODE_BACK")
        rd, pages = read("/sdcard/Download/sv-text.pdf", "sv1-inplace.pdf")
        R.check("SV-1b Save writes the text box back into the picked file", "chuvadimark" in " ".join(pages) and md5("sv-text.pdf") != ORIG["sv-text.pdf"],
                {"button": hit, "asked_where_to_save": picker_showed, "file_changed": md5("sv-text.pdf") != ORIG["sv-text.pdf"], "has_text": "chuvadimark" in " ".join(pages)})
    before = md5("sv-text.pdf")
    s = save_as()
    shot("sv1-saved-as")
    ok = False
    if s["files"]:
        rd, pages = read(s["files"][-1], "sv1-saveas.pdf")
        ok = "chuvadimark" in " ".join(pages) and len(pages) == 12
    if s["button"] and s["button"].get("disabled") and not s["files"]:
        ok = "n/a (Save as is greyed right after Save: nothing unsaved)"
    R.check("SV-1c Save as new PDF: the new file has the text box and all 12 pages", ok, s)
    R.check("SV-1d Save as leaves the picked file as it was", md5("sv-text.pdf") == before, {"before": before, "after": md5("sv-text.pdf")})


def sv2_shape():
    pick_open("sv-shape.pdf")
    mode("Mark")
    tool("Mark: Rectangle", "Rectangle", "Box")
    a = to_screen(*page_pt(0, 100, 500))
    b = to_screen(*page_pt(0, 300, 350))
    sh(f"input swipe {a[0]} {a[1]} {b[0]} {b[1]} 600")
    time.sleep(1.5)
    s = save_as()
    shot("sv2-saved")
    base, _ = read("/sdcard/Download/sv-shape.pdf", "sv2-original.pdf")
    info = None
    if s["files"]:
        rd, pages = read(s["files"][-1], "sv2-saveas.pdf")
        if rd:
            info = {"saved": page_marks(rd), "original": page_marks(base), "pages": len(pages)}
    R.check("SV-2 rectangle drawn by finger is in the saved file (page 1 carries a new mark)",
            bool(info and differs(info["saved"], info["original"]) and info["pages"] == 12),
            {"save": s, "page1": info})


def sv3_form():
    pick_open("sv-form.pdf")
    shown = cdp.js("document.querySelector('.rpage svg') ? document.querySelector('.rpage svg').textContent.includes('Ravi') : null")
    shot("sv3-form")
    R.check("SV-3a a filled form's values are shown (patient = Ravi)", bool(shown), {"ravi_in_page": shown})
    fill = find("Fill form", "Fill", sel=".ph-tool, .rb, .ph-row")
    R.check("SV-3b (recorded) Fill form tool offered", "n/a", {"control": fill, "note": "greyed until built in the Reader on every platform (PHASE1-PARITY)"})
    mode("Mark")
    tool("Mark: Rectangle", "Rectangle", "Box")
    a = to_screen(*page_pt(0, 100, 400))
    b = to_screen(*page_pt(0, 250, 300))
    sh(f"input swipe {a[0]} {a[1]} {b[0]} {b[1]} 600")
    time.sleep(1.5)
    s = save_as()
    vals = None
    if s["files"]:
        rd, _ = read(s["files"][-1], "sv3-saveas.pdf")
        if rd:
            f = rd.get_fields() or {}
            vals = {k: str(v.get("/V")) for k, v in f.items()}
    R.check("SV-3c after a markup Save as, the form's values are still in the file (patient Ravi, ward Cardiac)",
            bool(vals and vals.get("patient") == "Ravi" and vals.get("ward") == "Cardiac"), {"save": s, "fields": vals})


def sv4_redact():
    pick_open("sv-redact.pdf")
    mode("Protect")
    time.sleep(1)
    t = tool("Protect: Box", "Protect: Redact box", "Redact box", "Box")
    if not t:
        R.check("SV-4 redaction tool found", False, {"controls": labels()})
        return
    time.sleep(1.5)
    a = to_screen(*page_pt(0, 50, 765))
    b = to_screen(*page_pt(0, 400, 738))
    sh(f"input swipe {a[0]} {a[1]} {b[0]} {b[1]} 600")
    time.sleep(1.5)
    boxes = cdp.js("(document.body.innerText.match(/(\\d+) box/) || [])[1] || null")
    shot("sv4-box")
    R.check("SV-4a finger drag draws a redaction box", boxes not in (None, "0"), {"tool": t, "boxes": boxes})
    mark_time()
    hit = tap("Save redacted copy", "Save as new PDF", sel=".ph-fab, .rb, button")
    time.sleep(2)
    confirm = None
    if not in_picker():
        shot("sv4-after-save-tap")
        confirm = tap("Redact and save", "Save redacted copy", "Redact", "Continue", "Save", sel=".chvd-card button, [role=dialog] button, .modal button")
        time.sleep(2)
    picker = save_picker()
    time.sleep(3)
    files = new_pdfs()
    shot("sv4-saved")
    res = None
    if files:
        rd, pages = read(files[-1], "sv4-redacted.pdf")
        raw = open(os.path.join(OUT, "sv4-redacted.pdf"), "rb").read()
        res = {"pages": len(pages), "heading_p1_in_text": "Discharge summary - page 1" in pages[0], "p1_body_kept": "patient" in pages[0],
               "heading_p2_kept": len(pages) > 1 and "Discharge summary - page 2" in pages[1],
               "heading_bytes_in_file": b"Discharge summary - page 1" in raw}
    R.check("SV-4b redacted copy saved; the covered heading is gone from the text, the rest stays",
            bool(res and not res["heading_p1_in_text"] and not res["heading_bytes_in_file"] and res["p1_body_kept"] and res["heading_p2_kept"]),
            {"button": hit, "confirm": confirm, "picker": picker, "files": files, "check": res, "app_says": says()})
    R.check("SV-4c the picked original is untouched by the redacted copy", md5("sv-redact.pdf") == ORIG["sv-redact.pdf"], None)


BENCH = "(() => { " + VIS + r""" const rect = e => { if (!e) return null; const r = e.getBoundingClientRect(); return {x: r.left + r.width / 2, y: r.top + r.height / 2, w: r.width, h: r.height}; };
  const shelf = [...document.querySelectorAll('[data-shelf]')];
  return { shelf: shelf.length, shelfVisible: shelf.filter(vis).filter(e => { const r = e.getBoundingClientRect(); const t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return t && (e === t || e.contains(t)); }).slice(0, 4).map(e => ({...rect(e), key: e.dataset.shelf})),
           shelfHead: rect([...document.querySelectorAll('.shelf-head')].find(vis) || null),
           desk: rect([...document.querySelectorAll('.desk-drop')].find(vis) || null),
           order: [...document.querySelectorAll('.desk-drop [data-bench-id]')].map(e => e.dataset.benchId),
           cards: [...document.querySelectorAll('.desk-drop [data-bench-id]')].filter(vis).map(rect) }; })()"""


def folder_picker(sub, tries=24):
    """ACTION_OPEN_DOCUMENT_TREE picker: Downloads › sub › USE THIS FOLDER › ALLOW."""
    inside = False
    for _ in range(tries):
        xml = ui_dump()
        if ui_tap_text("ALLOW", "Allow"):
            time.sleep(3)
            return True
        if "documentsui" in xml:
            if inside and ui_tap_text("USE THIS FOLDER", "Use this folder"):
                time.sleep(1.5)
                continue
            if not inside and ui_tap_text(sub):
                inside = True
                time.sleep(1.5)
                continue
            if not inside:
                ui_tap_text("Downloads", "Download") or ui_tap_text("Show roots")
        time.sleep(1.2)
    return False


def sv5_arrange():
    sh("mkdir -p /sdcard/Download/at-bind")
    sh(f"pm clear {PKG}")          # one tab only, so the Shelf holds just this file
    sh(f"am start -W -n {COMP}")
    cdp.close()
    cdp.connect(60)
    cdp.wait("!!(window.Blazor && Blazor.navigateTo) && document.getElementById('app').children.length > 0", 60)
    _wv[0] = None
    pick_open("sv-arrange.pdf")
    mode("Arrange")
    cdp.wait("document.querySelectorAll('[data-shelf]').length >= 6", 40)
    st = cdp.js(BENCH)
    if not st["shelfVisible"]:
        if st["shelfHead"]:
            tap_xy(st["shelfHead"]["x"], st["shelfHead"]["y"])
        else:
            tap("Shelf", sel=".rb, button")
        time.sleep(1.5)
        st = cdp.js(BENCH)
    ours = [s for s in st["shelfVisible"]]
    start = len(st["order"])
    dropped = []
    for idx in (2, 0):          # shelf page 3, then page 1
        st = cdp.js(BENCH)
        if not st["shelfVisible"]:
            tap_xy(st["shelfHead"]["x"], st["shelfHead"]["y"]) if st["shelfHead"] else tap("Shelf", sel=".rb, button")
            time.sleep(1.5)
            st = cdp.js(BENCH)
        if len(st["shelfVisible"]) <= idx:
            R.check("SV-5 shelf pages reachable", False, {"bench": st, "controls": labels()})
            return
        src = st["shelfVisible"][idx]
        a = to_screen(src["x"], src["y"])
        d = to_screen(st["desk"]["x"], st["desk"]["y"] + st["desk"]["h"] * 0.3)
        how = longdrag(a, d, lambda: cdp.js(BENCH)["order"] != st["order"])
        after = cdp.js(BENCH)
        new = [i for i in after["order"] if i not in st["order"]]
        dropped.append({"shelf": src["key"], "new_ids": new, "order": after["order"], "gesture": how})
    st = cdp.js(BENCH)
    shot("sv5-two-on-desk")
    R.check("SV-5a long-press drag puts two shelf pages on the desk", len(st["order"]) == start + 2, {"drops": dropped, "desk_before": start})
    id_p3 = dropped[0]["new_ids"][0] if dropped[0]["new_ids"] else None
    sent = None
    if len(st["order"]) == start:
        # no drag landed: use the Reader's own "Send this page to a desk" so Bind is still exercised
        mode("Read")
        time.sleep(1)
        s1 = tap("Send this page to a desk", sel="button")
        time.sleep(1.5)
        pick1 = tap("Desk 1", "New desk", sel="[role=menu] *, .menu *, .chvd-card button, button")
        tap("Next page", sel="button")
        time.sleep(1)
        s2 = tap("Send this page to a desk", sel="button")
        time.sleep(1.5)
        tap("Desk 1", "New desk", sel="[role=menu] *, .menu *, .chvd-card button, button")
        mode("Arrange")
        time.sleep(1.5)
        st = cdp.js(BENCH)
        sent = {"send": s1, "desk_choice": pick1, "second": s2, "desk_now": len(st["order"]), "controls": labels() if len(st["order"]) == start else None}
        shot("sv5-sent-from-reader")
        R.check("SV-5a2 (tablet, other way) Reader › Send this page to a desk puts pages on the desk", len(st["order"]) >= start + 1, sent)
    before = st["order"][:]
    tried = []
    for way in ("first-to-end", "last-to-front"):
        st2 = cdp.js(BENCH)
        if len(st2["cards"]) < 2 or st2["order"] != before:
            break
        c0, c1 = st2["cards"][0], st2["cards"][-1]
        if way == "first-to-end":
            a, b = to_screen(c0["x"], c0["y"]), to_screen(c1["x"] + c1["w"] * 0.6, c1["y"])
        else:
            a, b = to_screen(c1["x"], c1["y"]), to_screen(c0["x"] - c0["w"] * 0.6, c0["y"])
        how = longdrag(a, b, lambda: cdp.js(BENCH)["order"] != before)
        tried.append(way + ": " + how)
    after = cdp.js(BENCH)["order"]
    shot("sv5-reordered")
    R.check("SV-5b long-press drag reorders pages on the desk", after != before and sorted(after) == sorted(before), {"before": before, "after": after, "tried": tried})
    mark_time()
    hit = tap("Bind all", "Bind desk", "Bind", sel=".ph-fab, .ph-pager, .rb, .bt-bind, button")
    time.sleep(2)
    time.sleep(1.5)
    ask = page_op_ask("Bind all")
    picker = folder_picker("at-bind")
    time.sleep(5)
    files = new_pdfs()
    shot("sv5-bound")
    got = None
    if files:
        rd, pages = read(files[-1], "sv5-bound.pdf")
        got = [int(m.group(1)) if (m := re.search(r"- page (\d+)", t)) else None for t in pages]
    msg = says()
    body = cdp.js("document.body.innerText") or ""
    leak = [l.strip()[:160] for l in body.splitlines() if "/data/" in l or "/cache/" in l]
    R.check("AT-21 after Bind all the message names the chosen folder, not an internal path", bool(files) and not leak and any("at-bind" in l for l in body.splitlines() if "Bound" in l),
            {"lines_with_Bound": [l.strip()[:160] for l in body.splitlines() if "Bound" in l], "internal_paths_on_screen": leak, "status": msg})
    want = [3 if i == id_p3 else 1 for i in after][-2:] if id_p3 else ([1, 2][:len(after)] if sent and after else None)
    R.check("SV-5c Bind all → folder chosen → bound PDF holds the desk's pages in the desk's order", bool(got and want and got[-len(want):] == want),
            {"button": hit, "picker": picker, "files": files, "saved_pages": got, "desk_order_as_pages": want, "app_says": says()})


def sv6_print():
    if not pick_open("sv-print.pdf")["opened"]:
        R.check("SV-6 file opened through the picker", False, None)
        return
    if phone():
        tap("More", sel=".ph-ib")
        tap("Print", sel=".ph-sheet *")
    else:
        tap("Print (Ctrl P)", "Print", sel=".rb, .lb-btn")
    time.sleep(2)
    btn = find("Print", sel="section.chvd-card .footer button") or find("Print", sel=".chvd-card button")
    mark_time()
    if btn:
        tap_xy(btn["x"], btn["y"])
    time.sleep(5)
    for _ in range(3):
        xml = ui_dump()
        if "Select a printer" in xml:
            ui_tap_text("Select a printer")
            time.sleep(1.5)
            ui_tap_text("Save as PDF")
            time.sleep(2)
        else:
            break
    xml = ui_dump()
    m = re.search(r'resource-id="com.android.printspooler:id/print_button"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', xml)
    if m:
        x1, y1, x2, y2 = map(int, m.groups())
        sh(f"input tap {(x1 + x2) // 2} {(y1 + y2) // 2}")
    time.sleep(4)
    shot("sv6-print-save")
    picker = save_picker()
    time.sleep(3)
    files = new_pdfs()
    vec = None
    if files:
        rd, pages = read(files[-1], "sv6-printed.pdf")
        if rd:
            vec = {"pages": len(pages), "text_chars": sum(len(t) for t in pages), "images": sum(len(p.images) for p in rd.pages), "marker": any("zephyrine" in t for t in pages)}
    R.check("SV-6 print → Android dialog → PDF is vector (text kept, no page images)", bool(vec and vec["text_chars"] > 1000 and vec["images"] == 0),
            {"card_button": btn, "spooler_button": bool(m), "picker": picker, "files": files, "pdf": vec})


def card_inputs():
    return cdp.js("(() => { " + VIS + " return [...document.querySelectorAll('.chvd-card input, [role=dialog] input, .ph-sheet input')].filter(vis).map(e => { const r = e.getBoundingClientRect(); return {type: e.type, ph: e.placeholder, x: r.left + r.width / 2, y: r.top + r.height / 2}; }); })()")


def card_buttons():
    return cdp.js("(() => { " + VIS + " return [...document.querySelectorAll('.chvd-card button, [role=dialog] button, .ph-sheet button')].filter(vis).map(e => (e.getAttribute('aria-label') || e.innerText || '').trim().replace(/\\s+/g, ' ').slice(0, 40)).filter(t => t); })()")


def doc_action(*names):
    """A whole-document action: tablet Document menu / rail; phone ⋮ sheet."""
    if phone():
        tap("More", sel=".ph-ib")
        time.sleep(1)
        return tap(*names, sel=".ph-sheet *")
    hit = tap(*names, sel=".rb, .lb-btn")
    if hit:
        return hit
    tap("Document actions", "Document", sel=".tb-doc, button")
    time.sleep(1)
    return tap(*names, sel="[role=menu] *, [role=menuitem], .tb-doc-menu *, .menu *, button")


def sv7_password():
    if not pick_open("sv-pass.pdf")["opened"]:
        R.check("SV-7 file opened through the picker", False, None)
        return
    mode("Protect")
    time.sleep(1)
    t = tool("Protect: Password", "Password", "Set a password", "Set password", "Encrypt") or doc_action("Password", "Set a password", "Protect with a password")
    time.sleep(1.5)
    ins = card_inputs()
    for n in range(2):
        now = [i for i in card_inputs() if i["type"] == "password"]
        if len(now) <= n:
            break
        tap_xy(now[n]["x"], now[n]["y"])
        time.sleep(0.8)
        sh("input text chuvadi1")
        time.sleep(0.8)
        if "mInputShown=true" in sh("dumpsys input_method | grep mInputShown"):
            sh("input keyevent KEYCODE_BACK")
            time.sleep(1)
    pw_state = cdp.js("[...document.querySelectorAll('.chvd-card input[type=password], [role=dialog] input[type=password], .ph-sheet input[type=password]')].map(e => e.value.length)")
    shot("sv7-card")
    btns = card_buttons()
    mark_time()
    hit = tap("Save protected copy", "Save a protected copy", "Protect", "Set password", "Encrypt", "Save", sel=".chvd-card button, [role=dialog] button, .ph-sheet button")
    time.sleep(2)
    picker = save_picker()
    time.sleep(3)
    files = new_pdfs()
    res = None
    if files:
        lp = os.path.join(OUT, "sv7-protected.pdf")
        adb("pull", files[-1], lp)
        try:
            r = PdfReader(lp)
            res = {"encrypted": r.is_encrypted, "opens_with_password": bool(r.decrypt("chuvadi1")) if r.is_encrypted else None, "pages": len(r.pages) if (not r.is_encrypted or r.decrypt("chuvadi1")) else None}
        except Exception as e:
            res = {"error": repr(e)[:120]}
    R.check("SV-7 password-protected copy saved: encrypted, opens with the password, 12 pages",
            bool(res and res.get("encrypted") and res.get("opens_with_password") and res.get("pages") == 12),
            {"tool": t, "fields": ins, "typed_lengths": pw_state, "card_buttons": btns, "button": hit, "picker": picker, "files": files, "pdf": res, "app_says": says()})
    R.check("SV-7b the picked original is still unencrypted", md5("sv-pass.pdf") == ORIG["sv-pass.pdf"], None)


def doc_save(case_id, name, action_labels, confirm_labels):
    if not pick_open(name)["opened"]:
        R.check(f"{case_id} file opened through the picker", False, None)
        return
    act = doc_action(*action_labels)
    time.sleep(2)
    shot(case_id.lower() + "-card")
    btns = card_buttons()
    mark_time()
    hit = None
    if not in_picker():
        hit = tap(*confirm_labels, sel=".chvd-card button, [role=dialog] button, .ph-sheet button")
        if not hit:
            hit = cdp.js("(() => { " + VIS + " const b = [...document.querySelectorAll('button')].filter(vis).find(e => /^(press|reduce|compress)\\b/i.test((e.innerText || '').trim()) && !e.closest('.rb, .lb-btn, [role=menu], .ph-row')); if (!b) return null; const r = b.getBoundingClientRect(); return {text: b.innerText.trim(), x: r.left + r.width / 2, y: r.top + r.height / 2, disabled: b.disabled}; })()")
            if hit:
                tap_xy(hit["x"], hit["y"])
        time.sleep(2)
    picker = save_picker() if case_id != "SV-8" or in_picker() else False
    time.sleep(6)
    files = new_pdfs()
    private = None
    if case_id == "SV-8":
        private = sh("su 0 find /data/user/0/in.chuvadi.reader /sdcard/Android/data/in.chuvadi.reader -newer /data/local/tmp/at-mark -iname '*press*' 2>/dev/null | head -5").strip().splitlines()
    if not files and case_id == "SV-8":
        folder_picker("at-bind", 6) if in_picker() else None
        time.sleep(4)
        files = new_pdfs()
    res = None
    if files:
        rd, pages = read(files[-1], case_id.lower() + "-out.pdf")
        res = {"pages": len(pages), "text_p1": "Discharge summary - page 1" in pages[0], "bytes": os.path.getsize(os.path.join(OUT, case_id.lower() + "-out.pdf"))}
    R.check(f"{case_id} {action_labels[0]} → saved to a new file: readable, 12 pages, text kept",
            bool(res and res["pages"] == 12 and res["text_p1"]),
            {"action": act, "card_buttons": btns, "button": hit, "picker": picker, "files": files, "files_inside_the_app_only": private, "pdf": res, "app_says": says(), "screen_lines": [l.strip()[:140] for l in (cdp.js("document.body.innerText") or "").splitlines() if re.search(r"press|saved|smaller|compress|kB|MB", l, re.I)][:8], "controls": None if act else labels()})


def sv8_compress():
    doc_save("SV-8", "sv-compress.pdf", ("Reduce file size", "Compress", "Compress…"), ("Reduce and save", "Save smaller copy", "Save a smaller copy", "Press and save", "Press", "Reduce", "Compress and save", "Compress", "Save"))


def sv9_flatten():
    doc_save("SV-9", "sv-flatten.pdf", ("Flatten", "Flatten…"), ("Flatten and save", "Flatten", "Save"))


def sv10_rotated():
    o = pick_open("sv-rotated.pdf")
    boxes = cdp.js("[...document.querySelectorAll('.rpage-wrap .rpage')].slice(0, 2).map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; })")
    shot("sv10-rotated")
    if phone() and len(boxes) < 2:
        boxes = boxes + [None]
    R.check("SV-10a a page with /Rotate 90 is shown turned (wider than tall), upright text",
            bool(o["opened"] and boxes and boxes[0] and boxes[0][0] > boxes[0][1]), {"open": o, "page_boxes_w_h": boxes})
    mode("Mark")
    tool("Mark: Rectangle", "Rectangle", "Box")
    r = cdp.js("(() => { const e = [...document.querySelectorAll('.rpage-wrap .rpage')].filter(e => e.getBoundingClientRect().width > 0)[0].getBoundingClientRect(); return [e.left, e.top, e.width, e.height]; })()")
    a = to_screen(r[0] + r[2] * 0.15, r[1] + r[3] * 0.2)     # top-left quarter as seen on screen
    b = to_screen(r[0] + r[2] * 0.40, r[1] + r[3] * 0.45)
    sh(f"input swipe {a[0]} {a[1]} {b[0]} {b[1]} 600")
    time.sleep(1.5)
    shot("sv10-marked")
    s = save_as()
    info = None
    if s["files"]:
        rd, pages = read(s["files"][-1], "sv10-saveas.pdf")
        base, _ = read("/sdcard/Download/sv-rotated.pdf", "sv10-original.pdf")
        if rd:
            info = {"saved": page_marks(rd), "original": page_marks(base), "pages": len(pages)}
    R.check("SV-10b mark on the rotated page is saved; the page keeps /Rotate 90 (placement: see sv10 screenshots and sv10-saveas.pdf)",
            bool(info and differs(info["saved"], info["original"]) and info["saved"]["rotate"] == 90), {"save": s, "page1": info})


def stamp_rect(reader, i=0):
    """Where the saved mark sits on the page, in points: the path the newest stamp XObject draws (its `re`, or its m/l/c points)."""
    try:
        pg = reader.pages[i]
        xo = pg["/Resources"]["/XObject"]
        name = sorted(k for k in xo.keys() if "Stamp" in k)[-1]
        d = xo[name].get_object().get_data().decode("latin-1")
        pts = []
        for m in re.finditer(r"([-\d.]+) ([-\d.]+) ([-\d.]+) ([-\d.]+) re", d):
            x, y, w, h = map(float, m.groups())
            pts += [(x, y), (x + w, y + h)]
        for m in re.finditer(r"([-\d.]+) ([-\d.]+) [ml]\b", d):
            pts.append((float(m.group(1)), float(m.group(2))))
        if not pts:
            return {"stream": d[:200]}
        return {"x0": round(min(p[0] for p in pts), 1), "y0": round(min(p[1] for p in pts), 1), "x1": round(max(p[0] for p in pts), 1), "y1": round(max(p[1] for p in pts), 1)}
    except Exception as e:
        return {"error": repr(e)[:200]}


PAGE0 = "(() => { const e = [...document.querySelectorAll('.rpage-wrap .rpage')].filter(e => e.getBoundingClientRect().width > 0)[0].getBoundingClientRect(); return [e.left, e.top, e.width, e.height, innerWidth, innerHeight]; })()"


def sv12_zoom():
    """Pinch with two fingers, then a mark by finger at that zoom: it must be saved where it was drawn."""
    if not pick_open("sv-zoom.pdf")["opened"]:
        R.check("SV-12 file opened through the picker", False, None)
        return
    # Phone-35 missed 3 of 6 rounds with the page unchanged (388 → 388): the pinch went in straight after the file opened,
    # while the page was still being laid out. Wait for a painted page whose width holds still, as a person would see it.
    cdp.wait("document.querySelectorAll('.rpage svg, .rpage img, .rpage canvas').length > 0", 20)
    r0, steady_w = cdp.js(PAGE0), False
    for _ in range(10):
        time.sleep(0.8)
        r_ = cdp.js(PAGE0)
        if abs(r_[2] - r0[2]) < 1:
            steady_w = True
            break
        r0 = r_
    c = to_screen(r0[4] / 2, r0[5] / 2)
    span = min(to_screen(r0[4], 0)[0], 1000)
    tries = []
    for attempt in (1, 2):
        touch("pinch", c[0], c[1], round(span * 0.25), round(span * 0.8), 600)
        time.sleep(2)
        r1 = cdp.js(PAGE0)
        vs = cdp.js("visualViewport.scale") or 1
        tries.append({"page_w_after": round(r1[2]), "visual_scale": vs})
        if r1[2] > r0[2] * 1.15 or vs > 1.15:
            break
    shot("sv12-pinched-out")
    ok = r1[2] > r0[2] * 1.15 or (cdp.js("visualViewport.scale") or 1) > 1.15
    R.check("SV-12a pinch out with two fingers makes the page bigger" + (" (second pinch)" if ok and len(tries) == 2 else ""), ok,
            {"page_w_before": round(r0[2]), "width_steady_before": steady_w, "tries": tries, "viewport": r0[4:]})
    mode("Mark")
    tool("Mark: Rectangle", "Rectangle", "Box")
    # the page that is under the upper-middle of the screen after the pinch (on the phone that is no longer page 1)
    pg = cdp.js("(() => { const ps = [...document.querySelectorAll('.rpage-wrap .rpage')]; const y = innerHeight * 0.34; const i = ps.findIndex(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.top <= y - 40 && r.bottom >= y + 110; }); if (i < 0) return null; const r = ps[i].getBoundingClientRect(); return [r.left, r.top, r.width, r.height, innerWidth, innerHeight, i]; })()")
    if not pg:
        R.check("SV-12b a page fills the upper-middle of the screen after the pinch", False, {"first_page": cdp.js(PAGE0)})
        return
    r, page_i = pg[:6], pg[6]
    x0, x1 = max(r[0], 0) + min(r[2], r[4]) * 0.22, max(r[0], 0) + min(r[2], r[4]) * 0.62
    y0, y1 = r[5] * 0.30, r[5] * 0.30 + 90
    a, b = to_screen(x0, y0), to_screen(x1, y1)
    touch("swipe", a[0], a[1], b[0], b[1], 900)       # raw touch events: the finger really ends at b
    time.sleep(1.5)
    shot("sv12-marked-at-zoom")
    r2 = cdp.js(f"(() => {{ const e = [...document.querySelectorAll('.rpage-wrap .rpage')][{page_i}].getBoundingClientRect(); return [e.left, e.top, e.width, e.height]; }})()")
    want = {"x0": round((x0 - r[0]) / r[2] * 595.28, 1), "x1": round((x1 - r[0]) / r[2] * 595.28, 1),
            "y1": round((1 - (y0 - r[1]) / r[3]) * 841.89, 1), "y0": round((1 - (y1 - r[1]) / r[3]) * 841.89, 1)}
    s = save_as()
    got = None
    if s["files"]:
        rd, pages = read(s["files"][-1], "sv12-saveas.pdf")
        got = stamp_rect(rd, page_i) if rd else None
    off = max(abs(got[k] - want[k]) for k in want) if got and "x0" in got else None
    R.check("SV-12b a rectangle drawn by finger at the pinched zoom is saved where it was drawn (within 6 pt)", off is not None and off <= 6,
            {"page": page_i + 1, "zoomed_page_css": [round(v) for v in r[:4]], "page_moved_during_draw": [round(v) for v in r2[:4]] != [round(v) for v in r[:4]], "drawn_pt": want, "saved_pt": got, "largest_offset_pt": off, "save": s})
    away = card_away() if phone() and cdp.js(FCARD) else None       # the phone's mark card lies over the middle of the screen
    # Fingers high and close together: on the phone the round Save button sits over the lower right of the page (R18b, R20)
    c2 = to_screen(r0[4] / 2, r0[5] * (0.22 if phone() else 0.36))
    k = span * 0.3 * r0[4] / to_screen(r0[4], 0)[0]       # half the finger spread, in page px
    under = cdp.js(f"(() => [{r0[4] / 2 - k}, {r0[4] / 2 + k}].map(x => {{ const e = document.elementFromPoint(x, {r0[5] * (0.22 if phone() else 0.36)}); return e ? (e.closest('.fcard') ? 'mark card' : e.closest('.mk-layer *, [data-mark], .mk-sel, .mk-handle') ? 'a mark or its handles' : e.closest('.rpage') ? 'page' : (e.className || e.tagName).toString().slice(0, 40)) : null; }}))()")
    touch("pinch", c2[0], c2[1], round(span * 0.6), round(span * 0.2), 600)
    time.sleep(2)
    r3 = cdp.js(PAGE0)
    R.check("SV-12c pinch in makes it smaller again", r3[2] < r1[2] * 0.9, {"page_w_zoomed": round(r1[2]), "page_w_after_pinch_in": round(r3[2]), "mark_card_put_away_by": away, "under_the_two_fingers": under, "mode": "Mark"})


def sv15_pinch_modes():
    """AT-27, the clean case: pinch out and in on the page in Read mode, then in Mark mode with a tool armed and no card up."""
    if not pick_open("sv-pinch.pdf")["opened"]:
        R.check("SV-15 file opened through the picker", False, None)
        return
    marks = "document.querySelectorAll('.mk-layer > *, .mk-layer svg > *').length"
    out = {}
    for m, arm in (("Read", None), ("Mark", ("Mark: Rectangle", "Rectangle", "Box"))):
        mode(m)
        time.sleep(1)
        if arm:
            tool(*arm)
            time.sleep(0.8)
        r0 = cdp.js(PAGE0)
        card = bool(cdp.js(FCARD)) if phone() else False
        at = cdp.js(f"(() => {{ const e = document.elementFromPoint({r0[4] / 2}, {r0[5] * 0.4}); return e ? (e.closest('.rpage') ? 'page' : (e.className || e.tagName).toString().slice(0, 40)) : null; }})()")
        c = to_screen(r0[4] / 2, r0[5] * 0.4)
        span = min(to_screen(r0[4], 0)[0], 1000)
        n0 = cdp.js(marks)
        touch("pinch", c[0], c[1], round(span * 0.25), round(span * 0.8), 600)
        time.sleep(2)
        r1 = cdp.js(PAGE0)
        shot(f"sv15-{m.lower()}-pinched-out")
        touch("pinch", c[0], c[1], round(span * 0.8), round(span * 0.25), 600)
        time.sleep(2)
        r2 = cdp.js(PAGE0)
        out[m] = {"under_the_fingers": at, "mark_card_up": card, "page_w": [round(r0[2]), round(r1[2]), round(r2[2])], "marks_before": n0, "marks_after": cdp.js(marks)}
        R.check(f"SV-15 {m} mode: pinch out makes the page bigger, pinch in smaller again, and no mark is left behind",
                r1[2] > r0[2] * 1.15 and r2[2] < r1[2] * 0.9 and out[m]["marks_after"] == n0, out[m])


def sv16_other_outputs():
    """First look at the other save-to-new-file paths: where does the output go, and can the person find it?"""
    if not pick_open("sv-more.pdf")["opened"]:
        R.check("SV-16 file opened through the picker", False, None)
        return
    for key, names in (("Export pages as images", ("Export pages as images",)), ("Split pages", ("Split pages…", "Split pages")), ("Merge files", ("Merge files…", "Merge files"))):
        cdp.js("Blazor.navigateTo('/reader')")
        time.sleep(1.5)
        mark_time()
        act = doc_action(*names)
        time.sleep(2.5)
        where = cdp.js("location.pathname")
        btns = cdp.js("(() => { " + VIS + " return [...document.querySelectorAll('main button, .chvd-card button, [role=dialog] button, .ph-sheet button')].filter(vis).map(b => { const r = b.getBoundingClientRect(); return {t: (b.innerText || b.getAttribute('aria-label') || '').trim().slice(0, 40), x: r.left + r.width / 2, y: r.top + r.height / 2, h: Math.round(r.height), disabled: b.disabled}; }).filter(b => b.t); })()") or []
        shot("sv16-" + key.split()[0].lower())
        go = next((b for b in btns if not b["disabled"] and re.match(r"^(export|split|merge|save|scatter|write|create|bind)\b", b["t"], re.I) and "…" not in b["t"][:1]), None)
        picker = None
        if go:
            tap_xy(go["x"], go["y"])
            time.sleep(2.5)
            xml = ui_dump()
            if "documentsui" in xml:
                picker = "folder" if ("USE THIS FOLDER" in xml.upper() or "at-bind" in xml) else "file"
                (folder_picker("at-bind", 10) if picker == "folder" else save_picker())
            time.sleep(6)
        seen = sh("find /storage/emulated/0/ -type f -newer /data/local/tmp/at-mark 2>/dev/null | grep -v -E '/Android/|/ui\\.xml$|window_dump' | head -8").strip().splitlines()
        private = sh("su 0 find /data/user/0/in.chuvadi.reader/cache/work /data/user/0/in.chuvadi.reader/files -type f -newer /data/local/tmp/at-mark 2>/dev/null | grep -v -E 'session|tabs|recent|\\.json$' | head -8").strip().splitlines()
        lines = [l.strip()[:150] for l in (cdp.js("document.body.innerText") or "").splitlines() if re.search(r"saved|wrote|export|split|merg|/data/|folder|images? ", l, re.I)][:10]
        shot("sv16-" + key.split()[0].lower() + "-after")
        R.check(f"SV-16 {key}: output lands where the person can find it (recorded: first look)",
                "n/a" if not act or not go else bool(seen) and not any("/data/" in l for l in lines),
                {"menu_item": act, "page": where, "buttons": [(b["t"], b["h"], b["disabled"]) for b in btns][:16], "pressed": go, "android_picker": picker,
                 "new_files_visible_to_the_person": seen, "new_files_only_inside_the_app": private, "screen_lines": lines})
        if in_picker():
            sh("input keyevent KEYCODE_BACK")


def sv11_excel():
    adb("push", os.path.join(FX, "test.xlsx"), "/sdcard/Download/sv-sheet.xlsx")
    sh("am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d 'file:///sdcard/Download/sv-sheet.xlsx' >/dev/null")
    global XLSX_MD5
    XLSX_MD5 = sh("md5sum /sdcard/Download/sv-sheet.xlsx").split()[0]
    time.sleep(2)
    cdp.js("Blazor.navigateTo('/')")
    time.sleep(1.5)
    tap("Open a document", sel=".ph-fab") if phone() else tap("Choose a document to open", "Open (Ctrl O)", "Open")
    time.sleep(2.5)
    picked, seen = picker_choose("sv-sheet.xlsx")
    if not picked:
        shot("picker-file-not-found")
        if in_picker():
            sh("input keyevent KEYCODE_BACK")
    ok = cdp.wait("document.querySelectorAll('.xv-cell').length > 0", 40)
    shot("sv11-grid")
    cells = cdp.js("(() => { " + VIS + " const c = [...document.querySelectorAll('.xv-cell')]; const withv = c.filter(e => (e.dataset.v || e.textContent || '').trim());"
                   " return {cells: c.length, filled: withv.length, sample: withv.slice(0, 6).map(e => [e.dataset.a, (e.dataset.v || e.textContent || '').trim().slice(0, 30)]),"
                   " hdr: document.querySelectorAll('.xv-colhdr, .xv-rowhdr').length, tabs: [...document.querySelectorAll('.xv-tab')].map(e => e.textContent.trim()), overflowX: document.documentElement.scrollWidth - innerWidth}; })()") if ok else None
    R.check("SV-11a Excel file opens as a grid with headers, sheet tabs and the cell text", bool(cells and cells["filled"] > 0 and cells["hdr"] > 0 and any("Chuvadi XLSX test cell" in v for _, v in cells["sample"])), cells)
    t = cdp.js("(() => { " + VIS + " const e = [...document.querySelectorAll('.xv-cell')].filter(vis).find(e => (e.dataset.v || e.textContent || '').includes('Chuvadi XLSX test cell')); if (!e) return null;"
               " const r = e.getBoundingClientRect(); return {a: e.dataset.a, x: r.left + Math.min(r.width / 2, 30), y: r.top + r.height / 2}; })()") if ok else None
    bar = None
    if t:
        tap_xy(t["x"], t["y"])
        bar = cdp.js("(() => { const b = document.querySelector('.xv-valbar'); if (!b) return null; const r = b.getBoundingClientRect();"
                     " return {shown: r.width > 0 && r.height > 0, addr: (document.querySelector('.xv-val-addr') || {}).textContent, text: (document.querySelector('.xv-val-text') || {}).textContent, h: Math.round(r.height)}; })()")
    shot("sv11-valuebar")
    R.check("SV-11b tapping a cell shows its address and full value in the value bar (H-23)",
            bool(bar and bar["shown"] and bar.get("text") and "Chuvadi XLSX test cell" in bar["text"] and (bar.get("addr") or "").strip() == (t or {}).get("a")),
            {"cell": t, "value_bar": bar})



RECT = lambda sel: cdp.js("(() => { " + VIS + f" const e = [...document.querySelectorAll({sel!r})].filter(vis)[0]; if (!e) return null; const r = e.getBoundingClientRect(); return {{x: r.left + r.width / 2, y: r.top + r.height / 2, w: Math.round(r.width), h: Math.round(r.height), left: r.left, top: r.top, right: r.right, bottom: r.bottom, text: (e.innerText || '').trim().slice(0, 60)}}; }})()")
CLOSEQ = ("(() => { " + VIS + " const q = [...document.querySelectorAll('.closeq')].filter(vis)[0]; if (!q) return null; const r = q.getBoundingClientRect();"
          " return {title: (q.querySelector('.closeq-title') || {}).innerText, text: (q.querySelector('.closeq-text') || {}).innerText, inside_screen: r.left >= 0 && r.top >= 0 && r.right <= innerWidth + 1 && r.bottom <= innerHeight + 1,"
          " buttons: [...q.querySelectorAll('button')].map(b => { const k = b.getBoundingClientRect(); return {t: b.innerText.trim(), x: k.left + k.width / 2, y: k.top + k.height / 2, w: Math.round(k.width), h: Math.round(k.height), top_el: (document.elementFromPoint(k.left + k.width / 2, k.top + k.height / 2) || {}) === b}; })}; })()")


def close_tab_by_touch(name):
    if phone():
        t = RECT(".ph-t")
        if t:
            tap_xy(t["x"], t["y"])
            time.sleep(1.2)
        x = RECT(f".ph-tab-x[aria-label='Close {name}']")
    else:
        # 12d: on the tablet Close lives in Document ▾ (the tab's own × is hidden there)
        tap("Document actions", "Document", sel=".tb-doc, button")
        time.sleep(1.2)
        x = cdp.js("(() => { " + VIS + " const b = [...document.querySelectorAll('button, [role=menuitem]')].filter(vis).find(e => (e.innerText || '').trim().split('\\n')[0].trim() === 'Close' && (() => { let p = e; for (let i = 0; i < 5 && p; i++) { p = p.parentElement; if (p && /Flatten/.test(p.innerText || '')) return true; } return false; })()); if (!b) return null; const r = b.getBoundingClientRect(); return {x: r.left + r.width / 2, y: r.top + r.height / 2, w: Math.round(r.width), h: Math.round(r.height), text: 'Document ▾ › Close'}; })()")
        if x:
            tap_xy(x["x"], x["y"])
            time.sleep(1.5)
        return x or {"close_item": None, "menu_items": labels()}
    if x:
        tap_xy(x["x"], x["y"])
        time.sleep(1.5)
    return x


def sv13_close_card():
    """D-190: closing a tab with unsaved marks asks first. All by touch."""
    name = "sv-close.pdf"
    if not pick_open(name)["opened"]:
        R.check("SV-13 file opened through the picker", False, None)
        return
    mode("Mark")
    tool("Mark: Rectangle", "Rectangle", "Box")
    r = cdp.js(PAGE0)
    a, b = to_screen(max(r[0], 0) + min(r[2], r[4]) * 0.25, max(r[1], 0) + 150), to_screen(max(r[0], 0) + min(r[2], r[4]) * 0.6, max(r[1], 0) + 250)
    sh(f"input swipe {a[0]} {a[1]} {b[0]} {b[1]} 600")
    time.sleep(1.5)
    marks = "document.querySelectorAll('.mk-layer > *, .mk-layer svg > *').length"
    n0 = cdp.js(marks)
    if phone() and cdp.js(FCARD):
        card_away()
    x = close_tab_by_touch(name)
    q = cdp.js(CLOSEQ)
    shot("sv13-close-card")
    small = [b for b in (q or {}).get("buttons", []) if b["h"] < 44 or b["w"] < 44]
    R.check("SV-13a closing a tab with an unsaved mark asks first (card names the file; Save as…, Discard, Cancel)",
            bool(q and name in (q.get("title") or "") and {"Discard", "Cancel"} <= {b["t"] for b in q["buttons"]} and any(b["t"].startswith("Save") for b in q["buttons"])),
            {"close_control": x, "marks_on_page": n0, "card": q})
    if not q:
        R.check("SV-13 close card shown", False, {"controls": labels()})
        return
    R.check("SV-13b the card is whole on screen, its buttons are on top and each is at least 44 px", bool(q["inside_screen"] and not small and all(b["top_el"] for b in q["buttons"])),
            {"inside_screen": q["inside_screen"], "smaller_than_44": small, "buttons": [(b["t"], b["w"], b["h"], b["top_el"]) for b in q["buttons"]]})
    c = next(b for b in q["buttons"] if b["t"] == "Cancel")
    tap_xy(c["x"], c["y"])
    time.sleep(1.5)
    still = cdp.js("(() => { const t = [...document.querySelectorAll('.rtab-name, .ph-t, .ph-row-l')].map(e => e.textContent.trim()); return t; })()")
    R.check("SV-13c Cancel: the card goes, the tab and its mark stay", cdp.js(CLOSEQ) is None and any(name in t for t in still or []) and cdp.js(marks) >= n0,
            {"card_gone": cdp.js(CLOSEQ) is None, "tabs": still, "marks_before": n0, "marks_after": cdp.js(marks)})
    if phone():
        h = RECT(".ph-sheet .ph-sheet-a, .ph-handle")
        if h and not RECT(f".ph-tab-x[aria-label='Close {name}']"):
            pass
    # second time: Save as…
    mark_time()
    if not cdp.js(CLOSEQ):
        if phone() and RECT(f".ph-tab-x[aria-label='Close {name}']"):
            k = RECT(f".ph-tab-x[aria-label='Close {name}']")
            tap_xy(k["x"], k["y"])
            time.sleep(1.5)
        else:
            close_tab_by_touch(name)
    q2 = cdp.js(CLOSEQ)
    sa = next((b for b in (q2 or {}).get("buttons", []) if b["t"].startswith("Save as")), None)
    picker, files, pages = False, [], None
    if sa:
        tap_xy(sa["x"], sa["y"])
        picker = save_picker()
        time.sleep(4)
        files = new_pdfs()
    got = None
    if files:
        rd, pages = read(files[-1], "sv13-closed-saveas.pdf")
        got = page_marks(rd) if rd else None
    time.sleep(1.5)
    tabs = cdp.js("[...document.querySelectorAll('.rtab-name, .ph-row-l, .ph-t')].map(e => e.textContent.trim())")
    R.check("SV-13d Save as… from the card: Android's picker, the new file has the mark, then the tab closes",
            bool(files and got and (got["annots"] or got["xobjects"]) and pages and len(pages) == 12 and cdp.js(CLOSEQ) is None and not any(t == name for t in tabs or [])),
            {"card_again": bool(q2), "picker": picker, "files": files, "pdf": got, "pages": len(pages) if pages else None, "tabs_after": tabs, "card_still_up": cdp.js(CLOSEQ)})
    shot("sv13-after-saveas")


def sv14_excel_resize():
    """D-190: Excel columns and rows resized on screen by finger (viewing only). Runs on the sheet SV-11 left open."""
    if not cdp.js("document.querySelectorAll('.xv-colhdr').length > 0"):
        R.check("SV-14 Excel sheet on screen", False, {"controls": labels()})
        return
    COL = "(() => { const e = [...document.querySelectorAll('.xv-colhdr')].find(e => e.textContent.trim() === 'A'); if (!e) return null; const r = e.getBoundingClientRect(); return {left: r.left, right: r.right, top: r.top, bottom: r.bottom, w: r.width, h: r.height, own: e.classList.contains('own')}; })()"
    ROW = "(() => { const e = [...document.querySelectorAll('.xv-rowhdr')].find(e => e.textContent.trim() === '2'); if (!e) return null; const r = e.getBoundingClientRect(); return {left: r.left, right: r.right, top: r.top, bottom: r.bottom, w: r.width, h: r.height, own: e.classList.contains('own')}; })()"
    c0 = cdp.js(COL)
    a, b = to_screen(c0["right"] - 1, (c0["top"] + c0["bottom"]) / 2), to_screen(c0["right"] + 70, (c0["top"] + c0["bottom"]) / 2)
    touch("swipe", a[0], a[1], b[0], b[1], 700)
    time.sleep(1.5)
    c1 = cdp.js(COL)
    how = "plain drag"
    if c1 and c1["w"] - c0["w"] <= 40:
        touch("longdrag", a[0], a[1], b[0], b[1], 700, 900)     # Mobile UI 1720924: resize by finger takes a hold
        time.sleep(1.5)
        c1 = cdp.js(COL)
        how = "hold, then drag"
    shot("sv14-column-wider")
    R.check("SV-14a dragging column A's right edge with a finger makes it wider (about 70 px)", bool(c1 and c1["w"] - c0["w"] > 40), {"width_before": round(c0["w"]), "width_after": round(c1["w"]) if c1 else None, "marked_own": c1 and c1["own"], "header_h": round(c0["h"]), "gesture": how})
    r0 = cdp.js(ROW)
    a, b = to_screen((r0["left"] + r0["right"]) / 2, r0["bottom"] - 1), to_screen((r0["left"] + r0["right"]) / 2, r0["bottom"] + 40)
    touch("longdrag" if how != "plain drag" else "swipe", a[0], a[1], b[0], b[1], 700, *([900] if how != "plain drag" else []))
    time.sleep(1.5)
    r1 = cdp.js(ROW)
    R.check("SV-14b dragging row 2's lower edge with a finger makes it taller (about 40 px)", bool(r1 and r1["h"] - r0["h"] > 20), {"height_before": round(r0["h"]), "height_after": round(r1["h"]) if r1 else None, "marked_own": r1 and r1["own"], "header_w": round(r0["w"])})
    rs = RECT(".xv-resetsizes")
    R.check("SV-14c the reset-sizes control is offered and is a touch-sized target (44 px)", bool(rs and rs["h"] >= 44 and rs["w"] >= 44), {"reset": rs})
    cell = cdp.js("(() => { const e = [...document.querySelectorAll('.xv-cell')].find(e => (e.dataset.v || e.textContent || '').includes('Chuvadi XLSX test cell')); if (!e) return null; const r = e.getBoundingClientRect(); return {w: Math.round(r.width), text_w: Math.round((e.querySelector('.xv-s') || e).getBoundingClientRect().width)}; })()")
    if rs:
        tap_xy(rs["x"], rs["y"])
        time.sleep(1.2)
        c2 = cdp.js(COL)
        R.check("SV-14d reset puts the sizes back", bool(c2 and abs(c2["w"] - c0["w"]) < 2), {"width_start": round(c0["w"]), "width_after_reset": round(c2["w"]) if c2 else None, "cell_while_wide": cell})
    md = sh("md5sum /sdcard/Download/sv-sheet.xlsx").split()[0]
    R.check("SV-14e the workbook file is not changed by resizing (viewing only)", md == XLSX_MD5, {"md5_before": XLSX_MD5, "md5_after": md})



XLSX_MD5 = None
try:
    RUNCFG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "run.json")))
except Exception:
    RUNCFG = {}
HELD = bool(RUNCFG.get("patch33"))          # D-198: redaction held back, page operations ask first, conditional colours skipped


def page_op_ask(where, record=True):
    """D-198: before a page operation the Reader names what the new file leaves out. Record it, answer Continue."""
    q = cdp.js("(() => { const c = document.querySelector('.pageopq'); if (!c) return null; const r = c.getBoundingClientRect();"
               " return {title: (c.querySelector('.closeq-title') || {}).innerText, text: (c.querySelector('.closeq-text') || {}).innerText.slice(0, 400),"
               " inside: r.left >= 0 && r.top >= 0 && r.right <= innerWidth + 1 && r.bottom <= innerHeight + 1,"
               " buttons: [...c.querySelectorAll('button')].map(b => { const k = b.getBoundingClientRect(); return {t: b.innerText.trim(), x: k.left + k.width / 2, y: k.top + k.height / 2, w: Math.round(k.width), h: Math.round(k.height)}; })}; })()")
    if HELD and record:
        small = [b for b in (q or {}).get("buttons", []) if b["h"] < 44]
        if not q and RUNCFG.get("at45", True):
            # AT-45 (a), patch 41/42: the question comes only when something would be lost; these fixtures are plain
            R.check(f"D-198 {where}: plain files, nothing to lose: no question (AT-45 (a))", True, None)
        else:
            R.check(f"D-198 {where}: asks first, names what the new file leaves out, Continue and Cancel at least 44 px, whole on screen",
                    bool(q and "will not have" in (q.get("title") or "") and q["inside"] and not small and {"Continue", "Cancel"} <= {b["t"] for b in q["buttons"]}), q)
    if q:
        c = next((b for b in q["buttons"] if b["t"] == "Continue"), None)
        if c:
            tap_xy(c["x"], c["y"])
            time.sleep(2)
    return q


def sv4_held():
    """D-198: redaction is held back; Protect keeps its other tools and says when redaction returns."""
    if not pick_open("sv-redact.pdf")["opened"]:
        R.check("SV-4 file opened through the picker", False, None)
        return
    mode("Protect")
    time.sleep(1.5)
    lab = labels()
    st = cdp.js("(() => { " + VIS + " return [...document.querySelectorAll('button, [role=menuitem]')].filter(vis).filter(b => /redact/i.test((b.innerText || '') + (b.getAttribute('aria-label') || '') + (b.title || ''))).map(b => ({t: (b.innerText || b.getAttribute('aria-label') || '').trim().slice(0, 40), disabled: b.disabled || b.getAttribute('aria-disabled') === 'true', title: (b.title || '').slice(0, 80)})); })()")
    # patch 34 (AT-30): a tap on a greyed redaction tool answers with the line
    g = cdp.js("(() => { " + VIS + " const b = [...document.querySelectorAll('button, [role=menuitem]')].filter(vis).find(b => /redact/i.test((b.getAttribute('aria-label') || '') + (b.title || '')) && (b.disabled || b.getAttribute('aria-disabled') === 'true' || b.classList.contains('held'))); if (!b) return null; const r = b.getBoundingClientRect(); return {x: r.left + r.width / 2, y: r.top + r.height / 2, label: (b.getAttribute('aria-label') || b.title || '').slice(0, 60)}; })()")
    t = None
    if g:
        tap_xy(g["x"], g["y"])
        time.sleep(1.2)
        t = g
    body = cdp.js("document.body.innerText") or ""
    said = "Redaction comes back with the next update" in body
    shot("sv4-tap-greyed")
    R.check("SV-4t (AT-30) a tap on a greyed redaction tool shows why (\"Redaction comes back with the next update\")", bool(g and said), {"tapped": g, "line_on_screen": said})
    srb = cdp.js("(() => { " + VIS + " const b = [...document.querySelectorAll('button')].filter(vis).find(b => /save redacted copy/i.test((b.innerText || '') + (b.getAttribute('aria-label') || '') + (b.title || ''))); if (!b) return null; const r = b.getBoundingClientRect(); return {x: r.left + r.width / 2, y: r.top + r.height / 2, disabled: b.disabled || b.getAttribute('aria-disabled') === 'true'}; })()")
    if srb:
        mark_time()
        if not srb["disabled"]:
            tap_xy(srb["x"], srb["y"])
            time.sleep(2.5)
        picked = in_picker()
        if picked:
            sh("input keyevent KEYCODE_BACK")
            time.sleep(1)
        said2 = "Redaction comes back with the next update" in (cdp.js("document.body.innerText") or "")
        R.check("SV-4s (AT-30) \"Save redacted copy\" is hidden while redaction is held, or says why and writes nothing",
                bool(srb["disabled"] or (said2 and not picked and not new_pdfs())), {"button": srb, "picker_opened": picked, "line_on_screen": said2, "new_files": new_pdfs()})
    else:
        R.check("SV-4s (AT-30) \"Save redacted copy\" is hidden while redaction is held, or says why and writes nothing", True, {"button": None})
    boxes = cdp.js("(document.body.innerText.match(/(\\d+) box/) || [])[1] || null")
    shot("sv4-held")
    R.check("SV-4h (D-198) redaction is held back: no redaction box can be drawn and the Reader says it comes back with the next update",
            boxes in (None, "0") and (said or (st and all(x["disabled"] for x in st))), {"redact_controls": st, "tool_tapped": t, "message_on_screen": said, "boxes": boxes})
    keep = [x for x in ("Password", "Flatten", "Stamp", "Watermark", "Sign") if any(x.lower() in (l or "").lower() for l in (lab or []))]
    R.check("SV-4k (D-198) Protect keeps password, flatten, stamp, watermark and signing", len(keep) >= 3, {"found": keep, "controls": lab})



# ---------------------------------------------------------------- round 18: patch 35 (Reader main 4ffd755)
R18 = bool(RUNCFG.get("r18"))
TAMIL = "சுவடி 😀"
SHARED_TEXT_MSG = "Chuvadi opens shared files. Text or a link shared on its own isn't a file, so there is nothing to open."
NOT_HELD = "can't be saved into the file yet"
TABNAME = "(() => (((document.querySelector('.rtab.active .rtab-name') || document.querySelector('.ph-t')) || {}).textContent || '').trim())()"
BODY = "(document.body.innerText || '')"


def set_text(value):
    """Put text into the focused mark box the way an IME commit does (adb `input text` can't type Tamil or emoji)."""
    return cdp.js("(() => { const e = document.activeElement && document.activeElement.tagName === 'TEXTAREA' ? document.activeElement : document.querySelector('textarea.mk-ta, .mk-layer textarea, textarea');"
                  " if (!e) return null; e.focus(); const set = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set;"
                  f" set.call(e, {json.dumps(value)}); e.dispatchEvent(new InputEvent('input', {{bubbles: true, inputType: 'insertText', data: {json.dumps(value)}}})); e.dispatchEvent(new Event('change', {{bubbles: true}})); return e.value; }})()")


def new_text_mark(x_pt=300, y_pt=420):
    mode("Mark")
    tool("Mark: Text", "Text")
    x, y = page_pt(0, x_pt, y_pt)
    tap_xy(x, y)
    if cdp.js("document.activeElement && document.activeElement.tagName") != "TEXTAREA":
        bx = cdp.js("(() => { const e = document.querySelector('textarea.mk-ta, textarea'); if (!e) return null; const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
        if bx:
            tap_xy(bx[0], bx[1])


def keyboard_away():
    if "mInputShown=true" in sh("dumpsys input_method | grep mInputShown"):
        sh("input keyevent KEYCODE_BACK")
        time.sleep(1.2)


def resumed():
    return PKG in sh("dumpsys activity activities | grep -m1 topResumedActivity")


def dismiss_messages():
    """Close every message the app is showing (they stay until closed and can cover the Open button)."""
    for _ in range(8):
        x = RECT(".msg .msg-x, .toast button, .toast [aria-label*='Dismiss']")
        if not x:
            break
        tap_xy(x["x"], x["y"])
        time.sleep(0.4)


def share_from_files(name):
    """Android's Files app: Downloads, long-press the file, Share, then Chuvadi in the share sheet.
    The Files app is stopped first: it keeps the last selection, and a second long-press then shares two files (round 18)."""
    sh("am force-stop com.google.android.documentsui", timeout=30)
    time.sleep(1)
    sh("am start -a android.intent.action.VIEW -t vnd.android.document/root -d 'content://com.android.externalstorage.documents/root/primary' >/dev/null 2>&1")
    time.sleep(3)
    ui_tap_text("Downloads", "Download")
    time.sleep(2)
    ui_tap_text("List view")
    for _ in range(12):
        xml = ui_dump()
        m = re.search(r'text="%s"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"' % re.escape(name), xml)
        if m:
            x1, y1, x2, y2 = map(int, m.groups())
            sh(f"input swipe {(x1 + x2) // 2} {(y1 + y2) // 2} {(x1 + x2) // 2} {(y1 + y2) // 2} 900")
            break
        sh("input swipe 540 1600 540 900 300")
        time.sleep(0.8)
    time.sleep(1.5)
    ui_tap_text("Share")
    time.sleep(3)
    picked = None
    for _ in range(3):
        picked = ui_tap_text("Chuvadi", "Chuvadi Reader")
        if picked:
            break
        sh("input swipe 540 1900 540 1200 300", timeout=30)
        time.sleep(1.2)
    if not picked:
        sh("am force-stop com.google.android.documentsui", timeout=30)
        sh(f"am start -n {COMP}", timeout=60)
    return picked


def sv17_d205():
    """D-205: text, Markdown and HTML through Open with and through Share; shared text with no file says so."""
    files = {"r18-notes.txt": ("text/plain", "Chuvadi text file\nsecond line\n"),
             "r18-notes.md": ("text/markdown", "# Chuvadi notes\n\nA *Markdown* file.\n"),
             "r18-page.html": ("text/html", "<!doctype html><title>Chuvadi page</title><h1>Chuvadi page</h1><p>An HTML file.</p>\n"),
             "r18-shared.txt": ("text/plain", "Shared text file\n"),
             "r18-shared.md": ("text/markdown", "# Shared notes\n\nSent with Share.\n"),
             "r18-shared.html": ("text/html", "<!doctype html><title>Shared page</title><h1>Shared page</h1>\n")}
    from lib import push_media, open_with, as_shell_user
    fresh_app()
    cdp.js("Blazor.navigateTo('/')")      # R24: started on Arrange, incoming files went to the shelf (AT-46, SV-31)
    time.sleep(1.5)
    for name, (mime, body) in files.items():
        p = os.path.join(OUT, name)
        open(p, "w", encoding="utf-8").write(body)
    for name, (mime, _) in files.items():
        uri = push_media(os.path.join(OUT, name), name)
        before = cdp.js("document.querySelectorAll('.rtab, .ph-row').length")
        how = "Share" if "shared" in name else "Open with"
        if how == "Open with":
            open_with(uri, mime)
        else:
            if not share_from_files(name):
                R.check(f"SV-17 D-205 Share: Chuvadi is in the share sheet for {name}", False, {"share_sheet": "Chuvadi not listed"})
        stem = name.rsplit(".", 1)[0]
        cdp.close()
        cdp.connect(60)
        ok = cdp.wait(f"{TABNAME}.startsWith('{stem}')", 40)
        word = {"r18-notes.txt": "Chuvadi text file", "r18-notes.md": "Chuvadi notes", "r18-page.html": "An HTML file",
                "r18-shared.txt": "Shared text file", "r18-shared.md": "Sent with Share", "r18-shared.html": "Shared page"}[name]
        time.sleep(2)
        shown = word in ui_dump() or word in (cdp.js(BODY) or "")
        shot(f"r18-d205-{name}")
        R.check(f"SV-17 D-205 {how}: {name} ({mime}) opens in a tab and shows its content", bool(ok and shown),
                {"uri": uri, "tab": cdp.js(TABNAME), "content_seen": shown, "tabs_before": before, "app_says": says()})
    # shared plain text (a link), no file
    tabs0 = cdp.js("[...document.querySelectorAll('.rtab-name, .ph-row-l')].map(e => e.textContent.trim())")
    as_shell_user(f"am start -a android.intent.action.SEND -t text/plain --es android.intent.extra.TEXT 'https://example.org/chuvadi' -p {PKG}")
    cdp.close()
    cdp.connect(60)
    said = cdp.wait(f"{BODY}.includes({json.dumps(SHARED_TEXT_MSG[:40])})", 15)
    shot("r18-d205-shared-text")
    tabs1 = cdp.js("[...document.querySelectorAll('.rtab-name, .ph-row-l')].map(e => e.textContent.trim())")
    R.check("SV-17 D-205 shared text with no file: the message is on screen and no tab opens", bool(said) and tabs1 == tabs0,
            {"message_seen": bool(said), "app_says": says(), "tabs_before": tabs0, "tabs_after": tabs1})
    # UI31 (patch 35): at most three messages at once, and error messages go by themselves after 15 s.
    # Round 18-pre (patch 34) phone: four stayed up for 3+ minutes and covered the Open button.
    for i in range(4):
        as_shell_user(f"am start -a android.intent.action.SEND -t text/plain --es android.intent.extra.TEXT 'https://example.org/{i}' -p {PKG}")
        time.sleep(1.5)
    n_up = cdp.js("document.querySelectorAll('.msg').length")
    shot("r18-ui31-messages")
    time.sleep(17)
    n_later = cdp.js("document.querySelectorAll('.msg').length")
    R.check("SV-17 UI31 four messages in a row: at most three shown, and they go by themselves within 15 s", n_up is not None and n_up <= 3 and n_later == 0,
            {"shown_at_once": n_up, "still_up_after_17s": n_later})
    dismiss_messages()


def sv18_back_cancel():
    """P-10 / D-205: Back on a question card acts as Cancel; the next Back that would leave asks again."""
    name = "sv-back.pdf"
    dismiss_messages()
    if not pick_open(name)["opened"]:
        R.check("SV-18 file opened through the picker", False, None)
        return
    new_text_mark()
    for ch in "backmark":
        sh(f"input text {ch}")
        time.sleep(0.15)
    keyboard_away()
    if phone() and cdp.js(FCARD):
        card_away()
    q = None
    trail = []
    for _ in range(14):         # Back until the close question shows (a sheet, a card or other tabs may go first)
        sh("input keyevent KEYCODE_BACK")
        time.sleep(1.5)
        q = cdp.js(CLOSEQ)
        trail.append({"tab": cdp.js(TABNAME), "url": cdp.js("location.pathname"), "question": bool(q)})
        if q or not resumed():
            break
    shot("r18-back-question")
    R.check("SV-18a Back that would leave with an unsaved mark asks first", bool(q) and resumed(), {"question": q, "app_in_front": resumed(), "each_back": trail})
    if not q:
        return
    sh("input keyevent KEYCODE_BACK")
    time.sleep(1.5)
    gone = cdp.js(CLOSEQ) is None
    tabs = cdp.js("[...document.querySelectorAll('.rtab-name, .ph-t, .ph-row-l')].map(e => e.textContent.trim())")
    marktxt = "backmark" in (cdp.js("[...document.querySelectorAll('textarea, .mk-layer')].map(e => e.value || e.textContent).join(' ')") or "")
    shot("r18-back-on-question")
    R.check("SV-18b Back on the question is Cancel: the question goes, the app and the tab with its mark stay",
            gone and resumed() and any(name.rsplit('.', 1)[0] in (t or "") for t in tabs or []) and marktxt,
            {"question_gone": gone, "app_in_front": resumed(), "tabs": tabs, "mark_still_there": marktxt})
    q2 = None
    for _ in range(3):
        sh("input keyevent KEYCODE_BACK")
        time.sleep(1.5)
        q2 = cdp.js(CLOSEQ)
        if q2 or not resumed():
            break
    R.check("SV-18c the next Back that would leave asks again", bool(q2) and resumed(), {"question": q2, "app_in_front": resumed()})
    if q2:
        d = next((b for b in q2["buttons"] if b["t"] == "Discard"), None)
        if d:
            tap_xy(d["x"], d["y"])
            time.sleep(2)
    if not resumed():
        sh(f"am start -n {COMP}")
        time.sleep(2)
        cdp.close(); cdp.connect(60)
    # page-operation question (D-198): Back = Cancel, nothing written
    if pick_open("sv-back2.pdf")["opened"]:
        mark_time()
        act = doc_action("Split pages…", "Split pages")
        time.sleep(2.5)
        tap("Use current: sv-back2.pdf", "Use current", sel="main button, .chvd-card button, [role=dialog] button, .ph-sheet button")
        time.sleep(2)
        btns = cdp.js("(() => { " + VIS + " return [...document.querySelectorAll('main button, .chvd-card button, [role=dialog] button, .ph-sheet button')].filter(vis).map(b => { const r = b.getBoundingClientRect(); return {t: (b.innerText || '').trim().slice(0, 40), x: r.left + r.width / 2, y: r.top + r.height / 2, disabled: b.disabled}; }).filter(b => b.t); })()") or []
        go = next((b for b in btns if not b["disabled"] and re.match(r"^(split|save|write)\b", b["t"], re.I)), None)
        pq = None
        if go:
            tap_xy(go["x"], go["y"])
            time.sleep(2)
            pq = cdp.js("(() => { const c = document.querySelector('.pageopq'); return c ? (c.innerText || '').slice(0, 200) : null; })()")
        if pq:
            sh("input keyevent KEYCODE_BACK")
            time.sleep(2)
            after = cdp.js("(() => !!document.querySelector('.pageopq'))()")
            shot("r18-back-on-pageop")
            R.check("SV-18d Back on the page-operation question is Cancel: the question goes, nothing is written, the app stays",
                    not after and resumed() and not in_picker() and not new_pdfs(), {"question": pq, "still_up": after, "app_in_front": resumed(), "new_files": new_pdfs()})
            if in_picker():
                sh("input keyevent KEYCODE_BACK")
        else:
            R.check("SV-18d Back on the page-operation question is Cancel", "n/a (no page-operation question reached)", {"menu_item": act, "buttons": [b["t"] for b in btns][:12], "pressed": go})


def sv19_tamil_mark():
    """D-210: Tamil and emoji in a text mark are refused with a clear sentence naming them; nothing half-written; plain Latin (é) saves."""
    name = "sv-tamil.pdf"
    if not pick_open(name)["opened"]:
        R.check("SV-19 file opened through the picker", False, None)
        return
    new_text_mark()
    v = set_text(TAMIL)
    keyboard_away()
    if phone() and cdp.js(FCARD):
        card_away()
    before = md5(name)
    s = save_as()
    body = (cdp.js(BODY) or "") + "\n" + "\n".join(s["app_says"] or [])
    line = next((l.strip() for l in body.splitlines() if NOT_HELD in l), None)
    still = TAMIL in (cdp.js("[...document.querySelectorAll('textarea, .mk-layer')].map(e => e.value || e.textContent).join(' ')") or "")
    shot("r18-tamil-refused")
    if in_picker():
        sh("input keyevent KEYCODE_BACK")
    in_sheet = None
    # R23: the old "open the Marks sheet" click hit the phone's tab line and switched to another tab; dropped (AT-42 is filed)
    R.check("SV-19a D-210 Tamil and emoji in a mark: the save is refused with a sentence naming them (\"…can't be saved into the file yet: …\"), on screen when it happens",
            bool(line and "த" in line or line and "😀" in line), {"typed": v, "line": line, "button": s.get("button"), "picker": s.get("picker"), "app_says": s.get("app_says"), "in_marks_sheet_when_opened": in_sheet})
    left = {f: sh(f"stat -c %s '{f}'").strip() for f in s["files"]}
    R.check("SV-19b …nothing is written (no new file, the picked file unchanged) and the mark stays on screen",
            not s["files"] and md5(name) == before and still, {"new_files": s["files"], "sizes_bytes": left, "picker_opened": s["picker"], "original_unchanged": md5(name) == before, "mark_on_screen": still})
    # Latin-1 is held: café saves and the saved text reads back
    new_text_mark(300, 300)
    set_text("cafe naive")   # ASCII first so the box exists
    set_text("café")
    keyboard_away()
    # the Tamil mark is still there and would refuse the save: remove it by clearing its text
    cdp.js("[...document.querySelectorAll('textarea')].forEach(e => { if (e.value.includes('சுவடி')) { const set = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set; set.call(e, 'tamil gone'); e.dispatchEvent(new InputEvent('input', {bubbles: true})); e.dispatchEvent(new Event('change', {bubbles: true})); } })")
    if phone() and cdp.js(FCARD):
        card_away()
    s2 = save_as()
    pages = None
    if s2["files"]:
        rd, pages = read(s2["files"][-1], "sv19-latin.pdf")
    R.check("SV-19c plain Latin (é) in a mark still saves and reads back", bool(pages and "café" in " ".join(pages)), {"files": s2["files"], "app_says": s2["app_says"]})
    said = " ".join(s2["app_says"] or []) + " " + (cdp.js("[...document.querySelectorAll('.fcard, .ph-sheet')].map(e => e.innerText).join(' ')") or "")
    R.check("SV-19d (BUG-23/24) the save says where it went", bool(s2["files"]) and bool(re.search(r"Download|saved|folder", said, re.I)), {"app_says": s2["app_says"]})


def sv20_tamil_pagenumbers():
    """D-211 / D-217 / D-223(2): Tamil in page numbers. Build log 64/65: refused until Pdf 3.36. Record what happens."""
    name = "sv-pgno.pdf"
    if not pick_open(name)["opened"]:
        R.check("SV-20 file opened through the picker", False, None)
        return
    mode("Protect")
    time.sleep(1)
    act = tool("Protect: Page numbers", "Page numbers", "Header & footer", "Header and footer") or doc_action("Page numbers", "Add page numbers", "Header & footer", "Header and footer")
    time.sleep(1.5)
    ins = cdp.js("(() => { " + VIS + " return [...document.querySelectorAll('.fcard input[type=text], .fcard input:not([type]), .chvd-card input[type=text], [role=dialog] input[type=text], .ph-sheet input[type=text]')].filter(vis).map(e => ({ph: e.placeholder, al: e.getAttribute('aria-label'), v: e.value})); })()")
    put = cdp.js("(() => { " + VIS + " const e = [...document.querySelectorAll('.fcard input[type=text], .fcard input:not([type]), .chvd-card input[type=text], [role=dialog] input[type=text], .ph-sheet input[type=text]')].filter(vis)[0]; if (!e) return null;"
                 " const set = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set; set.call(e, 'பக்கம் {n}'); e.dispatchEvent(new Event('input', {bubbles: true})); e.dispatchEvent(new Event('change', {bubbles: true})); return e.value; })()")
    shot("r18-pgno-card")
    mark_time()
    hit = tap("Save numbered copy", "Add page numbers", "Apply", "Save copy", "Save", sel=".fcard button, .chvd-card button, [role=dialog] button, .ph-sheet button")
    time.sleep(2)
    picker = save_picker() if in_picker() else False
    time.sleep(3)
    files = new_pdfs()
    body = cdp.js(BODY) or ""
    line = next((l.strip() for l in body.splitlines() if NOT_HELD in l), None)
    got = None
    if files:
        rd, pages = read(files[-1], "sv20-pgno.pdf")
        got = {"tamil_in_text": any("பக்கம்" in p for p in pages), "question_marks": sum(p.count("?") for p in pages), "p1": pages[0][-120:] if pages else None}
    shot("r18-pgno-after")
    R.check("SV-20 D-217/D-223(2) Tamil page numbers: refused with the sentence and nothing written, or written correctly — never garbled",
            "n/a (no page-number text field reached)" if not put else bool((line and not files) or (got and got["tamil_in_text"])),
            {"tool": act, "fields": ins, "typed": put, "button": hit, "picker": picker, "files": files, "pdf": got, "refusal": line, "app_says": says()})


def sv21_locked():
    """BUG-19 / D-207 / D-210 / D-223: a password file never opens unlocked; once unlocked every tool works; saves keep the lock."""
    name = "sv-locked.pdf"
    sh("mkdir -p /sdcard/Download/at-bind")
    cdp.js("Blazor.navigateTo('/')")
    time.sleep(1.5)
    hit = tap("Open a document", sel=".ph-fab") if phone() else tap("Choose a document to open", "Open (Ctrl O)", "Open")
    time.sleep(2.5)
    ok, _ = picker_choose(name)
    time.sleep(4)
    card = cdp.wait("!!document.querySelector('.uc-card')", 30)
    pages_before = cdp.js("document.querySelectorAll('.rpage svg, .rpage img, .rpage canvas').length")
    text_before = "Discharge summary" in (cdp.js(BODY) or "")
    shot("r18-locked-card")
    R.check("SV-21a BUG-19 a password file asks for its password and shows nothing of its pages first",
            bool(ok and card and not pages_before and not text_before), {"picked": ok, "unlock_card": bool(card), "pages_drawn": pages_before, "text_visible": text_before})
    if not card:
        return
    # wrong password first
    f = RECT(".uc-pw")
    tap_xy(f["x"], f["y"]); sh("input text wrongpw"); time.sleep(0.5)
    keyboard_away()
    tap("Open", sel=".uc-open"); time.sleep(3)
    err = cdp.js("(document.querySelector('.uc-err') || {}).innerText || null")
    still_locked = bool(cdp.js("!!document.querySelector('.uc-card')")) and not cdp.js("document.querySelectorAll('.rpage svg').length")
    R.check("SV-21b a wrong password says so and the file stays locked", bool(err) and still_locked, {"error": err, "still_locked": still_locked})
    cdp.js("(() => { const e = document.querySelector('.uc-pw'); const set = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set; set.call(e, ''); e.dispatchEvent(new Event('input', {bubbles: true})); })()")
    tap_xy(f["x"], f["y"]); sh("input text chuvadi"); time.sleep(0.5)
    keyboard_away()
    tap("Open", sel=".uc-open")
    opened = cdp.wait("document.querySelectorAll('.rpage svg').length > 0", 40)
    shot("r18-locked-open")
    R.check("SV-21c the right password opens it", bool(opened), {"app_says": says()})
    if not opened:
        return
    # every tool on the unlocked tab: no "encrypted" errors (BUG-19, PR15)
    seen = {}
    for key, labels_ in (("Properties", ("Properties", "Document properties")), ("Outline", ("Outline", "Bookmarks")), ("Find", ("Find", "Search"))):
        a = doc_action(*labels_) if key != "Find" else (tap("Find", "Search", sel=".ph-ib, .rb, button") or doc_action("Find", "Search"))
        time.sleep(2)
        if key == "Find" and a:
            sh("input text page"); time.sleep(2); keyboard_away()
        shot(f"r18-locked-{key}")
        msgs = " ".join(says() or [])
        hitline = next((l for l in msgs.splitlines() if re.search(r"encrypted|password required|can't read", l, re.I)), None)
        seen[key] = {"opened": bool(a), "encrypted_error": bool(hitline), "error_line": hitline, "says": says()}
        sh("input keyevent KEYCODE_ESCAPE"); time.sleep(1)
        if phone() and cdp.js("!!document.querySelector('.ph-sheet')"):
            sh("input keyevent KEYCODE_BACK"); time.sleep(1)
    R.check("SV-21d BUG-19 once unlocked, Properties and Find work with no \"encrypted\" error (Outline: recorded; this file has no bookmarks)", all(seen[k]["opened"] and not seen[k]["encrypted_error"] for k in ("Properties", "Find")) and not seen["Outline"]["encrypted_error"], seen)
    # mark + Save as keeps the lock (D-207 / D-210): same open password, never written unlocked
    new_text_mark()
    # R33 tablet-36: the text box took no words (card "1 text … Nothing to save"), so the save had nothing in it. Check, try once more.
    typed = set_text("lockmark")
    if typed != "lockmark":
        time.sleep(1)
        new_text_mark()
        typed = set_text("lockmark")
    lock_typed = typed
    keyboard_away()
    lk = cdp.js("(() => { const c = [...document.querySelectorAll('.fcard')].find(e => /Permissions password|Open password/.test(e.innerText)); return c ? c.innerText.slice(0, 300) : null; })()")
    if phone() and cdp.js(FCARD):
        card_away()
    s = save_as()
    res = None
    if s["files"]:
        lp = os.path.join(OUT, "sv21-saved.pdf")
        adb("pull", s["files"][-1], lp)
        try:
            r = PdfReader(lp)
            enc = r.is_encrypted
            dec = r.decrypt("chuvadi") if enc else None
            res = {"encrypted": enc, "opens_with_same_password": bool(dec), "pages": len(r.pages) if (not enc or dec) else None,
                   "has_mark": "lockmark" in " ".join((p.extract_text() or "") for p in r.pages) if (not enc or dec) else None}
        except Exception as e:
            res = {"error": repr(e)[:150]}
    shot("r18-locked-saved")
    R.check("SV-21e D-207/D-210 Save as of a locked file keeps the lock: encrypted, opens with the same password, has the mark",
            bool(res and res.get("encrypted") and res.get("opens_with_same_password") and res.get("has_mark"))
            if lock_typed == "lockmark" else "n/a: the text mark took no words (my step), so there was nothing to save",
            {"lock_card_on_mark": lk, "save": s, "pdf": res, "typed": lock_typed})
    card = cdp.js("[...document.querySelectorAll('.fcard, .ph-sheet')].map(e => e.innerText).join(' ')") or ""
    R.check("SV-21f (BUG-23/24) that save says where it went", bool(s["files"]) and bool(re.search(r"Saved|Download|folder", " ".join(s["app_says"] or []) + card, re.I)), {"app_says": s["app_says"], "card": card[:300]})
    # D-223 (1): a new file from locked pages keeps the lock (Split)
    cdp.js("Blazor.navigateTo('/reader')"); time.sleep(1.5)
    mark_time()
    act = doc_action("Split pages…", "Split pages")
    time.sleep(2.5)
    tap("Use current: sv-locked.pdf", "Use current", sel="main button, .chvd-card button, [role=dialog] button, .ph-sheet button")
    time.sleep(2)
    btns = cdp.js("(() => { " + VIS + " return [...document.querySelectorAll('main button, .chvd-card button, [role=dialog] button, .ph-sheet button')].filter(vis).map(b => { const r = b.getBoundingClientRect(); return {t: (b.innerText || '').trim().slice(0, 40), x: r.left + r.width / 2, y: r.top + r.height / 2, disabled: b.disabled}; }).filter(b => b.t); })()") or []
    go = next((b for b in btns if not b["disabled"] and re.match(r"^(split|save|write)\b", b["t"], re.I)), None)
    out = None
    stopped = None
    if go:
        tap_xy(go["x"], go["y"]); time.sleep(2)
        page_op_ask("Split (locked)")
        time.sleep(1.5)
        xml = ui_dump()
        if "documentsui" in xml:
            (folder_picker("at-bind", 10) if ("USE THIS FOLDER" in xml.upper()) else save_picker())
        time.sleep(6)
        made = [f for f in sh("find /storage/emulated/0/ -type f -name '*.pdf' -newer /data/local/tmp/at-mark 2>/dev/null").split() if f.strip()]
        stopped = next((l.strip() for l in (cdp.js(BODY) or "").splitlines() if re.search(r"locked|lock", l, re.I)), None)
        if made:
            lp = os.path.join(OUT, "sv21-split.pdf")
            adb("pull", made[0], lp)
            try:
                r = PdfReader(lp)
                out = {"file": made[0], "count": len(made), "encrypted": r.is_encrypted, "opens_with_same_password": bool(r.decrypt("chuvadi")) if r.is_encrypted else None}
            except Exception as e:
                out = {"error": repr(e)[:150]}
    shot("r18-locked-split")
    R.check("SV-21g D-223 Split of a locked file: every new file keeps the source's lock (opens with the same password, never unlocked)",
            "n/a (Split not reached)" if not go else bool(out and out.get("encrypted") and out.get("opens_with_same_password")),
            {"menu_item": act, "pressed": go, "out": out, "screen_line": stopped, "app_says": says()})


def sv22_moved_or_changed():
    """BUG-23 / BUG-24 / BUG-26: no silent save onto a file changed or gone since it was opened; Save as offered."""
    if phone():
        R.check("SV-22 save onto a changed or moved file", "n/a (the phone has no Save into the file: Save as only)", None)
        return
    # Same-size replacement: only a content check can tell (AT-34 fix: size first, then SHA-256).
    src = open(os.path.join(FX, "doc-12p.pdf"), "rb").read()
    m = re.match(rb"%PDF-1\.(\d)", src)
    same = src[:7] + (b"7" if m and m.group(1) != b"7" else b"6") + src[8:]
    open(os.path.join(OUT, "same-size.pdf"), "wb").write(same)
    for key, name, act in (("changed", "sv-guard.pdf", "replace"), ("same-size", "sv-guard2.pdf", "same"), ("gone", "sv-gone.pdf", "delete")):
        if not pick_open(name)["opened"]:
            R.check(f"SV-22 {name} opened through the picker", False, None)
            continue
        new_text_mark()
        for ch in "guardmark":
            sh(f"input text {ch}"); time.sleep(0.15)
        keyboard_away()
        if act == "replace":
            adb("push", os.path.join(FX, "mixed-landscape.pdf"), f"/sdcard/Download/{name}")
        elif act == "same":
            sz0 = sh(f"stat -c %s /sdcard/Download/{name}").strip()
            adb("push", os.path.join(OUT, "same-size.pdf"), f"/sdcard/Download/{name}")
            print("same-size replacement:", sz0, "->", sh(f"stat -c %s /sdcard/Download/{name}").strip())
        else:
            sh(f"rm -f /sdcard/Download/{name}")
        sh(f"am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d 'file:///sdcard/Download/{name}' >/dev/null")
        on_disk = md5(name)
        time.sleep(2)
        hit = tap("Save (Ctrl S)", "Save", sel=".rb")
        time.sleep(4)
        picker = in_picker()
        if picker:
            sh("input keyevent KEYCODE_BACK"); time.sleep(1)
        body = cdp.js(BODY) or ""
        want = "isn't where it was opened from" if act == "delete" else "changed on disk after you opened it"
        line = next((l.strip() for l in body.splitlines() if want in l or "Nothing was saved" in l or "nothing was saved" in l), None)
        offer = bool(find("Save as…", "Save as", sel=".fcard button, .mk-card button, button"))
        untouched = md5(name) == on_disk
        shot(f"r18-guard-{key}")
        body_has_exception = bool(re.search(r"java\.|Exception|content://", body))
        R.check(f"SV-22 BUG-23/24 Save onto a file {({'replace': 'replaced', 'same': 'replaced at the same size', 'delete': 'deleted'})[act]} since it was opened: refused with a plain sentence, the file on disk untouched, Save as offered",
                bool(hit and line and untouched and offer and not picker and not body_has_exception), {"button": hit, "line": line, "exception_text_on_screen": body_has_exception, "file_on_disk_untouched": untouched, "save_as_offered": offer, "picker_opened": picker, "app_says": says()})
        if offer:
            s = save_as()
            got = None
            if s["files"]:
                rd, pages = read(s["files"][-1], f"sv22-{key}-saveas.pdf")
                got = {"pages": len(pages), "has_mark": "guardmark" in " ".join(pages), "page1": pages[0][:60] if pages else None}
            R.check(f"SV-22 …Save as keeps the work on the pages it was placed on (12 pages of the original, with the mark)",
                    bool(got and got["pages"] == 12 and got["has_mark"] and "Discharge summary" in (got["page1"] or "")), {"save": s, "pdf": got})




# ---------------------------------------------------------------- round 21: patch 36 (Reader main 666d28f)
R21 = bool(RUNCFG.get("r21", True))     # patch 36 checks: on unless a run turns them off
NOCHANGE = "sv-nochange.pdf"     # opens without a password; forbids changes and assembling pages; permissions password owner1


def visible_lines(pattern):
    return [l.strip() for l in (cdp.js(BODY) or "").splitlines() if re.search(pattern, l, re.I)][:6]


def pw_field():
    return cdp.js("(() => { " + VIS + " const e = [...document.querySelectorAll('input[type=password]')].find(vis); if (!e) return null; const r = e.getBoundingClientRect(); return {x: r.left + r.width / 2, y: r.top + r.height / 2, v: e.value.length}; })()")


def type_pw(pw):
    """Type a password key by key on the keyboard, as a person does; record the field's length after each key (B-38)."""
    f = pw_field()
    if not f:
        return None
    tap_xy(f["x"], f["y"])
    time.sleep(0.6)
    lens = []
    for ch in pw:
        sh(f"input text {ch}")
        time.sleep(0.35)
        g = pw_field()
        lens.append(g["v"] if g else None)
    return lens


def sv23_b38_mark_password():
    """B-38: Mark on a file that forbids changes asks for the permissions password; the field keeps what is typed; the right one turns Mark on."""
    if not pick_open(NOCHANGE)["opened"]:
        R.check("SV-23 file opened through the picker", False, None)
        return
    mode("Mark")
    time.sleep(2)
    asked = pw_field()
    shot("r21-b38-asked")
    lens = type_pw("owner1") if asked else None
    shot("r21-b38-typed")
    R.check("SV-23a B-38 Mark on a file that forbids changes asks for the permissions password, and the field keeps every key typed",
            bool(asked) and lens == [1, 2, 3, 4, 5, 6], {"asked": bool(asked), "field_length_after_each_key": lens, "lines": visible_lines(r"permission|password")})
    keyboard_away()
    hit = tap("Unlock", "Use password", "Continue", "OK", "Turn on Mark", sel=".fcard button, .chvd-card button, [role=dialog] button, .ph-sheet button")
    time.sleep(2)
    on = not pw_field() and bool(cdp.js("!!document.querySelector('.mk-layer, .mk-tools, .ph-tools')"))
    tool("Mark: Text", "Text")
    shot("r21-b38-mark-on")
    R.check("SV-23b …the right permissions password turns Mark on", on, {"button": hit, "password_field_still_up": bool(pw_field()), "lines": visible_lines(r"permission|password|Mark")})


def sv24_d225_assemble():
    """(Uses sv-nochange2.pdf: R21/R21b used the file B-38 had just unlocked with its permissions password.)
    D-225 (2): Split of a file whose permissions forbid assembling pages asks for its permissions password first; wrong asks again; right goes on; the new files keep the permissions."""
    NOCHANGE2 = "sv-nochange2.pdf"
    push("enc-nochange.pdf", NOCHANGE2)
    fresh_app()   # nothing held from B-38
    if not pick_open(NOCHANGE2)["opened"]:
        R.check("SV-24 file opened through the picker", False, None)
        return
    sh("mkdir -p /sdcard/Download/at-bind")
    mark_time()
    act = doc_action("Split pages…", "Split pages")
    time.sleep(2)
    tap(f"Use current: {NOCHANGE2}", "Use current", sel="main button, .chvd-card button, [role=dialog] button, .ph-sheet button")
    time.sleep(2)
    btns = cdp.js("(() => { " + VIS + " return [...document.querySelectorAll('main button, .chvd-card button, [role=dialog] button, .ph-sheet button')].filter(vis).map(b => { const r = b.getBoundingClientRect(); return {t: (b.innerText || '').trim().slice(0, 40), x: r.left + r.width / 2, y: r.top + r.height / 2, disabled: b.disabled}; }).filter(b => b.t); })()") or []
    go = next((b for b in btns if not b["disabled"] and re.match(r"^(split|save|write)\b", b["t"], re.I)), None)
    if go:
        tap_xy(go["x"], go["y"])
    time.sleep(2.5)
    first = pw_field()
    said = visible_lines(r"permissions don't allow|permissions password")
    picker_first = in_picker()
    shot("r21-d225-asked")
    R.check("SV-24a D-225 (2) Split of a file that forbids assembling pages: the permissions password is the first question (before any page-operation question or picker)",
            bool(first) and not picker_first and not cdp.js("!!document.querySelector('.pageopq')"), {"menu": act, "pressed": go, "password_field": bool(first), "lines": said, "picker_first": picker_first})
    if not first:
        # R21: the page-operation question came first. Go on as a person would and record what follows:
        # the permissions password then (order wrong, lock kept), or pages written without it (lock bypassed).
        q = cdp.js("(() => { const c = document.querySelector('.pageopq'); return c ? c.innerText.slice(0, 200) : null; })()")
        after = None
        if q:
            tap("Continue", sel=".pageopq button")
            time.sleep(2.5)
            pw_then = pw_field()
            xml = ui_dump()
            if not pw_then and "documentsui" in xml:
                (folder_picker("at-bind", 10) if "USE THIS FOLDER" in xml.upper() else save_picker())
                time.sleep(6)
            made = [f for f in sh("find /storage/emulated/0/ -type f -name '*.pdf' -newer /data/local/tmp/at-mark 2>/dev/null").split() if f.strip()]
            perms = None
            if made:
                lp = os.path.join(OUT, "sv24-nopw.pdf")
                adb("pull", made[0], lp)
                try:
                    r = PdfReader(lp)
                    if r.is_encrypted:
                        r.decrypt("")
                        perms = int(r.trailer["/Encrypt"]["/P"])
                    perms = {"encrypted": r.is_encrypted, "P": perms}
                except Exception as e:
                    perms = {"error": repr(e)[:120]}
            shot("r21-d225-after-continue")
            after = {"password_asked_after_continue": bool(pw_then), "files_written_without_password": len(made), "first_file": perms, "lines": visible_lines(r"permission|password|locked")}
            if pw_then:
                sh("input keyevent KEYCODE_BACK"); time.sleep(1)
                tap("Cancel", sel=".fcard button, .chvd-card button, [role=dialog] button, .ph-sheet button, main button")
        R.check("SV-24a2 D-225 (2) …and if not first: the permissions password still comes before anything is written",
                bool(after and after["password_asked_after_continue"] and not after["files_written_without_password"]), {"pageop_question": q, "after_continue": after})
        if picker_first or in_picker():
            sh("input keyevent KEYCODE_BACK")
        cdp.js("Blazor.navigateTo('/')")
        time.sleep(1.5)
        return
    # R21c–e showed b (wrong asks again) on both devices; since R22 the right password goes first, so c is not
    # muddied by a field the app may still hold from a wrong try.
    if RUNCFG.get("sv24_wrong_first"):
        type_pw("wrong9")
        keyboard_away()
        tap("Continue", "Unlock", "OK", "Use password", sel=".modal button, .chvd-modal button, .fcard button, .chvd-card button, [role=dialog] button, .ph-sheet button, main button, button")
        time.sleep(2)
    again = pw_field()
    if RUNCFG.get("sv24_wrong_first"):
      R.check("SV-24b …a wrong permissions password asks again and writes nothing", bool(again) and not new_pdfs() and not in_picker(), {"asked_again": bool(again), "lines": visible_lines(r"password|permission"), "new_files": new_pdfs()})
    if again:
        f = pw_field()
        tap_xy(f["x"], f["y"]); time.sleep(0.5)
        sh("input keyevent KEYCODE_MOVE_END")
        for _ in range(12):
            sh("input keyevent KEYCODE_DEL")
        cleared = pw_field()
        type_pw("owner1")
        keyboard_away()
        cont = tap("Continue", "Unlock", "OK", "Use password", sel=".modal button, .chvd-modal button, .fcard button, .chvd-card button, [role=dialog] button, .ph-sheet button, main button, button")
        time.sleep(2)
        page_op_ask("Split (permissions)")
        time.sleep(1.5)
        xml = ui_dump()
        if "documentsui" in xml:
            (folder_picker("at-bind", 10) if "USE THIS FOLDER" in xml.upper() else save_picker())
        time.sleep(6)
        made = [f for f in sh("find /storage/emulated/0/ -type f -name '*.pdf' -newer /data/local/tmp/at-mark 2>/dev/null").split() if f.strip()]
        out = None
        if made:
            lp = os.path.join(OUT, "sv24-split.pdf")
            adb("pull", made[0], lp)
            try:
                r = PdfReader(lp)
                perms = None
                if r.is_encrypted:
                    r.decrypt("")
                    perms = int(r.trailer["/Encrypt"]["/P"])
                out = {"count": len(made), "encrypted": r.is_encrypted, "P": perms,
                       "assemble_still_forbidden": perms is not None and not (perms & 1024), "changes_still_forbidden": perms is not None and not (perms & 8)}
            except Exception as e:
                out = {"error": repr(e)[:150]}
        shot("r21-d225-done")
        R.check("SV-24c …the right one goes on, and every new file keeps the same permissions (D-223)",
                bool(out and out.get("assemble_still_forbidden") and out.get("changes_still_forbidden")), {"out": out, "continue": cont, "field_after_clear": cleared, "card_still_up": bool(pw_field()), "app_says": says()})
        if pw_field():
            keyboard_away()
            tap("Cancel", sel=".fcard button, .chvd-card button, [role=dialog] button, .ph-sheet button, main button")


def fresh_app():
    sh(f"am force-stop {PKG}")
    sh(f"am start -W -n {COMP}")
    cdp.close()
    cdp.connect(60)
    cdp.wait("!!(window.Blazor && Blazor.navigateTo) && document.getElementById('app').children.length > 0", 60)
    _wv[0] = None


def sv25_wt32():
    """WT-32: a page operation on a file still locked with an open password nobody gave stops at once with the plain sentence."""
    fresh_app()
    name = "sv-locked2.pdf"
    cdp.js("Blazor.navigateTo('/')")
    time.sleep(1.5)
    hit = tap("Open a document", sel=".ph-fab") if phone() else tap("Choose a document to open", "Open (Ctrl O)", "Open")
    time.sleep(2.5)
    ok, _ = picker_choose(name)
    card = cdp.wait("!!document.querySelector('.uc-card')", 30)
    mark_time()
    act = doc_action("Split pages…", "Split pages")
    time.sleep(2)
    steps = {}
    if not tap(f"Use current: {name}", "Use current", sel="main button, .chvd-card button, [role=dialog] button, .ph-sheet button"):
        steps["choose"] = tap("Choose file…", "Choose file", sel="main button, .ph-sheet button, button")
        time.sleep(2.5)
        steps["picker_up"] = in_picker()
        steps["picked"] = picker_choose(name)[0] if steps["picker_up"] else None
        time.sleep(4)
        shot("r21-wt32-after-choose")
        steps["screen"] = [l for l in (cdp.js(BODY) or "").splitlines() if l.strip()][:14]
    time.sleep(2)
    btns = cdp.js("(() => { " + VIS + " return [...document.querySelectorAll('main button, .chvd-card button, [role=dialog] button, .ph-sheet button')].filter(vis).map(b => { const r = b.getBoundingClientRect(); return {t: (b.innerText || '').trim().slice(0, 40), x: r.left + r.width / 2, y: r.top + r.height / 2, disabled: b.disabled}; }).filter(b => b.t); })()") or []
    go = next((b for b in btns if not b["disabled"] and re.match(r"^(split|save|write)\b", b["t"], re.I)), None)
    if go:
        tap_xy(go["x"], go["y"])
    time.sleep(3)
    line = visible_lines(r"is locked with a password")
    q = cdp.js("!!document.querySelector('.pageopq')")
    pk = in_picker()
    shot("r21-wt32")
    if pk:
        sh("input keyevent KEYCODE_BACK")
    R.check("SV-25 WT-32 Split of a file still locked with an open password: \"…is locked with a password. Open and unlock it first…\" at once, no page-operation question, no picker, nothing written",
            "n/a (Split not reachable on a locked tab)" if not act else bool(line and not q and not pk and not new_pdfs()),
            {"picked": ok, "unlock_card": bool(card), "menu": act, "choose_file": steps, "pressed": go, "line": line, "pageop_question": q, "picker": pk, "new_files": new_pdfs()})


def sv26_d225_headers():
    """D-225 (1): headers and footers held — Protect's stamp card says they come back with the next update; Arrange's Header / Footer greyed and answer a press with the reason."""
    fresh_app()
    if not pick_open("sv-hf.pdf")["opened"]:
        R.check("SV-26 file opened through the picker", False, None)
        return
    mode("Protect")
    time.sleep(1)
    st = tool("Protect: Stamp", "Stamp", "Watermark", "Stamp & watermark")
    time.sleep(1.5)
    back = visible_lines(r"Headers and footers come back")
    shot("r21-d225-protect")
    R.check("SV-26a D-225 (1) Protect's stamp card: \"Headers and footers come back with the next update.\" in place of their fields", bool(back), {"tool": st, "lines": back})
    mode("Arrange")
    time.sleep(2)
    cdp.js("Blazor.navigateTo('/bench')") if not cdp.js("location.pathname").startswith("/bench") else None
    time.sleep(1.5)
    more = tap("More actions", sel=".desk-more")
    time.sleep(1.2)
    hf = cdp.js("(() => { " + VIS + " return [...document.querySelectorAll('button')].filter(vis).filter(b => /^(Header|Footer|Header \\/ footer|Header and footer)/i.test((b.innerText || b.getAttribute('aria-label') || '').trim())).map(b => { const r = b.getBoundingClientRect(); return {t: (b.innerText || b.getAttribute('aria-label')).trim().slice(0, 30), disabled: b.disabled, aria_disabled: b.getAttribute('aria-disabled'), cls: b.className, x: r.left + r.width / 2, y: r.top + r.height / 2, opacity: getComputedStyle(b).opacity}; }); })()") or []
    reason = None
    if hf:
        cdp.js("(() => { const b = [...document.querySelectorAll('button')].find(b => /^Header/i.test((b.innerText || '').trim())); if (b) b.scrollIntoView({block: 'center'}); })()")
        time.sleep(0.8)
        hf = cdp.js("(() => { const b = [...document.querySelectorAll('button')].find(b => /^Header/i.test((b.innerText || '').trim())); if (!b) return []; const r = b.getBoundingClientRect(); return [{t: b.innerText.trim().slice(0, 30), disabled: b.disabled, aria_disabled: b.getAttribute('aria-disabled'), cls: b.className, x: r.left + r.width / 2, y: r.top + r.height / 2, opacity: getComputedStyle(b).opacity}]; })()") or hf
        tap_xy(hf[0]["x"], hf[0]["y"])
        time.sleep(1.5)
        reason = visible_lines(r"Headers and footers|come back|next update")
    shot("r21-d225-arrange")
    R.check("SV-26b D-225 (1) Arrange's Header / Footer are greyed and a press says why",
            "n/a (no Header/Footer control found on this shell)" if not hf else bool(reason) and all(h["disabled"] or h["aria_disabled"] == "true" or "dis" in (h["cls"] or "") or float(h["opacity"] or 1) < 0.9 for h in hf),
            {"desk_more": more, "controls": hf, "reason_on_press": reason})
    sh("input keyevent KEYCODE_ESCAPE")


def sv27_b40_hidden_sheet():
    """B-40: the sheet pager skips a hidden sheet in the direction it was going; the counter names the sheet in view."""
    fresh_app()
    from lib import push_media
    push("hidden-sheet.xlsx", "sv-hidden.xlsx")
    cdp.js("Blazor.navigateTo('/')"); time.sleep(1.5)
    tap("Open a document", sel=".ph-fab") if phone() else tap("Choose a document to open", "Open (Ctrl O)", "Open")
    time.sleep(2.5)
    picked, _ = picker_choose("sv-hidden.xlsx")
    if not (picked and cdp.wait("document.querySelectorAll('.xv-cell').length > 0", 40)):
        R.check("SV-27 workbook opened through the picker", False, {"picked": picked})
        return
    time.sleep(3)
    def where():
        return {"a1": cdp.js("(() => { const c = [...document.querySelectorAll('.xv-cell')].find(e => /^Sheet/.test(e.textContent.trim())); return c ? c.textContent.trim() : null; })()"),
                "tabs": cdp.js("[...document.querySelectorAll('.xv-tab, .xv-tabs button, .sheet-tab')].map(e => e.textContent.trim())"),
                "counter": cdp.js("(() => { const b = document.querySelector('[aria-label=\\'Next sheet\\'], [title=\\'Next sheet\\']'); let t = b && b.parentElement; while (t && !t.querySelector('input') && t.parentElement) t = t.parentElement; const i = t && t.querySelector('input'); if (!t) { t = document.querySelector('.tb-pg, .ph-pager'); } return (i ? i.value : '') + ' | ' + (t ? t.innerText.replace(/\\s+/g, ' ').trim() : ''); })()"),
                "sees": [n for n in ("SheetOne", "SheetHidden", "SheetThree") if n in (cdp.js(BODY) or "") or n in ui_dump()]}
    w0 = where()
    nx = tap("Next sheet", sel=".tb-pg-btn, .ph-pager button, button") or tap("SheetThree", sel=".xv-tab, .xv-tabs button, button")
    time.sleep(2)
    w1 = where()
    shot("r21-b40-next")
    pv = tap("Previous sheet", sel=".tb-pg-btn, .ph-pager button, button") or tap("SheetOne", sel=".xv-tab, .xv-tabs button, button")
    time.sleep(2)
    w2 = where()
    R.check("SV-27 B-40 Next from SheetOne skips the hidden sheet to SheetThree; Previous comes back to SheetOne; the hidden sheet is never shown",
            w0["a1"] == "SheetOne" and w1["a1"] == "SheetThree" and w2["a1"] == "SheetOne" and "SheetHidden" not in (w1["sees"] + w2["sees"]),
            {"start": w0, "after_next": w1, "after_previous": w2, "next": nx, "previous": pv})
    # B-41 (D-234): with hidden sheets off, the counter counts only shown sheets: SheetOne 1 of 2, SheetThree 2 of 2.
    import re as _re
    def nums(w):
        d = [int(n) for n in _re.findall(r"\d+", w.get("counter") or "")]
        return [d[0], d[-1]] if d else []   # position first (input or text), total last
    n0, n1, n2 = nums(w0), nums(w1), nums(w2)
    R.check("SV-27b B-41 the sheet counter counts only shown sheets (SheetOne 1 / 2, SheetThree 2 / 2, back 1 / 2)",
            n0[:2] == [1, 2] and n1[:2] == [2, 2] and n2[:2] == [1, 2],
            {"start": w0["counter"], "after_next": w1["counter"], "after_previous": w2["counter"]})


def sv28_d227_open_session():
    """D-227: the phone's Arrange has Open session… in its ⋮ sheet."""
    fresh_app()
    if not phone():
        R.check("SV-28 D-227 phone Arrange ⋮ › Open session…", "n/a (tablet: in the Session… menu)", None)
        return
    cdp.js("Blazor.navigateTo('/bench')")
    time.sleep(2.5)
    tap("More", "More actions", sel=".ph-ib, .ph-more, [aria-label='More']")
    time.sleep(1.5)
    items = cdp.js("[...document.querySelectorAll('.ph-sheet button, .ph-sheet [role=menuitem]')].map(b => (b.innerText || '').trim()).filter(t => t)") or []
    shot("r21-d227")
    R.check("SV-28 D-227 phone Arrange ⋮ sheet has Open session…", any(t.startswith("Open session") for t in items), {"items": items[:20]})
    sh("input keyevent KEYCODE_BACK")


COVER = bool(RUNCFG.get("cover"))     # overnight coverage round: Merge, desk tools first look


def sv29_merge():
    """F-08 merge: two open documents plus one added through the picker, Merge & Save through the system picker;
    the new file has every page in order and the sources are untouched."""
    fresh_app()
    md = {nm: push(fx, nm) for fx, nm in (("doc-12p.pdf", "sv-merge-a.pdf"), ("mixed-landscape.pdf", "sv-merge-b.pdf"), ("rotated.pdf", "sv-merge-c.pdf"))}
    o1, o2 = pick_open("sv-merge-a.pdf"), pick_open("sv-merge-b.pdf")
    if not (o1["opened"] and o2["opened"]):
        R.check("SV-29 Merge: two files opened through the picker", False, {"a": o1, "b": o2})
        return
    cdp.js("Blazor.navigateTo('/reader')")
    time.sleep(1.5)
    act = doc_action("Merge files…", "Merge files")
    time.sleep(2.5)
    where = cdp.js("location.pathname")
    add_open = tap("Add open documents")
    time.sleep(2)
    LIST = "(() => { " + VIS + " const m = document.querySelector('main') || document.body; return (m.innerText || '').split('\\n').map(t => t.trim()).filter(t => /sv-merge|pages?\\b/i.test(t)).slice(0, 12); })()"
    after_open = cdp.js(LIST)
    add_files = tap("Add files")
    time.sleep(2.5)
    picked, seen = picker_choose("sv-merge-c.pdf")
    if not picked and in_picker():
        sh("input keyevent KEYCODE_BACK")
    time.sleep(2.5)
    listed = cdp.js(LIST)
    BTN = "(() => { " + VIS + " return [...document.querySelectorAll('main button')].filter(vis).map(b => [(b.innerText || b.getAttribute('aria-label') || b.title || '').trim().slice(0, 30), b.disabled]); })()"
    buttons = cdp.js(BTN)
    shot("sv29-merge-list")
    mark_time()
    go = tap("Merge & Save", "Merge and save", "Merge")
    time.sleep(2)
    q = page_op_ask("Merge & Save") if go else None
    saved = save_picker("sv-merged.pdf") if go else False
    time.sleep(6)
    files = new_pdfs()
    shot("sv29-merge-after")
    msg = says()
    got = None
    if files:
        r, texts = read(files[-1], "sv29-merged.pdf")
        if r:
            heads = [t.strip().splitlines()[0][:40] if t.strip() else "" for t in texts]
            got = {"pages": len(r.pages), "first": heads[:1], "p13": heads[12:13], "p17": heads[16:17], "heads": heads[:20]}
    src = [_ for _ in md if md[_] != globals()["md5"](_)]
    R.check("SV-29a Merge page: Add open documents lists both open files, Add files adds a third through the picker",
            bool(listed) and sum("sv-merge" in l for l in listed) >= 3,
            {"menu": act, "page": where, "add_open": bool(add_open), "after_add_open": after_open, "add_files": bool(add_files), "picked": picked, "listed": listed, "buttons": buttons})
    R.check("SV-29b Merge & Save writes one file through the system picker: 12 + 4 + rotated pages, in the listed order",
            bool(got and got["pages"] >= 17 and "Discharge summary - page 1" in (got["first"] or [""])[0] and "Wide report - page 1" in (got["p13"] or [""])[0]),
            {"question": q, "save_picker": saved, "files": files, "pdf": got, "app_says": msg})
    R.check("SV-29c the source files are untouched", not src, {"changed": src})


def sv30_desk_first_look():
    """Desk tools first look (recorded): Snapshot from a page, then the desk and what its tools offer."""
    fresh_app()
    if not pick_open("sv-more.pdf")["opened"]:
        R.check("SV-30 file opened through the picker", False, None)
        return
    cdp.js("Blazor.navigateTo('/reader')")
    time.sleep(1.5)
    snap = tap("Snapshot")
    time.sleep(2.5)
    after_snap = {"page": cdp.js("location.pathname"), "says": says()}
    shot("sv30-snapshot")
    if in_picker():
        sh("input keyevent KEYCODE_BACK")
    todesk = tap("To desk")
    time.sleep(2.5)
    cdp.js("Blazor.navigateTo('/bench')")
    time.sleep(2.5)
    desk = cdp.js("(() => { " + VIS + " const b = [...document.querySelectorAll('button, [role=menuitem]')].filter(vis).map(e => [(e.innerText || e.getAttribute('aria-label') || e.title || '').trim().slice(0, 30), Math.round(e.getBoundingClientRect().height), e.disabled]).filter(x => x[0]);"
                  " return {cards: document.querySelectorAll('.bench-card, .desk-card, [data-card]').length, buttons: b.slice(0, 40), text: (document.querySelector('main') || document.body).innerText.slice(0, 600)}; })()")
    shot("sv30-desk")
    more = tap("More", "More actions", sel=".desk-more, .ph-ib, [aria-label='More']")
    time.sleep(1.5)
    menu = cdp.js("[...document.querySelectorAll('[role=menu] *, .ph-sheet button, .menu button, [role=menuitem]')].map(b => (b.innerText || '').trim()).filter(t => t && t.length < 40)") or []
    shot("sv30-desk-menu")
    sh("input keyevent KEYCODE_BACK") if phone() else cdp.js("document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true}))")
    cdp.js("Blazor.navigateTo('/')")
    time.sleep(1)
    small = [b for b in (desk or {}).get("buttons", []) if b[1] and b[1] < 44]
    R.check("SV-30 desk first look (recorded): Snapshot, To desk, the desk's tools; targets at least 44 dp",
            "n/a (recorded)" if not small else False,
            {"snapshot": bool(snap), "after_snapshot": after_snap, "to_desk": bool(todesk), "desk": desk, "more": bool(more), "menu": menu[:30], "small_targets": small})


def sv31_open_with_on_arrange():
    """AT-46 (R24): a file sent with Open with while Arrange is showing. It should open as a document, as it does from Home."""
    from lib import push_media, open_with
    out = {}
    for name, mime, fx in (("sv31-notes.txt", "text/plain", None), ("sv31-doc.pdf", "application/pdf", "doc-12p.pdf")):
        fresh_app()
        cdp.js("Blazor.navigateTo('/bench')")
        time.sleep(2.5)
        p = os.path.join(OUT, name) if not fx else os.path.join(FX, fx)
        if not fx:
            open(p, "w", encoding="utf-8").write("Sent while Arrange was showing\n")
        uri = push_media(p, name)
        tabs0 = cdp.js("[...document.querySelectorAll('.rtab .rtab-name')].map(e => e.textContent.trim())")
        open_with(uri, mime)
        time.sleep(5)
        cdp.close()
        cdp.connect(60)
        stem = name.rsplit(".", 1)[0]
        st = cdp.js("(() => ({ path: location.pathname, tabs: [...document.querySelectorAll('.rtab .rtab-name')].map(e => e.textContent.trim()), title: ((document.querySelector('.rtab.active .rtab-name') || document.querySelector('.ph-t')) || {}).textContent || null,"
                    " shelf: (document.querySelector('.shelf, [class*=shelf]') || {}).innerText ? document.querySelector('.shelf, [class*=shelf]').innerText.slice(0, 200) : null }))()")
        st["says"] = says()
        st["tabs_before"] = tabs0
        shot("sv31-" + name)
        out[name] = st
        opened = (st.get("title") or "").strip().startswith(stem) or any(t.startswith(stem) for t in (st.get("tabs") or []))
        R.check(f"SV-31 (AT-46) Open with {name} while Arrange is showing: opens as a document, not sent to the shelf",
                opened and not any("shelf" in (m or "").lower() for m in (st["says"] or [])), st)
    cdp.js("Blazor.navigateTo('/')")


def sv32_print_range_and_owner():
    """F-11 rest: a page range, and a file with only an owner password that allows printing (D-102)."""
    out = {}
    for case_id, fx, nm, rng in (("SV-32a", "doc-12p.pdf", "sv-print-range.pdf", "2-3"), ("SV-32b", "enc-nochange.pdf", "sv-print-owner.pdf", None)):
        fresh_app()
        push(fx, nm)
        if not pick_open(nm)["opened"]:
            R.check(f"{case_id} file opened through the picker", False, None)
            continue
        if phone():
            tap("More", sel=".ph-ib")
            tap("Print", sel=".ph-sheet *")
        else:
            tap("Print (Ctrl P)", "Print", sel=".rb, .lb-btn")
        time.sleep(2)
        fields = cdp.js("(() => { " + VIS + " const c = document.querySelector('section.chvd-card, .chvd-card'); if (!c) return null; return [...c.querySelectorAll('input, select, button, label')].filter(vis).map(e => [e.tagName, e.type || '', (e.getAttribute('aria-label') || e.placeholder || e.innerText || e.value || '').trim().slice(0, 40)]); })()")
        typed = None
        if rng:
            tap("Custom", sel="section.chvd-card button, .chvd-card button")
            time.sleep(1.2)
            fields = cdp.js("(() => { " + VIS + " const c = document.querySelector('section.chvd-card, .chvd-card'); if (!c) return null; return [...c.querySelectorAll('input, select, button, label')].filter(vis).map(e => [e.tagName, e.type || '', (e.getAttribute('aria-label') || e.placeholder || e.innerText || e.value || '').trim().slice(0, 40)]); })()")
            f = cdp.js("(() => { " + VIS + " const c = document.querySelector('section.chvd-card, .chvd-card'); if (!c) return null;"
                       " const i = [...c.querySelectorAll('input[type=text], input:not([type]), input[inputmode]')].filter(vis)[0]; if (!i) return null; const r = i.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
            if f:
                tap_xy(f[0], f[1])
                time.sleep(0.6)
                sh(f"input text '{rng}'")     # an input, not a textarea: a real key-by-key typing
                time.sleep(1)
                typed = cdp.js("(() => { const c = document.querySelector('section.chvd-card, .chvd-card'); const i = c && c.querySelector('input[type=text]'); return i ? i.value : null; })()")
                keyboard_away()
                time.sleep(1)
        shot(case_id.lower() + "-card")
        btn = find("Print", sel="section.chvd-card .footer button") or find("Print", sel=".chvd-card button")
        mark_time()
        if btn and not btn.get("disabled"):
            tap_xy(btn["x"], btn["y"])
        time.sleep(5)
        for _ in range(3):
            xml = ui_dump()
            if "Select a printer" in xml:
                ui_tap_text("Select a printer")
                time.sleep(1.5)
                ui_tap_text("Save as PDF")
                time.sleep(2)
            else:
                break
        xml = ui_dump()
        m = re.search(r'resource-id="com.android.printspooler:id/print_button"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', xml)
        if m:
            x1, y1, x2, y2 = map(int, m.groups())
            sh(f"input tap {(x1 + x2) // 2} {(y1 + y2) // 2}")
        time.sleep(4)
        picker = save_picker()
        time.sleep(3)
        files = new_pdfs()
        vec = None
        if files:
            rd, pages = read(files[-1], case_id.lower() + "-printed.pdf")
            if rd:
                heads = [t.strip().splitlines()[0][:40] if t.strip() else "" for t in pages]
                vec = {"pages": len(pages), "heads": heads[:4], "text_chars": sum(len(t) for t in pages), "images": sum(len(p.images) for p in rd.pages)}
        out[case_id] = {"card": fields, "range_typed": typed, "button": btn, "spooler": bool(m), "picker": picker, "files": files, "pdf": vec, "says": says()}
        if rng:
            R.check("SV-32a print a page range (2-3): the printed file has exactly those pages, as text",
                    "n/a (no range field on the print card)" if typed is None else bool(vec and vec["pages"] == 2 and "page 2" in (vec["heads"] or [""])[0] and vec["images"] == 0), out[case_id])
        else:
            R.check("SV-32b D-102 a file with only an owner password that allows printing prints without asking, as text",
                    bool(vec and vec["pages"] == 12 and vec["text_chars"] > 1000 and vec["images"] == 0), out[case_id])
        if in_picker():
            sh("input keyevent KEYCODE_BACK")


def build_desk(name, n=3):
    """Fresh app, one PDF open, Arrange, n shelf pages dragged onto Desk 1 (as SV-5 does). Returns the desk order."""
    sh(f"pm clear {PKG}")
    sh(f"am start -W -n {COMP}")
    cdp.close()
    cdp.connect(60)
    cdp.wait("!!(window.Blazor && Blazor.navigateTo) && document.getElementById('app').children.length > 0", 60)
    _wv[0] = None
    push("doc-12p.pdf", name)
    pick_open(name)
    mode("Arrange")
    cdp.wait("document.querySelectorAll('[data-shelf]').length >= 6", 40)
    for idx in range(n):
        st = cdp.js(BENCH)
        if not st["shelfVisible"]:
            tap_xy(st["shelfHead"]["x"], st["shelfHead"]["y"]) if st["shelfHead"] else tap("Shelf", sel=".rb, button")
            time.sleep(1.5)
            st = cdp.js(BENCH)
        if not st["shelfVisible"] or not st["desk"]:
            break
        src = st["shelfVisible"][min(idx, len(st["shelfVisible"]) - 1)]
        longdrag(to_screen(src["x"], src["y"]), to_screen(st["desk"]["x"], st["desk"]["y"] + st["desk"]["h"] * 0.3), lambda: cdp.js(BENCH)["order"] != st["order"])
    return cdp.js(BENCH)["order"]


DM_REACH = ("((ns) => { const m = document.querySelector('.desk-menu'); const mr = m ? m.getBoundingClientRect() : null;"
            " const b = [...document.querySelectorAll('.desk-menu button')].find(e => ns.some(n => (e.innerText || '').trim().toLowerCase().startsWith(n.toLowerCase())));"
            " if (!b) return {open: !!m};"
            " const r = b.getBoundingClientRect(); const on = r.top >= 0 && r.bottom <= innerHeight; const t = on ? document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2) : null;"
            " return {open: true, menu: mr && [Math.round(mr.top), Math.round(mr.bottom)], mx: mr ? mr.left + mr.width / 2 : r.left + r.width / 2, item: [Math.round(r.top), Math.round(r.bottom)], vh: innerHeight, disabled: b.disabled,"
            " on_screen: on, on_top: t ? (t.closest('.desk-menu') ? 'the menu' : (t.className || t.tagName).toString().slice(0, 60)) : null,"
            " x: r.left + r.width / 2, y: r.top + r.height / 2}; })(%s)")


def desk_menu(*names):
    """Open the desk's ⋯ menu and press an item the way a person would (AT-50): if the Shelf covers it, close the
    Shelf and reopen the menu; if it is below the screen, swipe the menu up. Returns the route taken."""
    route = []
    tap("More actions", "More desk actions", sel=".desk-more")
    time.sleep(1.2)
    items = cdp.js("[...document.querySelectorAll('.desk-menu button, .desk-menu select')].map(b => [(b.innerText || '').trim().slice(0, 40), b.disabled])") or []
    shot("desk-menu-open-" + (names[0].split()[0].lower() if names else "list"))
    want = json.dumps(list(names) or ["Scatter"])
    reach = cdp.js(DM_REACH % want)
    first = dict(reach or {})
    hit = None
    if names and reach:
        if reach.get("on_screen") and reach.get("on_top") not in (None, "the menu"):
            route.append("covered by " + str(reach.get("on_top")) + ": closed the Shelf, reopened the menu")
            cdp.js("document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true}))")
            time.sleep(0.8)
            st = cdp.js(BENCH)
            if st and st.get("shelfHead"):
                tap_xy(st["shelfHead"]["x"], st["shelfHead"]["y"])
                time.sleep(1.5)
            if not cdp.js("!!document.querySelector('.desk-menu')"):
                tap("More actions", "More desk actions", sel=".desk-more")
                time.sleep(1.2)
            reach = cdp.js(DM_REACH % want)
        if reach and reach.get("open") and not reach.get("on_screen"):
            route.append("below the screen: swiped the menu up")
            mx = to_screen(200, 0)[0] if not reach.get("menu") else to_screen(200, 0)[0]
            for _ in range(3):
                mx = reach.get("mx") or 200          # R28: swipe inside the sheet, not beside it
                a, b = to_screen(mx, reach["vh"] * 0.8), to_screen(mx, reach["vh"] * 0.3)
                sh(f"input swipe {a[0]} {a[1]} {b[0]} {b[1]} 500")
                time.sleep(1)
                reach = cdp.js(DM_REACH % want)
                if not reach or not reach.get("open") or reach.get("on_screen"):
                    break
            if reach and not reach.get("open"):
                route.append("the swipe closed the menu")
        if reach and reach.get("open") and reach.get("on_screen") and reach.get("on_top") == "the menu" and not reach.get("disabled"):
            tap_xy(reach["x"], reach["y"])
            hit = {"finger": True}
            route.append("tapped with a finger")
        else:
            route.append("not reachable by touch")
    time.sleep(1.5)
    return {"items": items, "hit": hit, "first": first, "reach": reach, "route": route}


def desk_menu_reach_only(name):
    """Open the desk menu and bring one item within a finger's reach the way a person would (swipe the sheet), without pressing it."""
    tap("More actions", "More desk actions", sel=".desk-more")
    time.sleep(1.2)
    want = json.dumps([name])
    first = cdp.js(DM_REACH % want)
    reach, route = first, []
    if reach and reach.get("open") and not reach.get("on_screen"):
        route.append("below the screen: swiped the sheet up")
        last = None
        for _ in range(10):                 # R28b: four swipes weren't always enough in phone landscape
            mx = reach.get("mx") or 200
            a, b = to_screen(mx, reach["vh"] * 0.8), to_screen(mx, reach["vh"] * 0.3)
            sh(f"input swipe {a[0]} {a[1]} {b[0]} {b[1]} 500")
            time.sleep(1)
            reach = cdp.js(DM_REACH % want)
            if not reach or not reach.get("open") or reach.get("on_screen"):
                break
            if last == (reach or {}).get("item"):
                route.append("the sheet stopped scrolling with the item still off the screen")
                break
            last = (reach or {}).get("item")
    return {"first": first, "reach": reach, "route": route}


def output_where(tag):
    seen = sh("find /storage/emulated/0/ -type f -newer /data/local/tmp/at-mark 2>/dev/null | grep -v -E '/Android/|/ui\\.xml$|window_dump' | head -12").strip().splitlines()
    private = sh("su 0 find /data/user/0/in.chuvadi.reader/cache/work /data/user/0/in.chuvadi.reader/files -type f -newer /data/local/tmp/at-mark 2>/dev/null | grep -v -E 'session|tabs|recent|/cache/work/save/|\\.json$' | head -12").strip().splitlines()
    return {"visible_to_the_person": seen, "only_inside_the_app": private, "says": says()}


def sv33_desk_tools():
    """Desk tools (first full pass): Scatter, Lift, Combine into one, and the shelf's Press card — where each output lands."""
    order = build_desk("sv-desk.pdf", 3)
    shot("sv33-desk")
    time.sleep(3)
    th = cdp.js("(() => { const pick = sel => [...document.querySelectorAll(sel)].filter(e => e.getBoundingClientRect().width > 0);"
                " const desk = pick('.desk-drop img, .desk-drop canvas, .desk-drop svg'), shelf = pick('[data-shelf] img, [data-shelf] canvas, [data-shelf] svg');"
                " const tag = e => e.tagName === 'svg' && e.querySelector('image') ? 'SVG+IMAGE' : e.tagName;"
                " const kind = a => a.reduce((m, e) => (m[tag(e)] = (m[tag(e)] || 0) + 1, m), {});"
                " const loaded = a => a.filter(e => e.tagName !== 'IMG' || (e.complete && e.naturalWidth > 0)).length;"
                " return {desk: kind(desk), desk_loaded: loaded(desk), desk_n: desk.length, shelf: kind(shelf), shelf_loaded: loaded(shelf), shelf_n: shelf.length,"
                " sizes: desk.slice(0, 3).map(e => e.tagName === 'IMG' ? [e.naturalWidth, e.naturalHeight] : null)}; })()")
    R.check("SV-35 D-226 shelf and desk thumbnails are small raster images, every one painted",
            bool(th and th["desk_n"] and th["desk_n"] == th["desk_loaded"] and th["shelf_n"] == th["shelf_loaded"] and set(th["desk"]) <= {"IMG", "SVG+IMAGE", "CANVAS"}), th)
    if len(order) < 2:
        R.check("SV-33 desk built with pages (drag from the shelf)", False, {"order": order})
        return
    # Scatter: split the desk into separate files
    mark_time()
    m = desk_menu("Scatter")
    card = cdp.js("(() => { " + VIS + " const c = [...document.querySelectorAll('.chvd-card, [role=dialog], .modal, [class*=dlg], [class*=card]')].filter(vis).filter(e => /scatter/i.test(e.innerText || ''))[0]; if (!c) return null; const r = c.getBoundingClientRect();"
                  " return {cls: (c.className || '').toString().slice(0, 60), text: c.innerText.slice(0, 300), inside: r.left >= 0 && r.top >= 0 && r.right <= innerWidth + 1 && r.bottom <= innerHeight + 1, buttons: [...c.querySelectorAll('button')].filter(vis).map(b => [(b.innerText || b.getAttribute('aria-label') || '').trim().slice(0, 30), Math.round(b.getBoundingClientRect().height), b.disabled])}; })()")
    shot("sv33-scatter-card")
    go = tap("Scatter", sel="[class*=card] button, [role=dialog] button, .modal button, .bdlg button, button")
    time.sleep(2)
    q = page_op_ask("Scatter")
    picker = None
    xml = ui_dump()
    if "documentsui" in xml:
        picker = "folder" if "USE THIS FOLDER" in xml.upper() else "file"
        sh("mkdir -p /sdcard/Download/at-scatter")
        folder_picker("at-scatter") if picker == "folder" else save_picker()
    time.sleep(6)
    w = output_where("scatter")
    shot("sv33-scatter-after")
    R.check("SV-33a Scatter: card whole on screen, asks where (Android's picker), files land where the person can find them",
            bool(go) and bool(w["visible_to_the_person"]) and not w["only_inside_the_app"],
            {"menu": m, "card": card, "go": go, "question": q, "picker": picker, **w})
    if in_picker():
        sh("input keyevent KEYCODE_BACK")
    # Lift: selected pages out
    cdp.js("Blazor.navigateTo('/bench')")
    time.sleep(1.5)
    desk_menu("Select all pages")
    time.sleep(1)
    mark_time()
    m = desk_menu("Lift")
    q = page_op_ask("Lift")
    picker = None
    xml = ui_dump()
    if "documentsui" in xml:
        picker = "folder" if "USE THIS FOLDER" in xml.upper() else "file"
        folder_picker("at-scatter") if picker == "folder" else save_picker()
    time.sleep(6)
    w = output_where("lift")
    shot("sv33-lift-after")
    R.check("SV-33b Lift (selected pages): asks where, the file lands where the person can find it",
            bool(m["hit"]) and bool(w["visible_to_the_person"]) and not w["only_inside_the_app"], {"menu": m, "question": q, "picker": picker, **w})
    if in_picker():
        sh("input keyevent KEYCODE_BACK")
    # Combine into one: needs two desks
    cdp.js("Blazor.navigateTo('/bench')")
    time.sleep(1.5)
    add = tap("Add desk", sel="button")
    time.sleep(1.5)
    comb = find("Combine into one", sel="button")
    hit = tap("Combine into one", sel="button") if comb and not comb.get("disabled") else None
    time.sleep(2)
    cq = cdp.js("(() => { const c = document.querySelector('.closeq, .pageopq'); return c ? c.innerText.slice(0, 300) : null; })()")
    if cq:
        shot("sv33-combine-question")
        tap("Continue", "Combine", "OK", "Yes", sel=".closeq button, .pageopq button")
        time.sleep(2)
    shot("sv33-combine")
    # Round 28/28b tablet: Combine opens Android's save picker ("Combined.pdf"). It was left open, so the Press
    # taps below landed on the picker's file list (that is what the "Press" failure was). Save it and record where it went.
    cw = {}
    if in_picker():
        mark_time()
        save_picker()
        time.sleep(4)
        cw = output_where("combine")
    for _ in range(8):           # R29 tablet-36: the picker was still closing; my Back then reached the app (Home question)
        if not in_picker():
            break
        time.sleep(1)
    if in_picker():
        sh("input keyevent KEYCODE_BACK")
        time.sleep(1)
    if cdp.js("!!document.querySelector('.closeq')"):
        tap("Cancel", sel=".closeq button")
        time.sleep(1)
    R.check("SV-33c Combine into one (recorded): with two desks it is offered and joins them",
            "n/a (recorded)", {"add_desk": bool(add), "button": comb, "pressed": bool(hit), "question": cq, "desks_after": cdp.js("document.querySelectorAll('.desk-drop').length"), "says": says(), **cw})
    # Press from the shelf: card size and where the pressed file goes (AT-23's route)
    if cdp.js("!!document.querySelector('.closeq')"):
        tap("Cancel", sel=".closeq button")
        time.sleep(1)
    st = cdp.js(BENCH)
    if not st["shelfVisible"] and st["shelfHead"]:
        tap_xy(st["shelfHead"]["x"], st["shelfHead"]["y"])
        time.sleep(1.5)
    cdp.js("(() => { const b = document.querySelector('.shelf-ic[title=Press]'); if (b) b.scrollIntoView({block: 'center'}); })()")
    time.sleep(0.8)
    pr = tap("Press", sel=".shelf-ic")
    time.sleep(2)
    card = cdp.js("(() => { " + VIS + " const c = [...document.querySelectorAll('.chvd-card, [role=dialog], .modal')].filter(vis)[0]; if (!c) return null; const r = c.getBoundingClientRect();"
                  " return {w: Math.round(r.width), h: Math.round(r.height), vw: innerWidth, vh: innerHeight, inside: r.left >= 0 && r.top >= 0 && r.right <= innerWidth + 1 && r.bottom <= innerHeight + 1, text: c.innerText.slice(0, 240),"
                  " buttons: [...c.querySelectorAll('button')].filter(vis).map(b => [(b.innerText || b.getAttribute('aria-label') || '').trim().slice(0, 30), Math.round(b.getBoundingClientRect().height)])}; })()")
    shot("sv33-press-card")
    mark_time()
    go = tap("Press →", sel="button")
    time.sleep(3)
    if "documentsui" in ui_dump():
        save_picker()
    time.sleep(5)
    w = output_where("press")
    small = [b for b in (card or {}).get("buttons", []) if b[1] < 44]
    R.check("SV-33d shelf › Press: the card fits on screen with ≥ 44 dp buttons, and the pressed file lands where the person can find it",
            bool(card and card["inside"] and not small and w["visible_to_the_person"] and not w["only_inside_the_app"]), {"shelf_press": pr, "card": card, "go": go, **w})
    if in_picker():
        sh("input keyevent KEYCODE_BACK")
    cdp.js("Blazor.navigateTo('/')")


def sv34_desk_menu_landscape():
    """AT-50 in landscape: can a finger reach the lower desk tools (Scatter, Lift, Bind desk) with the Shelf as it opens?"""
    from lib import set_rotation, portrait_rotation
    order = build_desk("sv-desk-l.pdf", 2)
    set_rotation(1 - portrait_rotation())
    time.sleep(3)
    cdp.close()
    cdp.connect(60)
    _wv[0] = None
    shot("sv34-landscape-desk")
    out = {"order": order}
    for name in ("Scatter", "Lift", "Bind desk"):
        m = desk_menu_reach_only(name)
        out[name] = m
        shot("sv34-menu-" + name.split()[0].lower())
        cdp.js("document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true}))")
        tap("Done", sel=".desk-menu button, .desk-menu *")
        time.sleep(0.8)
    set_rotation(portrait_rotation())
    time.sleep(2)
    ok = all(((out[n] or {}).get("reach") or {}).get("on_screen") and ((out[n] or {}).get("reach") or {}).get("on_top") == "the menu" for n in ("Scatter", "Lift", "Bind desk"))
    R.check("SV-34 (AT-50) landscape: Scatter, Lift and Bind desk in the desk ⋯ menu are on screen and not covered", ok, out)
    cdp.js("Blazor.navigateTo('/')")


def sv38_at31_no_access():
    """AT-31 (fixed in platform/android 897f99d): a file shared or sent to Open with by an app that gave no read
    access gets the reason ("the app that sent it didn't give access"), not the general "couldn't open"; no tab opens."""
    from lib import push_media, as_shell_user
    fresh_app()
    cdp.js("Blazor.navigateTo('/')")
    time.sleep(1.5)
    dismiss_messages()
    src = os.path.join(OUT, "at31-noaccess.pdf")
    open(src, "wb").write(open(os.path.join(FX, "doc-12p.pdf"), "rb").read())
    uri = push_media(src, "at31-noaccess.pdf")
    want = "the app that sent it didn't give access"
    for how, cmd in (("Share", f"am start -a android.intent.action.SEND -t application/pdf --eu android.intent.extra.STREAM '{uri}' -p {PKG}"),
                     ("Open with", f"am start -a android.intent.action.VIEW -d '{uri}' -t application/pdf -p {PKG}")):
        tabs0 = cdp.js("[...document.querySelectorAll('.rtab-name, .ph-row-l')].map(e => e.textContent.trim())")
        as_shell_user(cmd)       # no --grant-read-uri-permission: the sender gave no access
        cdp.close()
        cdp.connect(60)
        said = cdp.wait(f"{BODY}.includes({json.dumps(want)})", 15)
        shot(f"sv38-at31-{how.replace(' ', '-').lower()}")
        tabs1 = cdp.js("[...document.querySelectorAll('.rtab-name, .ph-row-l')].map(e => e.textContent.trim())")
        R.check(f"SV-38 AT-31 {how} with no read access: the app says the sender didn't give access, and no tab opens",
                bool(said) and tabs1 == tabs0, {"uri": uri, "reason_seen": bool(said), "app_says": says(),
                                                 "tabs_before": tabs0, "tabs_after": tabs1})
        dismiss_messages()


def sv36_at45_still_asks():
    """AT-45 (a) the other side: a merge that includes a file with form fields still asks, naming what is left out."""
    fresh_app()
    push("form.pdf", "sv-merge-form.pdf"); push("doc-12p.pdf", "sv-merge-plain.pdf")
    o1, o2 = pick_open("sv-merge-form.pdf"), pick_open("sv-merge-plain.pdf")
    if not (o1["opened"] and o2["opened"]):
        R.check("SV-36 two files opened through the picker", False, {"a": o1, "b": o2})
        return
    cdp.js("Blazor.navigateTo('/reader')")
    time.sleep(1.5)
    doc_action("Merge files…", "Merge files")
    time.sleep(2.5)
    tap("Add open documents")
    time.sleep(2)
    tap("Merge & Save", "Merge and save", "Merge")
    time.sleep(2.5)
    q = cdp.js("(() => { const c = document.querySelector('.pageopq'); return c ? {title: (c.querySelector('.closeq-title') || {}).innerText, text: (c.querySelector('.closeq-text') || c).innerText.slice(0, 400)} : null; })()")
    shot("sv36-question")
    R.check("SV-36 AT-45 (a): a merge with a form file still asks first and names the form fields", bool(q and re.search(r"form|field", (q.get("text") or ""), re.I)), q)
    if q:
        tap("Cancel", sel=".pageopq button")
    if in_picker():
        sh("input keyevent KEYCODE_BACK")
    cdp.js("Blazor.navigateTo('/')")


def sv39_at58_nothing_to_save():
    """AT-58 (R33): with an empty text mark the Marks card says "Nothing to save", yet Save as new PDF opened the picker and left a
    0-byte file with no message. Checks: either Save as doesn't reach the picker, or no 0-byte PDF is left behind; and the app says so."""
    fresh_app()
    cdp.js("Blazor.navigateTo('/')")
    time.sleep(1.5)
    hit = tap("Open a document", sel=".ph-fab") if phone() else tap("Choose a document to open", "Open (Ctrl O)", "Open")
    time.sleep(2.5)
    ok, _ = picker_choose("sv-nothing.pdf")
    if not cdp.wait("document.querySelectorAll('.rpage svg').length > 0", 40):
        shot("sv39-not-open")
        R.check("SV-39 AT-58 Save as with nothing to save leaves no empty file", "n/a: the file didn't open (my step)", {"picked": ok})
        return
    mode("Mark")
    new_text_mark()                     # an empty text box: the card says Nothing to save
    keyboard_away()
    card = cdp.js("[...document.querySelectorAll('.fcard, .ph-sheet')].map(e => e.innerText).join(' ').slice(0, 300)") or ""
    nothing = bool(re.search(r"nothing to save", card, re.I))
    s = save_as()
    sizes = {f: (sh(f"stat -c %s '{f}'") or "").strip() for f in s["files"]}
    empty = [f for f, z in sizes.items() if z == "0"]
    said = " ".join(s["app_says"] or [])
    shot("sv39-at58")
    # R34c: the card up is the text box's own card, so "Nothing to save" isn't on it; a 0-byte file is wrong whatever the card says.
    R.check("SV-39 AT-58 Save as with an empty text box leaves no 0-byte file (and says so if nothing was saved)",
            not empty and (bool(s["files"]) or bool(re.search(r"nothing", said, re.I))),
            {"card": card, "nothing_to_save_on_card": nothing, "picker": s["picker"], "files": sizes, "app_says": s["app_says"]})
    for f in empty:                     # don't leave it for later cases to trip over
        sh(f"rm -f '{f}'")


def sv37_m30_rail_touch():
    """M-30 by touch (tablet). The View rail shows only when the window is 1000 px or wider (tablet landscape); below
    that (tablet portrait) it folds into a "View" button on the Tools rail that opens the View card (shell.css).
    Landscape: one tap on the rail's Zoom in acts at once; the rail doesn't stay open after the finger lifts; a vertical
    page swipe beside it doesn't open it; its buttons are at least 44 px. Portrait: one tap on View opens the card, one
    tap on a zoom chip acts at once, the chips are at least 44 px. (R28e looked for the rail in portrait: my fault.)"""
    if phone():
        R.check("SV-37 M-30 rail by touch", "n/a (the phone has no side rails)", None)
        return
    fresh_app()
    if not pick_open("sv-more.pdf")["opened"]:
        R.check("SV-37 file opened through the picker", False, None)
        return
    cdp.js("Blazor.navigateTo('/reader')")
    time.sleep(2)
    RAIL = ("(() => { const r = document.querySelector('.srail-view'); if (!r) return null; const rr = r.getBoundingClientRect();"
            " const z = [...r.querySelectorAll('button')].find(b => /^zoom in$/i.test(b.getAttribute('aria-label') || ''));"
            " const zr = z ? z.getBoundingClientRect() : null; const pct = (r.innerText.match(/(\\d+)%/) || [])[1];"
            " return {open: r.classList.contains('open'), shown: rr.width > 0 && getComputedStyle(r).display !== 'none', rail: [Math.round(rr.left), Math.round(rr.top), Math.round(rr.width), Math.round(rr.height)],"
            " zoom_in: zr && zr.width > 0 ? [zr.left + zr.width / 2, zr.top + zr.height / 2, Math.round(zr.width), Math.round(zr.height)] : null, pct: pct ? +pct : null,"
            " small: [...r.querySelectorAll('button')].filter(b => b.getBoundingClientRect().width > 0 && b.getBoundingClientRect().height < 44).map(b => [b.getAttribute('aria-label'), Math.round(b.getBoundingClientRect().height)]),"
            " page: (document.querySelector('.rpage') || {getBoundingClientRect: () => ({width: 0})}).getBoundingClientRect().width, iw: innerWidth}; })()")
    # Landscape: the rail itself
    set_rotation(1 - portrait_rotation())
    time.sleep(3)
    a = cdp.js(RAIL)
    shot("sv37-land-before")
    if not a or not a.get("zoom_in"):
        R.check("SV-37 M-30 landscape: a View rail with Zoom in", False, a)
    else:
        tap_xy(a["zoom_in"][0], a["zoom_in"][1])          # one finger tap, nothing before it
        time.sleep(1.5)
        b = cdp.js(RAIL)
        shot("sv37-land-after-one-tap")
        R.check("SV-37a M-30 landscape: one tap on the View rail's Zoom in acts at once (zoom goes up, the page gets bigger)",
                bool(b and ((a.get("pct") and b.get("pct") and b["pct"] > a["pct"]) or b["page"] > a["page"] + 2)), {"before": a, "after": b})
        R.check("SV-37b M-30 landscape: after the finger lifts the rail doesn't stay open over the page", bool(b and not b["open"]), {"after": b})
        x = a["rail"][0] - 40
        p1, p2 = to_screen(x, 600), to_screen(x, 250)
        sh(f"input swipe {p1[0]} {p1[1]} {p2[0]} {p2[1]} 400")
        time.sleep(1.2)
        c = cdp.js(RAIL)
        shot("sv37-land-after-swipe")
        R.check("SV-37c M-30 landscape: a page swipe beside the rail doesn't open it", bool(c and not c["open"]), {"after_swipe": c})
        R.check("SV-37d M-30 landscape: the View rail's buttons are at least 44 px tall", not a["small"], {"zoom_in_size": a["zoom_in"][2:], "under_44": a["small"]})
    # Portrait: the rail folds into "View" on the Tools rail
    set_rotation(portrait_rotation())
    time.sleep(3)
    d = cdp.js(RAIL)
    fold = cdp.js("(() => { const b = [...document.querySelectorAll('.rb-viewfold')].find(x => x.getBoundingClientRect().width > 0);"
                  " if (!b) return null; const r = b.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2, Math.round(r.width), Math.round(r.height)]; })()")
    if not fold:
        R.check("SV-37e M-30 portrait: the View rail folds into a View button on the Tools rail", False, {"rail": d})
        return
    tap_xy(fold[0], fold[1])
    time.sleep(1.5)
    CARD = ("(() => { const c = [...document.querySelectorAll('.fcard')].find(x => x.getBoundingClientRect().width > 0 && /zoom/i.test(x.innerText));"
            " if (!c) return null; const chips = [...c.querySelectorAll('.fc-chip')].map(b => { const r = b.getBoundingClientRect();"
            " return [b.innerText.trim(), r.left + r.width / 2, r.top + r.height / 2, Math.round(r.height), b.classList.contains('on')]; });"
            " return {meta: ((c.querySelector('.fcard-m') || {innerText: ''}).innerText.match(/(\\d+)%/) || [])[1], chips}; })()")
    e = cdp.js(CARD)
    shot("sv37-port-view-card")
    R.check("SV-37e M-30 portrait: one tap on View (Tools rail) opens the View card", bool(e), {"fold_button": fold, "card": e, "rail": d})
    if not e:
        return
    cur = int(e["meta"]) if e.get("meta") else None
    zchips = [ch for ch in e["chips"] if ch[0].rstrip("%").isdigit()]     # R30b: "Reset" is an .fc-chip too
    bigger = [ch for ch in zchips if cur and int(ch[0].rstrip("%")) > cur]
    page0 = cdp.js("(document.querySelector('.rpage') || {getBoundingClientRect: () => ({width: 0})}).getBoundingClientRect().width")
    if bigger:
        tap_xy(bigger[0][1], bigger[0][2])
        time.sleep(1.5)
    f = cdp.js(CARD)
    page1 = cdp.js("(document.querySelector('.rpage') || {getBoundingClientRect: () => ({width: 0})}).getBoundingClientRect().width")
    shot("sv37-port-after-chip")
    R.check("SV-37f M-30 portrait: one tap on a larger zoom chip in the View card acts at once",
            bool(bigger and ((f and f.get("meta") and int(f["meta"]) > cur) or (page1 or 0) > (page0 or 0) + 2)),
            {"chip": bigger[:1], "before_pct": cur, "after": f, "page_before": page0, "page_after": page1})
    small = [c for c in zchips if c[3] < 44]
    R.check("SV-37g M-30 portrait: the View card's zoom chips are at least 44 px tall", not small, {"chips": e["chips"], "fold_button": fold})
    dismiss_messages()
    sh("input keyevent KEYCODE_BACK")


def r18_reset():
    """After the round 18 cases: a fresh app, so the regression runs with one tab at a time as in earlier rounds."""
    sh(f"pm clear {PKG}")
    sh(f"am start -W -n {COMP}")
    cdp.close()
    cdp.connect(60)
    cdp.wait("!!(window.Blazor && Blazor.navigateTo) && document.getElementById('app').children.length > 0", 60)
    _wv[0] = None


def sv20_desk_numbers(prefix="பக்கம் ", control=False):
    """D-211 / D-217 / D-223(2): Tamil in a desk's page numbering (Arrange › Number › Bates › Prefix), then Bind. Runs on SV-5's desk.
    control=True: the same steps with a plain Latin prefix, to show numbering reaches the bound file at all (AT-39)."""
    mode("Arrange")
    time.sleep(1.5)
    # The desk's own ⋯ menu › Number pages (the shelf sheet may cover it: put it down first)
    st = cdp.js(BENCH)
    if st and st.get("shelfVisible") and st.get("shelfHead"):
        tap_xy(st["shelfHead"]["x"], st["shelfHead"]["y"]); time.sleep(1.5)     # put the Shelf down: it can cover the desk menu
    more = tap("More actions", sel=".desk-more")
    time.sleep(1.5)
    menu = cdp.js("(() => { const m = document.querySelector('.desk-menu'); if (!m) return null; const r = m.getBoundingClientRect(); const c = document.elementFromPoint(r.left + r.width / 2, r.top + 20); return {w: r.width, h: r.height, on_top: !!(c && m.contains(c)), covered_by: c && !m.contains(c) ? (c.className || c.tagName) : null}; })()")
    shot("r18-desk-menu")
    cdp.js("(() => { const b = [...document.querySelectorAll('.desk-menu button')].find(e => /Number pages/.test(e.innerText)); if (b) b.scrollIntoView({block: 'center'}); })()")
    time.sleep(0.8)
    hit = tap("Number pages", sel=".desk-menu button")
    if not hit:
        hit = tap("Page / Bates numbering", "Number", sel=".bt, .ph-sheet *, button")
    time.sleep(1.5)
    tap("Bates", sel=".modal button, button")     # the Prefix field belongs to the Bates style (Page X has no text of its own)
    time.sleep(1)
    put = cdp.js("(() => { const l = [...document.querySelectorAll('.imp-fld')].find(e => /Prefix/.test(e.innerText)); const i = l && l.querySelector('input'); if (!i) return null;"
                 " const set = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set; set.call(i, " + json.dumps(prefix) + "); i.dispatchEvent(new Event('input', {bubbles: true})); i.dispatchEvent(new Event('change', {bubbles: true})); return i.value; })()")
    shot("r18-desk-numbering")
    applied = tap("Apply", sel=".modal button, .chvd-card button, [role=dialog] button, button") if put else None
    time.sleep(1.5)
    refused_at_apply = next((l.strip() for l in (cdp.js(BODY) or "").splitlines() if NOT_HELD in l), None)
    mark_time()
    bind = tap("Bind all", "Bind desk", "Bind", sel=".ph-fab, .ph-pager, .rb, .bt-bind, button") if applied else None
    time.sleep(3)
    page_op_ask("Bind (Tamil numbers)", record=False)   # Tamil: refused before any question (D-223); "Pg ": the desk was already asked about in SV-5c
    xml = ui_dump()
    if "documentsui" in xml:
        folder_picker("at-bind")
    time.sleep(6)
    files = new_pdfs()
    line = refused_at_apply or next((l.strip() for l in (cdp.js(BODY) or "").splitlines() if NOT_HELD in l), None)
    got = None
    if files:
        rd, pages = read(files[-1], "sv20-desk-numbers.pdf")
        got = {"tamil_in_text": any("பக்கம்" in p for p in pages), "question_marks": sum(p.count("?") for p in pages), "p1_tail": pages[0][-80:] if pages else None}
    shot("r18-desk-numbering-after" + ("-latin" if control else ""))
    if control:
        rendered = None
        if files:
            rd, pages = read(files[-1], "sv20-desk-numbers-latin.pdf")
            rendered = [p[-40:] for p in pages]
        R.check("SV-20 control: a Latin Bates prefix (\"Pg \") reaches the bound file as Pg 1, Pg 2",
                bool(files) and all(f"Pg {n}" in p for n, p in zip((1, 2), [pp for pp in (pages if files else [])])),
                {"prefix_set": put, "files": files, "page_tails": rendered, "app_says": says()})
        return
    R.check("SV-20 D-211/D-217/D-223(2) Tamil prefix in a desk's page numbers, then Bind: refused with the sentence and nothing written, or written correctly — never garbled",
            "n/a (numbering not reached)" if not put else bool((line and not files) or (got and got["tamil_in_text"])),
            {"desk_more": more, "desk_menu": menu, "number_button": hit, "prefix_set": put, "applied": applied, "bind": bind, "files": files, "pdf": got, "refusal": line, "app_says": says()})


CASES = [("SV-1", sv1_text), ("SV-2", sv2_shape), ("SV-3", sv3_form), ("SV-4", sv4_held if HELD else sv4_redact), ("SV-7", sv7_password), ("SV-8", sv8_compress),
         ("SV-9", sv9_flatten), ("SV-10", sv10_rotated), ("SV-12", sv12_zoom), ("SV-11", sv11_excel), ("SV-14", sv14_excel_resize), ("SV-13", sv13_close_card), ("SV-15", sv15_pinch_modes), ("SV-16", sv16_other_outputs), ("SV-6", sv6_print), ("SV-5", sv5_arrange)]
if phone():
    # Round 11: the phone stopped answering after the third Mark › Save as. Everything else first, so it is covered whatever happens.
    first = ["SV-11", "SV-14", "SV-12", "SV-10", "SV-1", "SV-2", "SV-3", "SV-13"]     # what round 12 did not reach on the phone
    CASES = [c for c in CASES if c[0] in first] + [c for c in CASES if c[0] not in first]
only = [x for x in os.environ.get("AT_SAVES_ONLY", "").split(",") if x]
if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "run.json")):
    only = only or [x for x in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "run.json"))).get("saves_only", "").split(",") if x]
if R18:
    # Round 18 (patch 35): the new checks first, so they are covered whatever happens later in the run.
    CASES = [("SV-17", sv17_d205), ("SV-21", sv21_locked), ("SV-19", sv19_tamil_mark), ("SV-22", sv22_moved_or_changed), ("SV-18", sv18_back_cancel)] + ([("SV-23", sv23_b38_mark_password), ("SV-24", sv24_d225_assemble), ("SV-25", sv25_wt32), ("SV-26", sv26_d225_headers), ("SV-27", sv27_b40_hidden_sheet), ("SV-28", sv28_d227_open_session)] if R21 else []) + [("R18-reset", r18_reset)] + CASES + [("SV-20", sv20_desk_numbers), ("SV-20c", lambda: sv20_desk_numbers("Pg ", control=True))]
if COVER:
    CASES = [("SV-29", sv29_merge), ("SV-30", sv30_desk_first_look), ("SV-31", sv31_open_with_on_arrange), ("SV-32", sv32_print_range_and_owner), ("SV-33", sv33_desk_tools), ("SV-34", sv34_desk_menu_landscape), ("SV-36", sv36_at45_still_asks), ("SV-37", sv37_m30_rail_touch), ("SV-38", sv38_at31_no_access), ("SV-39", sv39_at58_nothing_to_save)] + CASES
if only:
    CASES = [c for c in CASES if c[0] in only]
health("start")
for name, fn in CASES:
    case(name, fn)

log = adb("logcat", "-d", "-v", "epoch")
# Only the app's own crashes count: a FATAL EXCEPTION is followed by "Process: <name>". The test's uiautomator
# (an app_process run as root) can die too (round 20: "UiAutomation … Bad file descriptor"); that one is mine.
lines = log.splitlines()
fatal, harness = [], []
for i, l in enumerate(lines):
    if "FATAL EXCEPTION" in l:
        proc = next((x for x in lines[i + 1:i + 4] if "Process:" in x), "")
        (fatal if PKG in proc else harness).append(l.strip()[-120:] + " | " + proc.strip()[-80:])
    elif f"ANR in {PKG}" in l:
        fatal.append(l.strip()[-160:])
R.check("R-10 no crash / ANR in the save suite (the app's own)", not fatal, {"app": fatal[:5], "test_tools_not_counted": harness[:3]})
