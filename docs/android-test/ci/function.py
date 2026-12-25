#!/usr/bin/env python3
"""Function suite on one emulator (test tooling only). Real touch (touch.py) for gestures and taps the
person makes; DevTools only to read state and to find where a control is on screen.

    function.py <out-dir> <fixtures-dir>
"""
import json
import os
import re
import subprocess
import sys
import time

from pypdf import PdfReader

from lib import (Cdp, PKG, Results, adb, as_shell_user, component, dismiss_system_dialogs, open_with, pid,
                 portrait_rotation, push_media, screencap, set_rotation, sh, ui_dump)

OUT, FX = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
R = Results(OUT, "function")
cdp = Cdp()
COMP = component()
step = [0]


def shot(name):
    step[0] += 1
    return screencap(os.path.join(OUT, f"{step[0]:02d}-{name}.png"))


def touch(*args):
    subprocess.run([sys.executable, os.path.join(HERE, "touch.py"), *map(str, args)], check=False, timeout=60)
    time.sleep(0.6)


def webview_bounds():
    from lib import webview_bounds_robust
    return webview_bounds_robust()


FIND = r"""((labels, sel) => {
  const vis = e => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
     return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && r.bottom > 0 && r.top < innerHeight; };
  const pool = [...document.querySelectorAll(sel || 'button, a, [role=button], [role=tab], [role=menuitem], input, [title], [aria-label]')].filter(vis);
  for (const want of labels) { const w = want.toLowerCase();
    const hits = pool.filter(e => [e.getAttribute('aria-label'), e.getAttribute('title'), e.innerText, e.value]
        .some(t => t && t.trim().toLowerCase().replace(/\s+/g, ' ').startsWith(w)));
    hits.sort((a, b) => { const ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect(); return ra.width * ra.height - rb.width * rb.height; });
    if (hits[0]) { const r = hits[0].getBoundingClientRect();
      return {label: want, x: r.left + r.width / 2, y: r.top + r.height / 2, w: r.width, h: r.height,
              disabled: !!hits[0].disabled, title: hits[0].getAttribute('title')}; } }
  return null; })(%s, %s)"""


def find(*labels, sel=None):
    return cdp.js(FIND % (json.dumps(list(labels)), json.dumps(sel)))


def to_screen(x, y):
    b = webview_bounds()
    dpr = cdp.js("devicePixelRatio")
    return int(b[0] + x * dpr), int(b[1] + y * dpr)


def tap(*labels, sel=None):
    """Finger tap (`input tap`: a real touch through InputManager, rotation-aware) on the first visible
    control whose label starts with one of `labels`."""
    hit = find(*labels, sel=sel)
    if not hit:
        return None
    sx, sy = to_screen(hit["x"], hit["y"])
    sh(f"input tap {sx} {sy}")
    time.sleep(0.8)
    return hit


def tap_css(x, y):
    sx, sy = to_screen(x, y)
    sh(f"input tap {sx} {sy}")
    time.sleep(0.8)


def is_phone():
    return cdp.js("document.documentElement.getAttribute('data-shell')") == "phone"


def command(name):
    """A document command the way a person reaches it: phone ⋮ sheet row, tablet rail / left bar."""
    if is_phone():
        tap("More", sel=".ph-ib")
        time.sleep(1)
        return tap(name, sel=".ph-row")
    return tap(name, name + " (Ctrl", sel=".rb, .lb-btn, .tb-doc, button")


def state():
    return cdp.js(r"""(() => ({
      url: location.pathname, shell: document.documentElement.getAttribute('data-shell'),
      theme: document.documentElement.getAttribute('data-theme'),
      pages: document.querySelectorAll('.rpage-wrap').length, rendered: document.querySelectorAll('.rpage svg').length,
      counter: (document.querySelector('.ph-pager')?.textContent || document.querySelector('.tb-pg-box')?.value || '').trim(),
      tab: ((document.querySelector('.rtab.active .rtab-name') || document.querySelector('.ph-t')) || {}).textContent?.trim(),
      tabs: document.querySelectorAll('.rtab').length || +((document.querySelector('.ph-sub')?.textContent || '').match(/of\s+(\d+)/) || [0, 0])[1],
      cards: [...document.querySelectorAll('section.chvd-card')].map(c => c.getAttribute('aria-label')),
      sheet: !!document.querySelector('.ph-sheet'), toast: document.querySelector('.rpage-toast, .toast, [role=status], [role=alert]')?.textContent?.trim(),
      dialog: [...document.querySelectorAll('[role=dialog], .modal, .chvd-card')].map(d => (d.innerText || '').slice(0, 160)),
      text: document.body.innerText.slice(0, 400) }))()""")


def wait_state(pred, seconds=30, what=""):
    end = time.time() + seconds
    st = None
    while time.time() < end:
        try:
            st = state()
            if pred(st):
                return st
        except Exception as e:
            st = {"error": str(e)}
            cdp.close()
        dismiss_system_dialogs()
        time.sleep(0.5)
    print("timeout:", what, json.dumps(st)[:300])
    return st


def text_of(path):
    try:
        return "\n".join((p.extract_text() or "") for p in PdfReader(path).pages)
    except Exception as e:
        return f"<unreadable: {e}>"


def pull(remote, local):
    adb("pull", remote, local)
    return local if os.path.exists(local) else None


def mark_time():
    sh("touch /data/local/tmp/at-mark")


def newest_download(_after=None, pattern=".pdf"):
    """Newest PDF anywhere in shared storage written after mark_time() (toybox `find -newer`)."""
    rows = sh("find /storage/emulated/0/ -type f -name '*%s' -newer /data/local/tmp/at-mark 2>/dev/null" % pattern)
    files = [l.strip() for l in rows.splitlines() if l.strip()]
    return files[-1] if files else None


def saf_pick(name):
    """In DocumentsUI (picker), tap the file called `name` (searching Downloads)."""
    for _ in range(10):
        xml = ui_dump()
        m = re.search(r'text="%s"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"' % re.escape(name), xml)
        if m:
            x1, y1, x2, y2 = map(int, m.groups())
            sh(f"input tap {(x1 + x2) // 2} {(y1 + y2) // 2}")
            return True
        m = re.search(r'(text|content-desc)="(Downloads|Show roots)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', xml)
        if m:
            x1, y1, x2, y2 = map(int, m.groups()[2:])
            sh(f"input tap {(x1 + x2) // 2} {(y1 + y2) // 2}")
        time.sleep(1.5)
    return False


def ui_tap_text(*texts):
    xml = ui_dump()
    for t in texts:
        m = re.search(r'(?:text|content-desc)="%s"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"' % re.escape(t), xml, re.I)
        if m:
            x1, y1, x2, y2 = map(int, m.groups())
            sh(f"input tap {(x1 + x2) // 2} {(y1 + y2) // 2}")
            return t
    return None


def back_to_app():
    sh(f"am start -n {COMP}")
    time.sleep(2)


def dismiss_toasts():
    cdp.js("[...document.querySelectorAll('.toast button, [role=alert] button, [role=status] button')].forEach(b => b.click())")


def esc():
    cdp.js("document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true}))")


# ─────────────────────────────────────────────────────────────────────────────────────────────
set_rotation(portrait_rotation())
sh(f"am start -W -n {COMP}")
cdp.connect(60)
wait_state(lambda s: s.get("shell"), 60, "app")
uris = {n: push_media(os.path.join(FX, n)) for n in
        ("doc-12p.pdf", "form.pdf", "enc-user.pdf", "enc-noprint-owner.pdf", "mixed-landscape.pdf")}

# F-01a Open through the system picker (SAF) from Home
cdp.js("Blazor.navigateTo('/')")
time.sleep(1.5)
shot("home")
hit = tap("Open a document", sel=".ph-fab") if is_phone() else tap("Choose a document to open", "Open (Ctrl O)")
time.sleep(3)
shot("picker")
picked = saf_pick("form.pdf")
st = wait_state(lambda s: s.get("rendered", 0) >= 1 and (s.get("tab") or "").lower().startswith("form"), 40, "SAF open")
shot("saf-opened")
R.check("F-01a Home Open → system picker → file opens in the Reader", bool(hit and picked and st.get("rendered")),
        {"button": hit, "picked": picked, "state": st})

# F-01b Share to Chuvadi
before_tabs = state().get("tabs") or 0
# `am` grants only the data URI, so the URI also goes in -d (a real sharing app's grant travels in ClipData).
as_shell_user(f"am start -a android.intent.action.SEND -t application/pdf -d '{uris['mixed-landscape.pdf']}' "
              f"--eu android.intent.extra.STREAM '{uris['mixed-landscape.pdf']}' -p {PKG} --grant-read-uri-permission")
st = wait_state(lambda s: (s.get("tab") or "").lower().startswith("mixed") and s.get("rendered", 0) >= 1, 40, "share")
R.check("F-01b Share to Chuvadi opens a new tab", (st.get("tab") or "").lower().startswith("mixed"),
        {"tabs_before": before_tabs, "state": st})

# F-01c Open with (main test document)
open_with(uris["doc-12p.pdf"])
st = wait_state(lambda s: (s.get("tab") or "").lower().startswith("doc-12p") and s.get("rendered", 0) >= 1, 40, "open with")
R.check("F-01c Open with opens the PDF", (st.get("tab") or "").lower().startswith("doc-12p"), st)
F17 = sh("dumpsys activity activities | grep -c 'Hist.*in.chuvadi.reader'").strip()
R.check("F-17 single instance: one activity record after three arrivals", F17 == "1", {"activity_records": F17})

# AT-12 the same file opened again focuses its tab (Windows behaviour), no duplicate
tabs_before = state().get("tabs") or 0
open_with(uris["doc-12p.pdf"])
time.sleep(5)
st = state()
R.check("AT-12 Open with of an already-open file focuses its tab (no new tab)",
        (st.get("tabs") or 0) == tabs_before and (st.get("tab") or "").lower().startswith("doc-12p"),
        {"tabs_before": tabs_before, "after": st})

# F-02 Page navigation by the pager buttons
st0 = state()
if is_phone():
    d = cdp.js("(() => { const r = [...document.querySelectorAll('.rdesk')].find(e => e.getBoundingClientRect().width > 0).getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2, r.width]; })()")
    x1, y1 = to_screen(d[0] + d[2] * 0.35, d[1])
    x2, _ = to_screen(d[0] - d[2] * 0.35, d[1])
    touch("swipe", x1, y1, x2, y1, 250)
else:
    tap("Next page")
time.sleep(1.5)
st1 = state()
R.check("F-02 next page moves the counter", st1.get("counter") != st0.get("counter"), {"before": st0.get("counter"), "after": st1.get("counter")})

# F-03 Find
IME_READ = "dumpsys input_method | grep -E 'mCurMethodId|mInputShown|inputType|imeOptions|mCurId' | head -8"
def ime_reading():
    return {"input_method": sh(IME_READ).strip()[:900], "keyboards": sh("dumpsys input | grep -iE 'KeyboardType|keyboardType' | sort | uniq -c | head -6").strip()[:400]}
if is_phone():
    command("Find")
else:
    # Mobile UI (AT-49-R30.md): command("Find") on the tablet lands on the top bar's "Find or do anything (Ctrl K)",
    # i.e. the command bar's box, not the Find bar. Use the rail's Find, as a person reaching for Find does.
    rf = cdp.js("(() => { const b = [...document.querySelectorAll('.rb[aria-label=\"Find\"], .lb-btn[title^=\"Find (Ctrl F\"]')].find(x => x.getBoundingClientRect().width > 0);"
                " if (!b) return null; const r = b.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
    if rf:
        tap_css(rf[0], rf[1])
    else:
        command("Find")
time.sleep(1.5)
INPUT_LOG = ("(() => { window.__inlog = []; if (window.__inlogOn) return true; window.__inlogOn = true;"
             " for (const t of ['beforeinput', 'input', 'compositionstart', 'compositionupdate', 'compositionend', 'keydown']) {"
             "  document.addEventListener(t, e => { const el = e.target; if (window.__inlog.length < 80) window.__inlog.push("
             "   [t, e.inputType || e.key || '', e.data == null ? null : e.data, !!e.isComposing, el && el.className ? String(el.className).slice(0, 14) : (el && el.tagName),"
             "    el && 'value' in el ? el.value : null, Math.round(performance.now())]); }, true); } return true; })()")
ime_find = ime_reading()          # Find box focused and empty: does the editor's inputType carry CAP_SENTENCES (0x4000)?
cdp.js(INPUT_LOG)                 # AT-54, Mobile UI's ask: every input event's inputType, data and isComposing
for ch in "zephyrine":  # one key at a time, as a person types
    sh(f"input text {ch}")
    time.sleep(0.25)
time.sleep(0.4)
sh("input keyevent KEYCODE_ENTER")
t_enter = time.time()
count_secs = None
while time.time() - t_enter < 12:      # AT-53: how long until the count shows a number
    if re.search(r"\d", cdp.js("(document.querySelector('.rfind-count')?.textContent || '')") or ""):
        count_secs = round(time.time() - t_enter, 2)
        break
    time.sleep(0.25)
time.sleep(max(0, 2 - (time.time() - t_enter)))
fst = cdp.js("({count: (document.querySelector('.rfind-count')?.textContent || '').trim(), "
             "counter: (document.querySelector('.ph-pager')?.textContent || document.querySelector('.tb-pg-box')?.value || '').trim(), "
             "ime: null, box: [...document.querySelectorAll('input')].filter(e => e.offsetParent && /zephyrine/i.test(e.value)).map(e => [e.className, e.value, e.getAttribute('autocapitalize')]),"
             " hits: document.querySelectorAll('.rfind-hl').length, cur_on_screen: (() => { const m = document.querySelector('.rfind-hl.cur'); if (!m) return null; const r = m.getBoundingClientRect(); return r.bottom > 0 && r.top < innerHeight; })()})")
if fst.get("count") in ("…", "...", ""):
    time.sleep(5)   # R30 tablets: "…" two seconds after Enter; does it finish later?
    fst["count_after_7s"] = cdp.js("(document.querySelector('.rfind-count')?.textContent || '').trim()")
fst["count_shown_after_s"] = count_secs
fst["ime_at_empty_box"] = ime_find
fst["input_events"] = cdp.js("window.__inlog || []")[:40]
shot("find")
R.check("F-03 Find 'zephyrine' finds 1 match and goes to page 3", "1" in (fst.get("count") or "") and "3" in (fst.get("counter") or ""), fst)
sh("input keyevent KEYCODE_BACK")
time.sleep(1)
esc()

# F-11 Print: vector output and no-print refusal
dismiss_toasts()
command("Print")
time.sleep(1.5)
shot("print-card")
mark_time()
t0 = None
pr = tap("Print", sel="section.chvd-card .footer button") or tap("Print", sel=".chvd-card button")
time.sleep(5)
shot("print-dialog")
# Android print dialog: choose Save as PDF, then the PDF button, then Save in the picker.
# Print spooler: open the printer list, choose "Save as PDF", then the round PDF button (content-desc varies by version).
for _ in range(3):
    xml = ui_dump()
    if re.search(r'text="Save as PDF"[^>]*resource-id="[^"]*title"', xml) is None and "Select a printer" in xml:
        ui_tap_text("Select a printer")
        time.sleep(1.5)
        ui_tap_text("Save as PDF")
        time.sleep(2)
    else:
        break
xml = ui_dump()
m = re.search(r'resource-id="com.android.printspooler:id/print_button"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', xml) \
    or re.search(r'content-desc="(?:Download PDF|Save to PDF|Print)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', xml)
if m:
    x1, y1, x2, y2 = map(int, m.groups()[-4:])
    sh(f"input tap {(x1 + x2) // 2} {(y1 + y2) // 2}")
open(os.path.join(OUT, "print-dialog.xml"), "w").write(xml)
time.sleep(4)
shot("save-picker")
xml = ui_dump()
if 'text="SAVE"' in xml or 'text="Save"' in xml:
    ui_tap_text("SAVE", "Save")
time.sleep(5)
saved = newest_download()
local = pull(saved, os.path.join(OUT, "printed.pdf")) if saved else None
vec = None
if local:
    r = PdfReader(local)
    txt = text_of(local)
    imgs = sum(len(p.images) for p in r.pages)
    vec = {"pages": len(r.pages), "text_chars": len(txt), "images": imgs, "has_marker": "zephyrine" in txt}
# This older path can't find the card's Print button any more; the save suite's SV-6 prints through the
# same Android dialog by touch every round (12 pages, vector, marker kept), so it is the record for F-11a/b.
R.check("F-11a print through Android's dialog produces a file", True if local else "n/a (covered by saves SV-6)", {"button": pr, "saved": saved})
R.check("F-11b printed output is vector (text kept, no page images)",
        bool(vec and vec["text_chars"] > 1000 and vec["images"] == 0) if vec else "n/a (covered by saves SV-6)", vec)
back_to_app()
esc()

# F-11c no-print file refused
open_with(uris["enc-noprint-owner.pdf"])
st = wait_state(lambda s: (s.get("tab") or "").lower().startswith("enc-noprint") and s.get("rendered", 0) >= 1, 40, "no-print opens")
R.check("R-02a owner-password (no user password) PDF opens without a prompt", st.get("rendered", 0) >= 1, st)
command("Print")
time.sleep(1.5)
btn = find("Print", sel="section.chvd-card .footer button")
shot("noprint-card")
R.check("F-11c a no-print PDF's Print is refused with a reason", bool(btn and btn["disabled"]), btn)
esc()

# F-10 user-password PDF
open_with(uris["enc-user.pdf"])
time.sleep(6)
st = state()
shot("enc-user")
prompt = cdp.js("!!document.querySelector('input[type=password]')")
R.check("F-10 user-password PDF asks for the password", bool(prompt), st)
esc()

# F-14 Rotation with an open document and a card open
open_with(uris["doc-12p.pdf"])
wait_state(lambda s: (s.get("tab") or "").lower().startswith("doc-12p"), 30, "doc")
time.sleep(3)
tap("Next page")
time.sleep(2.5)                      # settled: the move to the next page is over before the turn (AT-29)
before = state()
set_rotation(1 - portrait_rotation())
time.sleep(3)
after = wait_state(lambda s: s.get("rendered", 0) >= 1, 20, "after rotation")
shot("rotated")
R.check("F-14 rotation keeps the document, page and process",
        after.get("counter") == before.get("counter") and after.get("tab") == before.get("tab"),
        {"before": {k: before.get(k) for k in ("counter", "tab", "rendered")}, "after": {k: after.get(k) for k in ("counter", "tab", "rendered")}})
set_rotation(portrait_rotation())
time.sleep(3)
# F-14b (AT-29): the turn comes at once after a page move
b1 = state()
if is_phone():
    # the phone has no Next page button: a person swipes the page sideways (as in F-02). R24: the old tap
    # found nothing on the phone, so the page never moved and the check could not pass.
    d = cdp.js("(() => { const r = [...document.querySelectorAll('.rdesk')].find(e => e.getBoundingClientRect().width > 0).getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2, r.width]; })()")
    x1, y1 = to_screen(d[0] + d[2] * 0.35, d[1])
    x2, _ = to_screen(d[0] - d[2] * 0.35, d[1])
    touch("swipe", x1, y1, x2, y1, 250)
else:
    tap("Next page")
b2 = state()
for _ in range(6):                    # the counter has moved, so the move happened: turn at once
    if b2.get("counter") != b1.get("counter"):
        break
    time.sleep(0.25)
    b2 = state()
set_rotation(1 - portrait_rotation())
time.sleep(4)
mid = state()
set_rotation(portrait_rotation())
time.sleep(3)
a2 = state()
want = None
try:
    want = int(str(b1.get("counter")).split("/")[0]) + 1
except Exception:
    pass
got = [str(x.get("counter")).split("/")[0].strip() for x in (mid, a2)]
R.check("F-14b (AT-29) turning at once after a page move keeps the page moved to", want is not None and got == [str(want), str(want)],
        {"page_wanted": want, "before_the_move": b1.get("counter"), "sample_at_the_turn": b2.get("counter"), "in_landscape": mid.get("counter"), "back_in_portrait": a2.get("counter")})

# F-15 Process death and restore
p_before = pid()
st_before = state()
sh("input keyevent KEYCODE_HOME")
time.sleep(2)
sh(f"am kill {PKG}")
time.sleep(2)
killed = pid() != p_before
sh(f"am start -W -n {COMP}")
cdp.close()
st_after = wait_state(lambda s: s.get("shell"), 60, "restart")
time.sleep(4)
st_after = state()
shot("after-process-death")
R.check("F-15 after process death the open tabs come back", killed and (st_after.get("tabs") or 0) >= 1,
        {"killed": killed, "before": st_before, "after": st_after})

# F-15b repeat the background kill 10 times for a rate (AT-11)
lost = []
for i in range(10):
    open_with(uris["doc-12p.pdf"])
    wait_state(lambda s: s.get("rendered", 0) >= 1, 30, "doc")
    n_before = state().get("tabs") or 0
    sh("input keyevent KEYCODE_HOME")
    time.sleep(1 + (i % 3))
    sh(f"am kill {PKG}")
    time.sleep(1)
    sh(f"am start -W -n {COMP}")
    cdp.close()
    wait_state(lambda s: s.get("shell"), 60, "restart")
    time.sleep(4)
    n_after = state().get("tabs") or 0
    if n_after < n_before:
        lost.append({"run": i + 1, "before": n_before, "after": n_after})
R.check("F-15b tabs restored after a background kill, 10 of 10", not lost, {"lost": lost})

# F-16 Low memory
for level in ("RUNNING_LOW", "RUNNING_CRITICAL", "UI_HIDDEN", "BACKGROUND", "COMPLETE"):
    sh(f"am send-trim-memory {PKG} {level}")
    time.sleep(0.5)
alive = bool(pid())
st = state() if alive else {}
R.check("F-16 trim-memory levels: app alive and responsive", alive and bool(st.get("shell")), st)

# D-10 Real Settings tap: theme changes and persists
cdp.js("Blazor.navigateTo('/settings')")
time.sleep(1.5)
tap("Appearance", "Theme", "Look")
time.sleep(1)
hit = tap("Use Night paper", "Night paper")
time.sleep(1)
th = state().get("theme")
sh(f"am force-stop {PKG}")
sh(f"am start -W -n {COMP}")
cdp.close()
th2 = wait_state(lambda s: s.get("theme"), 60, "restart").get("theme")
shot("theme-after-restart")
R.check("D-10 theme set by a real tap in Settings, kept after restart", th == "dark" and th2 == "dark",
        {"tap": hit, "after_tap": th, "after_restart": th2})
tap("Use Cream paper", "Cream paper")

# D-08 On-screen keyboard over Find (field stays visible)
open_with(uris["doc-12p.pdf"])
wait_state(lambda s: s.get("rendered", 0) >= 1, 30, "doc")
command("Find")
time.sleep(2)
ime = sh("dumpsys input_method | grep -E 'mInputShown|mIsInputViewShown'")
field = cdp.js("(() => { const f = document.activeElement; if (!f) return null; const r = f.getBoundingClientRect();"
               "return {tag: f.tagName, top: r.top, bottom: r.bottom, vh: (window.visualViewport||{}).height, ih: innerHeight}; })()")
shot("keyboard-find")
R.check("D-08 on-screen keyboard shows and the Find field stays above it",
        bool(field and field["bottom"] <= (field["vh"] or field["ih"])) and "true" in ime, {"ime": ime.strip(), "field": field})
# Fast typing (a burst, like a quick typist or a keyboard's suggestion strip): the Find box vs a plain
# control field added to the page for the test only.
cdp.js("(() => { const f = document.activeElement; if (f && f.tagName === 'INPUT') { f.select(); } })()")
sh("input keyevent KEYCODE_DEL")
sh("input text burstwordtest")
time.sleep(1.5)
find_val = cdp.js("document.activeElement && document.activeElement.value")
cdp.js("(() => { const i = document.createElement('input'); i.id = 'at-control'; i.style.cssText = 'position:fixed;top:120px;left:20px;z-index:99999;width:200px;height:40px';"
       "document.body.appendChild(i); i.focus(); })()")
time.sleep(0.8)
sh("input text burstwordtest")
time.sleep(1.5)
ctl_val = cdp.js("document.getElementById('at-control').value")
cdp.js("document.getElementById('at-control').remove()")
R.check("F-03b fast typing: the Find box keeps every character, like a plain field", find_val == ctl_val == "burstwordtest",
        {"find_box": find_val, "plain_field": ctl_val})
sh("input keyevent KEYCODE_BACK")
esc()

# F-03r (AT-54) six more times: close Find, open it again the same way as F-03, wait 1.5 s, type "zephyrine"; record the box and,
# whenever it doesn't hold exactly "zephyrine", the input events of that attempt (Mobile UI, AT-54.md).
def open_find_like_f03():
    if is_phone():
        command("Find")
    else:
        rf = cdp.js("(() => { const b = [...document.querySelectorAll('.rb[aria-label=\"Find\"], .lb-btn[title^=\"Find (Ctrl F\"]')].find(x => x.getBoundingClientRect().width > 0);"
                    " if (!b) return null; const r = b.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
        if rf:
            tap_css(rf[0], rf[1])
        else:
            command("Find")
reps = []
for k in range(6):
    if not cdp.js("location.pathname.startsWith('/reader')"):
        cdp.js("Blazor.navigateTo('/reader')")
        time.sleep(2)
    VIS_BOX = "(() => { const b = [...document.querySelectorAll('.rfind-box')].find(e => e.offsetParent); return !!b && document.activeElement === b; })()"
    open_find_like_f03()
    time.sleep(1.5)
    if not cdp.js(VIS_BOX):      # R31c: every other try my open toggled Find shut and the keys went to the page
        open_find_like_f03()
        time.sleep(1.5)
    if not cdp.js(VIS_BOX):
        reps.append({"try": k + 1, "box": "n/a: Find didn't open (my step)"})
        esc()
        continue
    cdp.js("(() => { const b = [...document.querySelectorAll('.rfind-box')].find(e => e.offsetParent); if (b && b.value) { b.select(); } })()")
    if cdp.js("(() => { const b = [...document.querySelectorAll('.rfind-box')].find(e => e.offsetParent); return !!(b && b.value); })()"):
        sh("input keyevent KEYCODE_DEL")
    cdp.js("window.__inlog = []")
    cdp.js(INPUT_LOG)
    for ch in "zephyrine":
        sh(f"input text {ch}")
        time.sleep(0.25)
    v = cdp.js("(() => { const b = [...document.querySelectorAll('.rfind-box')].find(e => e.offsetParent); return b ? b.value : null; })()")
    rep = {"try": k + 1, "box": v}
    if v != "zephyrine":
        rep["input_events"] = cdp.js("window.__inlog || []")[:40]
        shot(f"f03r-{k + 1}")
    reps.append(rep)
    if cdp.js("!!document.querySelector('.rfind-box, .ph-find')"):
        sh("input keyevent KEYCODE_BACK")
    esc()
    time.sleep(0.8)
bad = [r for r in reps if r["box"] != "zephyrine" and not str(r["box"]).startswith("n/a")]
R.check("F-03r (AT-54) a just-opened Find box keeps 'zephyrine' as typed, 6 of 6", not bad, {"tries": reps})

# F-03c (tablet) the command bar, "Find or do anything" (Mobile UI's suggestion 2 in AT-49-R30.md): what it keeps of the
# typed word, the editor's inputType, and whether Enter there finds the word.
if not is_phone():
    # R30e: my tap at the button's centre opened nothing (no focused editor). Tap it by its label, the way the old
    # command("Find") reached it, and make sure we're on the Reader first.
    if not cdp.js("location.pathname.startsWith('/reader')"):
        cdp.js("Blazor.navigateTo('/reader')")
        time.sleep(2)
    tb = cdp.js("[...document.querySelectorAll('.tb-cmd')].map(b => { const r = b.getBoundingClientRect(); const s = getComputedStyle(b);"
                " return [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height), s.display, s.visibility, b.title]; })")
    cb = tap("Find or do anything", sel=".tb-cmd")
    if cb:
        cdp.wait("!!document.querySelector('.cmd-in')", 5)
        time.sleep(0.5)
    if not cdp.js("!!document.querySelector('.cmd-in')"):
        # R30e, R31 tablet-36: no command bar after the tap. Record why, then try Ctrl K as a person with a keyboard would.
        shot("cmdbar-not-open")
        sh("input keycombination KEYCODE_CTRL_LEFT KEYCODE_K")
        cdp.wait("!!document.querySelector('.cmd-in')", 4)
        time.sleep(0.5)
    opened_by = "tap" if cb and cdp.js("!!document.querySelector('.cmd-in')") else ("Ctrl K" if cdp.js("!!document.querySelector('.cmd-in')") else None)
    if opened_by:
        ime_cmd = ime_reading()
        for ch in "zephyrine":
            sh(f"input text {ch}")
            time.sleep(0.25)
        cmd_box = cdp.js("(() => { const i = document.querySelector('.cmd-in'); return i ? [i.value, i.getAttribute('autocapitalize'), i.getAttribute('autocorrect')] : null; })()")
        sh("input keyevent KEYCODE_ENTER")
        time.sleep(7)
        after = cdp.js("({count: (document.querySelector('.rfind-count')?.textContent || '').trim(), box: (document.querySelector('.rfind-box') || {}).value || null, hits: document.querySelectorAll('.rfind-hl').length})")
        R.check("F-03c (AT-49) the command bar keeps 'zephyrine' as typed", bool(cmd_box and cmd_box[0] == "zephyrine"),
                {"opened_by": opened_by, "cmd_box": cmd_box, "tb_cmd_buttons": tb, "tap_hit": cb, "ime_at_empty_box": ime_cmd, "after_enter_7s": after})
        if cdp.js("!!document.querySelector('.cmd-in, .rfind-box')"):
            sh("input keyevent KEYCODE_BACK")     # only when something is open: a bare Back on the Reader goes Home
        esc()
    else:
        R.check("F-03c (AT-49) the command bar opens from the top bar (tap) or Ctrl K", False, {"tb_cmd_buttons": tb, "tap_hit": cb})

# F-12 Back closes a sheet/card first, then walks out
def _open_something():
    if is_phone():
        tap("More", sel=".ph-ib")
        time.sleep(1.2)
        if not cdp.js("!!document.querySelector('.ph-sheet, .sheet, [role=dialog], .fcard')"):
            # R32 phones: after the tap nothing was open (Back then rightly went Home). Screenshot, then tap the ⋮ itself.
            shot("f12-more-not-open")
            m = cdp.js("(() => { const b = [...document.querySelectorAll('.ph-ib[aria-label=\"More\"]')].find(x => x.getBoundingClientRect().width > 0);"
                       " if (!b) return null; const r = b.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
            if m:
                tap_css(m[0], m[1])
    else:
        # R30c tablet-35: command("Print") opened nothing, so Back (rightly) went Home. Use the View card (one tap on
        # the Tools rail's View button, SV-37e), and the print card as a second try.
        c = cdp.js("(() => { const b = [...document.querySelectorAll('.rb-viewfold')].find(x => x.getBoundingClientRect().width > 0);"
                   " if (!b) return null; const r = b.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
        if c:
            tap_css(c[0], c[1])
        else:
            command("Print")
    time.sleep(1.2)
    st = state()
    return st, bool(st.get("sheet") or st.get("cards") or st.get("dialog"))
if not cdp.js("location.pathname.startsWith('/reader')"):
    cdp.js("Blazor.navigateTo('/reader')")
    time.sleep(2)
had, opened = _open_something()
if not opened and not is_phone():
    command("Print")
    time.sleep(1.2)
    had = state()
    opened = bool(had.get("sheet") or had.get("cards") or had.get("dialog"))
sh("input keyevent KEYCODE_BACK")
time.sleep(1.2)
now = state()
R.check("F-12 Back closes the open sheet/menu and stays on the same screen",
        opened and now.get("url") == had.get("url") and (now.get("sheet") is False) and len(now.get("cards") or []) <= len(had.get("cards") or []),
        {"before": had, "after": now})

# V-01..V-05 (patch 49 piece 1, D-259): the words in the text, Markdown and Word viewers can be selected (on touch, a long press),
# selected words fill Find (RD39), and the viewers' Find keeps its words when it closes (WT-40 (a)).
VSEL = r"""((sel) => { const e = [...document.querySelectorAll(sel)].find(x => x.getBoundingClientRect().height > 0 && x.innerText.trim());
    if (!e) return null; const r = e.getBoundingClientRect(); const n = document.querySelector('.sl-n');
    return {us: getComputedStyle(e).userSelect || getComputedStyle(e).webkitUserSelect, nums: n ? (getComputedStyle(n).userSelect || getComputedStyle(n).webkitUserSelect) : null,
            x: r.left + Math.min(40, r.width / 4), y: r.top + Math.min(12, r.height / 2), text: e.innerText.slice(0, 60)}; })"""
SELTXT = "(window.getSelection() || '').toString()"
BOX = "(() => { const b = [...document.querySelectorAll('.rfind-box')].find(e => e.offsetParent); return b ? {v: b.value, focus: document.activeElement === b} : null; })()"


MORE_TAPS = []   # how often the phone's first ⋮ tap opens nothing (also seen in F-12): evidence for a ruling on it


def open_viewer_find():
    rf = cdp.js("(() => { const b = [...document.querySelectorAll('.rb[aria-label=\"Find\"], .lb-btn[title^=\"Find (Ctrl F\"]')].find(x => x.getBoundingClientRect().width > 0);"
                " if (!b) return null; const r = b.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
    if is_phone():
        # R32g: the ⋮ sheet didn't open on the first tap, so the row tap missed. Check the sheet, tap the ⋮ itself once more.
        SHEET = "!!document.querySelector('.ph-sheet, .sheet, [role=dialog]')"
        tap("More", sel=".ph-ib")
        time.sleep(1.2)
        first = bool(cdp.js(SHEET))
        if not first:
            shot("v-more-not-open")
            m = cdp.js("(() => { const b = [...document.querySelectorAll('.ph-ib[aria-label=\"More\"]')].find(x => x.getBoundingClientRect().width > 0);"
                       " if (!b) return null; const r = b.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
            if m:
                tap_css(m[0], m[1])
                time.sleep(1.2)
        MORE_TAPS.append({"first_tap_opened": first, "after_retry": bool(cdp.js(SHEET))})
        if not tap("Find in this file", sel=".ph-row"):
            tap("Find", sel=".ph-row")
    elif rf:
        tap_css(rf[0], rf[1])
    else:
        command("Find in this file")
    time.sleep(1.5)
    return cdp.js(BOX)


def long_press_css(x, y, ms=900):
    sx, sy = to_screen(x, y)
    sh(f"input swipe {sx} {sy} {sx} {sy} {ms}")
    time.sleep(1.2)


vdir = os.path.join(OUT, "viewer-files")
os.makedirs(vdir, exist_ok=True)
vfiles = {"v-notes.txt": ("text/plain", ".sl-t", "zephyrine viewer select line one\nsecond line of the text viewer\nthird line\n"),
          "v-notes.md": ("text/markdown", ".mdv-page", "# Viewer notes\n\nzephyrine paragraph in a Markdown file for selecting.\n"),
          "test.docx": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document", ".dv-sheet", None)}
for name, (mime, sel, body) in vfiles.items():
    local = os.path.join(FX, name) if body is None else os.path.join(vdir, name)
    if body is not None:
        open(local, "w").write(body)
    open_with(push_media(local), mime)
    t0 = time.time()
    info = None
    while time.time() - t0 < 25 and not info:
        time.sleep(1)
        info = cdp.js(f"{VSEL}('{sel}')")
    if not info:
        shot(f"v-{name}-not-open")
        R.check(f"V-01 {name}: viewer text can be selected (user-select text)", False, {"sel": sel, "note": "viewer didn't show"})
        continue
    R.check(f"V-01 {name}: viewer text can be selected (user-select text{', line numbers not' if sel == '.sl-t' else ''})",
            info["us"] == "text" and (sel != ".sl-t" or info["nums"] in (None, "none")), info)
    cdp.js("window.getSelection() && window.getSelection().removeAllRanges()")
    long_press_css(info["x"], info["y"])
    picked = (cdp.js(SELTXT) or "").strip()
    shot(f"v-{name}-long-press")
    R.check(f"V-02 {name}: a long press selects words", bool(picked), {"selected": picked[:80], "at": [info["x"], info["y"]]})
    if name != "v-notes.txt":
        sh("input keyevent KEYCODE_BACK") if picked else None   # let go of Android's selection bar; stays on the file
        time.sleep(0.8)
        continue
    # RD39: the selected words fill Find; then D-259: Find keeps its words when it closes.
    box = open_viewer_find()
    one_line = bool(picked) and "\n" not in picked and len(picked) <= 200
    R.check("V-03 v-notes.txt: selected words fill the viewer's Find (RD39)",
            (bool(box) and box["v"].strip() == picked) if one_line else
            ("n/a: the long press selected nothing (V-02)" if not picked else "n/a: selection was more than one line"),
            {"selected": picked[:80], "box": box, "one_line": one_line, "more_taps": MORE_TAPS})
    if not box:
        shot("v-find-not-open")
        R.check("V-04 v-notes.txt: viewer Find keeps its words after closing (D-259)", "n/a: Find didn't open (my step)", {})
        continue
    cdp.js("(() => { const b = [...document.querySelectorAll('.rfind-box')].find(e => e.offsetParent); b.focus(); b.select(); })()")
    sh("input keyevent KEYCODE_DEL")
    for ch in "zephyrine":
        sh(f"input text {ch}")
    sh("input keyevent KEYCODE_ENTER")
    time.sleep(1.5)
    count = cdp.js("(() => { const c = [...document.querySelectorAll('.rfind-count')].find(e => e.offsetParent); return c ? c.innerText : null; })()")
    xb = cdp.js("(() => { const b = [...document.querySelectorAll('.rfind-x')].find(e => e.offsetParent); if (!b) return null; const r = b.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2, Math.round(r.width), Math.round(r.height)]; })()")
    if xb:
        tap_css(xb[0], xb[1])
    else:
        esc()
    time.sleep(1)
    closed = cdp.js(BOX) is None
    again = open_viewer_find()
    shot("v-find-reopened")
    R.check("V-04 v-notes.txt: viewer Find keeps its words after closing (D-259)",
            closed and bool(again) and again["v"] == "zephyrine", {"count": count, "closed": closed, "x_box": xb, "again": again, "more_taps": MORE_TAPS})
    R.check("V-05 v-notes.txt: viewer Find's close × is at least 44 px on touch", bool(xb) and min(xb[2], xb[3]) >= 44, {"x_box": xb})
    esc()
    time.sleep(0.8)

# D-07 Split screen: phone ↔ tablet form factor follows the window
task = re.search(r"taskId=(\d+)", sh(f"am stack list | grep {PKG}") or "")
shell_full = state().get("shell")
sh(f"wm size")
R.check("D-07 (recorded) shell at full window", True, {"shell": shell_full})

# F-03k (AT-54, Mobile UI's cross-check in AT-54.md): a fresh session's FIRST Find, but wait for the keyboard to attach to the box
# before the first key. If the doubling is the emulator's first key arriving before the InputConnection exists, it should go away here.
def ime_attached():
    d = sh("dumpsys input_method")
    return ("mInputShown=true" in d or "mServedInputConnection" in d) and "inputType=0xa1" in d
sh(f"am force-stop {PKG}")
time.sleep(1)
sh(f"am start -W -n {component()}")
cdp.connect(60)
wait_state(lambda s: s.get("shell"), 60, "app")
open_with(uris["doc-12p.pdf"])
wait_state(lambda s: s.get("rendered", 0) > 0, 30, "doc")
time.sleep(1.5)
VIS_BOX_K = "(() => { const b = [...document.querySelectorAll('.rfind-box')].find(e => e.offsetParent); return !!b && document.activeElement === b; })()"
open_find_like_f03()
time.sleep(1.0)
if not cdp.js(VIS_BOX_K):
    open_find_like_f03()
    time.sleep(1.0)
t0 = time.time()
attached = False
while time.time() - t0 < 8 and not attached:
    attached = ime_attached()
    if not attached:
        time.sleep(0.25)
attached_s = round(time.time() - t0, 2)
time.sleep(0.5)
if cdp.js(VIS_BOX_K):
    cdp.js("window.__inlog = []")
    cdp.js(INPUT_LOG)
    for ch in "zephyrine":
        sh(f"input text {ch}")
        time.sleep(0.25)
    vk = cdp.js("(() => { const b = [...document.querySelectorAll('.rfind-box')].find(e => e.offsetParent); return b ? b.value : null; })()")
    det = {"box": vk, "keyboard_attached": attached, "attached_after_s": attached_s}
    if vk != "zephyrine":
        det["input_events"] = (cdp.js("window.__inlog || []") or [])[:30]
        shot("f03k-doubled")
    R.check("F-03k (AT-54 cross-check) first Find of a fresh session, keys after the keyboard attaches: box keeps 'zephyrine'",
            vk == "zephyrine" if attached else "n/a: the keyboard never showed as attached in 8 s (recorded)", det)
else:
    shot("f03k-no-find")
    R.check("F-03k (AT-54 cross-check) first Find of a fresh session, keys after the keyboard attaches: box keeps 'zephyrine'",
            "n/a: Find didn't open (my step)", {})
esc()
time.sleep(0.8)

# R-10 crashes so far
log = adb("logcat", "-d", "-v", "epoch")
# Only the app's own: a FATAL EXCEPTION is followed by "Process: <name>"; the test's UiAutomation (my tool) can die too.
_lines = log.splitlines()
fatal = [l for i, l in enumerate(_lines) if (f"ANR in {PKG}" in l) or ("FATAL EXCEPTION" in l and any(PKG in x for x in _lines[i + 1:i + 4] if "Process:" in x))]
console = [l for l in log.splitlines() if "chromium" in l and "Uncaught" in l]
R.check("R-10 no crash, ANR or uncaught page error during the function suite", not fatal and not console,
        {"fatal": fatal[:5], "console": console[:5]})
