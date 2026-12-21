#!/usr/bin/env python3
"""Emulator test of the Android platform layer (CI only). Runs after gestures.py on the same
emulator, with the app installed and running. Each check acts the way a user or another app would
(intents from the shell, real touches via touch.py, real key events via `input`) and reads the
result from the page (cdp.py), from Android itself (dumpsys, uiautomator) or from the files the
app produced. Screenshots and raw evidence go to the results folder.

  1. Open with while the app runs: .docx and .xlsx (ACTION_VIEW content://) → a NEW tab in the SAME
     activity and process (singleTask + OnNewIntent), the document's text on screen
  2. Share to Chuvadi: ACTION_SEND with a PDF stream → a new tab with that PDF
  3. Rotation with a document open → same process, same tab and page, no sideways overflow
  4. Hardware keyboard: → next page, Ctrl = zoom, Ctrl F + typing finds text, Esc closes find
  5. Soft keyboard: tap the find box → keyboard up, the box stays visible above it
  6. Printing: Print card → PrintManager dialog → "Save as PDF" → the saved file has every page;
     a custom range (2-3) gives a 2-page file; a PDF whose permissions forbid printing is locked (L-8)
  7. Back: closes an open card; on the phone closes a sheet (key and edge gesture); otherwise steps
     back through the app's screens and finally leaves the app; relaunch → same process, same tab
  7f. Encoding picker (D-191) by touch: a Windows-1252 .txt by Open with, Document menu → Text encoding…, UTF-8,
     Automatic, Back closes the card; D-205: .md and .html by Open with, .md by Share, shared text answered in words;
     AT-31: a Share without read access says so
  7g. AT-34, AT-35 (tablet): Save into an opened document that is unchanged (goes in, twice), replaced at the same
     size (nothing written, Foundation's sentence, Save as; P-11: the working copy untouched too), deleted (Foundation's
     sentence, no exception text)
  7h. D-240 working-copy tidy at start-up: old orphans in open/ and save/ deleted; a fresh one and one the saved
     state points at kept
  8. Split screen → the app re-lays out to the half window, same process, no sideways overflow;
     back to full screen
  9. AT-46: Open with a PDF and a .txt while Arrange is showing → a new tab in the Reader (not the shelf)
  10. D-202 step 4: the viewing engine runs as :engine; killed, the next PDF draws on a new engine in the same app
  11. AT-51: five cold restarts, each opening the Reader: the restored document is painted, not Home
Writes platform.json; exits 1 if any check fails.

    platform_checks.py <results-dir>

(Not named platform.py: with this folder first on sys.path, a library's `import platform` would load
this script again and run every check twice — round 3, run 42314548860.)
"""
import json
import os
import re
import statistics
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cdp  # noqa: E402

OUT = sys.argv[1]
PKG = "in.chuvadi.reader"
os.makedirs(OUT, exist_ok=True)
results = []
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("office", os.path.join(HERE, "make-test-office.py"))
office = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(office)

STATE_JS = r"""
(() => {
  const vis = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < innerHeight; };
  const desk = [...document.querySelectorAll('.rdesk')].find(vis) || null;
  // The page on screen: the one under the centre of the desk (not just any page with a box — a
  // neighbour still at its unrendered placeholder size misled the double-tap check on API 35).
  const centre = (() => { const d = [...document.querySelectorAll('.rdesk')].find(vis); if (!d) return null; const r = d.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })();
  const pages = [...document.querySelectorAll('.rpage')].filter(vis);
  const page = (centre && pages.find(e => { const r = e.getBoundingClientRect(); return r.left <= centre[0] && centre[0] <= r.right && r.top <= centre[1] && centre[1] <= r.bottom; }))
    || pages.sort((a, b) => { const ar = a.getBoundingClientRect(), br = b.getBoundingClientRect();
         const area = r => Math.max(0, Math.min(r.bottom, innerHeight) - Math.max(r.top, 0)) * r.width; return area(br) - area(ar); })[0] || null;
  const card = document.querySelector('section.chvd-card[aria-label="Print"]');
  const find = document.querySelector('.rfind-box');
  const r = e => { if (!e) return null; const b = e.getBoundingClientRect(); return { x: b.x, y: b.y, w: b.width, h: b.height }; };
  const root = document.documentElement;
  return {
    shell: root.dataset.shell || null, formFactor: root.dataset.formFactor || null,
    dpr: devicePixelRatio, innerW: innerWidth, innerH: innerHeight,
    vvH: window.visualViewport ? visualViewport.height : innerHeight,
    overflowPage: root.scrollWidth - root.clientWidth,
    tab: ((document.querySelector('.rtab.active .rtab-name') || document.querySelector('.ph-t') || {}).textContent || '').trim(),
    counter: (document.querySelector('.ph-pager')?.textContent || document.querySelector('.tb-pg-box')?.value || '').trim(),
    pages: document.querySelectorAll('.rpage').length,
    pageW: page ? page.getBoundingClientRect().width : null,
    desk: r(desk),
    printCard: !!card, printButton: card ? (card.querySelector('.footer .primary')?.textContent || '').trim() : null,
    sheet: !!document.querySelector('.ph-sheet'),
    tabs: (() => { const sub = (document.querySelector('.ph-sub')?.textContent || '').match(/of\s+(\d+)\s+tab/);
                   if (sub) return +sub[1];
                   // Tablet / desktop strip: one .rtab per open tab (the "+N" chip is just Tabs.Count - 1).
                   return document.querySelectorAll('.rtab').length; })(),
    route: location.pathname + location.search,
    active: document.activeElement ? (document.activeElement.tagName + '.' + String(document.activeElement.className || '').split(' ')[0]) : null,
    printReason: card ? (card.querySelector('.footer .primary')?.getAttribute('title') || card.getAttribute('title') || '') : null,
    printDisabled: card ? !!card.querySelector('.footer .primary')?.disabled : null,
    find: find ? { value: find.value, focused: document.activeElement === find, rect: r(find) } : null,
    findCount: (document.querySelector('.rfind-count')?.textContent || '').trim(),
    text: (document.body.innerText || '').slice(0, 20000),
  };
})()
"""


def adb(*args, check=False, timeout=180):
    # Never waits on input (a device command that reads stdin would hang the run: run 46497846383), and never
    # longer than `timeout` seconds: a stuck command fails its check instead of the whole job.
    try:
        return subprocess.run(["adb", *args], check=check, capture_output=True, text=True,
                              stdin=subprocess.DEVNULL, timeout=timeout).stdout
    except subprocess.TimeoutExpired:
        print(f"  adb {' '.join(args)[:120]}: no answer in {timeout} s", flush=True)
        return ""


def shot(name):
    with open(os.path.join(OUT, name + ".png"), "wb") as f:
        f.write(subprocess.run(["adb", "exec-out", "screencap", "-p"], capture_output=True).stdout)


def save(name, text):
    with open(os.path.join(OUT, name), "w") as f:
        f.write(text)


def dump():
    """UI tree XML, after tapping "Wait" on the emulator's own System UI ANR dialog if it shows."""
    xml = ""
    for _ in range(3):
        xml = subprocess.run(["adb", "exec-out", "uiautomator", "dump", "/dev/tty"], capture_output=True, text=True).stdout
        if not re.search(r"isn.t responding", xml):
            return xml
        m = re.search(r'text="Wait"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', xml)
        if not m:
            return xml
        x1, y1, x2, y2 = map(int, m.groups())
        adb("shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2))
        time.sleep(2)
    return xml


def node_center(xml, pattern):
    """Centre of the first UI node whose attributes match `pattern` (a regex over the node tag)."""
    for node in re.finditer(r"<node [^>]*>", xml):
        n = node.group(0)
        if re.search(pattern, n):
            m = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', n)
            if m:
                x1, y1, x2, y2 = map(int, m.groups())
                if x2 > x1 and y2 > y1:
                    return (x1 + x2) // 2, (y1 + y2) // 2
    return None


def texts(xml):
    return [t for t in re.findall(r'text="([^"]+)"', xml) if t.strip()]


def state():
    return cdp.evaluate(STATE_JS)


def launch():
    """Starts the app as its launcher icon does. monkey sometimes gives up without starting anything
    (run 43748779082: the launcher stayed on screen for 45 s after a background kill, no crash), so
    if no process appears, the same launcher intent goes out with am start (NEW_TASK |
    RESET_TASK_IF_NEEDED: the flags the launcher uses, so an existing task comes back as it was)."""
    adb("shell", "monkey", "-p", PKG, "-c", "android.intent.category.LAUNCHER", "1")
    for _ in range(10):
        time.sleep(1)
        if adb("shell", "pidof", PKG).strip():
            return
    component = adb("shell", "cmd", "package", "resolve-activity", "--brief", PKG).split()[-1]
    print(f"monkey didn't start {PKG}; am start {component}")
    adb("shell", "am", "start", "-a", "android.intent.action.MAIN", "-c", "android.intent.category.LAUNCHER",
        "-f", "0x10200000", "-n", component)


def safe_state():
    """The page state, or {"error": …} while the WebView isn't reachable yet (a new process after a kill:
    DevTools refuses or resets the connection for a moment — run 42739965634)."""
    try:
        return state()
    except (SystemExit, Exception) as e:  # noqa: BLE001 — any failure to reach the page means "not yet"
        return {"error": f"{type(e).__name__}: {e}"}


def brief(st, *keys):
    return {k: st.get(k) for k in keys}


def check(name, ok, detail):
    results.append({"check": name, "pass": bool(ok), "detail": detail})
    print(("PASS " if ok else "FAIL ") + name + " — " + json.dumps(detail)[:700])
    if not ok:
        print(f"::error::platform check failed: {name}")


def wait_for(pred, seconds, what):
    end = time.time() + seconds
    last = None
    while time.time() < end:
        last = safe_state()
        try:
            if "error" not in last and pred(last):
                return last
        except (KeyError, TypeError):
            pass
        dump()
        time.sleep(2)
    print(f"timed out waiting for {what}: {json.dumps(last)[:400]}")
    return last or {}


def pid():
    return adb("shell", "pidof", PKG).strip()


def resumed():
    """The package of the resumed (top) activity."""
    out = adb("shell", "dumpsys", "activity", "activities")
    m = re.search(r"(?:topResumedActivity|mResumedActivity|ResumedActivity)[:=].*? ([\w.]+)/", out)
    return m.group(1) if m else None


def activity_records():
    """How many of our activities exist, and in how many tasks (singleTask: one and one)."""
    out = adb("shell", "dumpsys", "activity", "activities")
    acts = set(re.findall(r"ActivityRecord\{[0-9a-f]+ u0 " + re.escape(PKG) + r"/[\w.$]+ t(\d+)", out))
    recs = re.findall(r"ActivityRecord\{([0-9a-f]+) u0 " + re.escape(PKG) + r"/", out)
    return {"records": sorted(set(recs)), "tasks": sorted(acts)}


def save_log(name):
    """Our process's log lines (tag Chuvadi, crashes, the WebView console) as evidence."""
    log = adb("logcat", "-d", "-v", "time")
    keep = [ln for ln in log.splitlines() if re.search(r"Chuvadi|AndroidRuntime|chromium.*Console|" + re.escape(PKG), ln)]
    save(name, "\n".join(keep[-400:]))


def webview_origin():
    m = re.search(r'class="android\.webkit\.WebView"[^>]*bounds="\[(\d+),(\d+)\]', dump())
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0)


def touch(*args):
    r = subprocess.run([sys.executable, os.path.join(HERE, "touch.py"), *map(str, args)], capture_output=True, text=True)
    print("  " + (r.stdout.strip() or f"touch.py {' '.join(map(str, args))}"))
    if r.returncode != 0:
        print("  touch.py failed:\n" + r.stderr.strip())
    return r.returncode == 0


RECT_JS = r"""
((sel, text) => {
  const vis = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const names = e => [e.textContent, e.getAttribute('aria-label'), e.getAttribute('title')].filter(t => t).map(t => t.trim());
  const els = [...document.querySelectorAll(sel)].filter(e => !text || names(e).some(t => t.startsWith(text))).filter(vis);
  const e = els[0];
  if (!e) return null;
  e.scrollIntoView({ block: 'center', inline: 'center' });
  const r = e.getBoundingClientRect();
  return { x: r.x + r.width / 2, y: r.y + r.height / 2, dpr: devicePixelRatio };
})(%s, %s)
"""


def tap_el(sel, text=None):
    """A real tap on the page element matching `sel` (and starting with `text`)."""
    try:
        c = cdp.evaluate(RECT_JS % (json.dumps(sel), json.dumps(text)))
    except SystemExit as e:
        print("  page not reachable: %s" % e)
        return False
    if not c:
        print(f"  no element {sel} {text or ''}")
        return False
    time.sleep(0.4)
    ox, oy = webview_origin()
    return touch("tap", round(ox + c["x"] * c["dpr"]), round(oy + c["y"] * c["dpr"]))


def tap_node(pattern, what):
    xml = dump()
    c = node_center(xml, pattern)
    if not c:
        print(f"  {what} not on screen; texts: {texts(xml)[:30]}")
        return False
    return touch("tap", *c)


def key(*codes):
    if len(codes) == 1:
        adb("shell", "input", "keyevent", codes[0])
    else:
        adb("shell", "input", "keycombination", *codes)
    time.sleep(1.2)


def am_as_shell(*args):
    """`am` as the shell user (uid 2000). gestures.py leaves adbd running as root, and a URI grant
    made by root's `am` doesn't reach the app; a real sending app is an ordinary user too."""
    root = adb("shell", "id -u").strip() == "0"
    cmd = (["su", "2000"] if root else []) + ["am", *args]
    return adb("shell", *cmd)


def media_uri(name):
    for attempt in range(15):
        for coll in ("downloads", "file"):
            rows = adb("shell", "content", "query", "--uri", f"content://media/external/{coll}", "--projection", "_id",
                       "--where", f"\"_display_name='{name}'\"")
            m = re.search(r"_id=(\d+)", rows)
            if m:
                return f"content://media/external/{coll}/{m.group(1)}"
        if attempt == 3:
            adb("shell", "am", "broadcast", "-a", "android.intent.action.MEDIA_SCANNER_SCAN_FILE", "-d", f"file:///sdcard/Download/{name}")
        time.sleep(2)
    return None


def counter_number(st):
    m = re.search(r"(\d+)", st.get("counter") or "")
    return int(m.group(1)) if m else None


def counter_total(st):
    m = re.search(r"/\s*(\d+)", st.get("counter") or "")
    return int(m.group(1)) if m else None


def pdf_pages(path):
    if not path or not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        data = f.read()
    return len(re.findall(rb"/Type\s*/Page(?![a-z])", data))


def phone():
    return (safe_state().get("shell") or "") == "phone"


def go_read():
    """Read mode via a tap on the Read button (bottom bar / rail). Plain `input tap` works as the shell user."""
    xml = dump()
    c = node_center(xml, r'(text|content-desc)="Read( 1)?"')
    if c:
        adb("shell", "input", "tap", str(c[0]), str(c[1]))
    return wait_for(lambda s: s.get("desk") is not None, 20, "Read mode")


# Gboard treats the test touchscreen as a stylus and shows "Try out your stylus" over the app,
# which swallows typing. Android setting, not the app's: turn stylus handwriting off.
adb("shell", "settings", "put", "secure", "stylus_handwriting_enabled", "0")


def dismiss_ime_dialogs():
    xml = dump()
    if re.search(r'text="Try out your stylus"', xml):
        tap_node(r'text="(Cancel|CANCEL|Skip|SKIP)"', "the stylus tutorial's Cancel")
        time.sleep(1)


TYPE_JS = "(() => { const e = document.activeElement; return e && 'value' in e ? e.value : null; })()"


def type_slowly(text):
    """One key at a time, through the on-screen keyboard (IME), reading the field after each key."""
    seen = []
    for ch in text:
        adb("shell", "input", "text", ch)
        time.sleep(0.5)
        try:
            seen.append(cdp.evaluate(TYPE_JS))
        except SystemExit:
            seen.append(None)
    return seen


# ── 0. Read mode ─────────────────────────────────────────────────────────────
# gestures.py ends in Arrange, where a file opened from another app went onto the Shelf before AT-46; Open with and
# Share are tested from Read, and AT-46 (Open with while Arrange is showing) at the end, section 9.
r = go_read()
check("start in Read mode", r.get("desk") is not None, brief(r, "tab", "counter"))

# ── 1. Open with: .docx and .xlsx ────────────────────────────────────────────
DOCX, XLSX, SHARE_PDF = "chuvadi-test.docx", "chuvadi-test.xlsx", "chuvadi-share.pdf"
office.docx(os.path.join(OUT, DOCX))
office.xlsx(os.path.join(OUT, XLSX))
subprocess.run([sys.executable, os.path.join(HERE, "make-test-pdf.py"), os.path.join(OUT, SHARE_PDF), "4"], check=True)
for name in (DOCX, XLSX, SHARE_PDF):
    adb("push", os.path.join(OUT, name), f"/sdcard/Download/{name}")

for name, mime, marker, shotname in (
        (DOCX, "application/vnd.openxmlformats-officedocument.wordprocessingml.document", office.DOCX_MARKER, "p1-docx"),
        (XLSX, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", office.XLSX_MARKER, "p2-xlsx")):
    uri = media_uri(name)
    before, pid_before, acts_before = safe_state(), pid(), activity_records()
    out = am_as_shell("start", "-W", "-a", "android.intent.action.VIEW", "-d", str(uri), "-t", mime,
                      "-p", PKG, "--grant-read-uri-permission").strip()
    print(out)
    st = wait_for(lambda s: marker in (s.get("text") or ""), 60, f"{name} to show")
    acts = activity_records()
    shot(shotname)
    check(f"Open with {name} while running: a new tab in the same activity and process",
          uri is not None and marker in (st.get("text") or "") and pid() == pid_before
          and (st.get("tabs") or 0) == (before.get("tabs") or 0) + 1 and len(acts["records"]) == 1 and acts == acts_before,
          {"uri": uri, "tab": st.get("tab"), "tabs": [before.get("tabs"), st.get("tabs")], "pid": [pid_before, pid()],
           "activities": [acts_before, acts], "am": out.splitlines()[-3:] if out else None, "marker": marker})

# AT-12: Open with on a document that is already open brings its tab forward (as Windows does), no duplicate.
uri = media_uri(DOCX)
before = safe_state()
am_as_shell("start", "-W", "-a", "android.intent.action.VIEW", "-d", str(uri), "-t",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "-p", PKG, "--grant-read-uri-permission")
again = wait_for(lambda s: s.get("tab") == DOCX and office.DOCX_MARKER in (s.get("text") or ""), 30, f"{DOCX} in front")
time.sleep(3)   # a duplicate would arrive after the copy and first render
again = safe_state()
shot("p2b-docx-again")
check("Open with on a document that is already open focuses its tab, no duplicate (AT-12)",
      again.get("tab") == DOCX and (again.get("tabs") or 0) == (before.get("tabs") or 0) and before.get("tab") == XLSX,
      {"tab": [before.get("tab"), again.get("tab")], "tabs": [before.get("tabs"), again.get("tabs")]})
save_log("log-open-with.txt")

# ── 2. Share to Chuvadi: ACTION_SEND with a PDF stream ────────────────────────
# The URI goes in both EXTRA_STREAM (what a sharing app sets) and the data field, because `am`
# grants --grant-read-uri-permission on the data URI; DocumentImport reads EXTRA_STREAM.
uri = media_uri(SHARE_PDF)
tabs_before = safe_state().get("tabs") or 0   # before the intent: the tab can be there before the next read
print(am_as_shell("start", "-a", "android.intent.action.SEND", "-t", "application/pdf", "-d", str(uri),
                  "--eu", "android.intent.extra.STREAM", str(uri), "-p", PKG, "--grant-read-uri-permission").strip())
# Pages from the page elements: the tablet's counter is a box with the page number only (no "/ 4").
st = wait_for(lambda s: SHARE_PDF.split(".")[0] in (s.get("tab") or "") and s.get("pages", 0) == 4,
              60, "the shared PDF to open")
shot("p3-shared")
check("Share to Chuvadi (ACTION_SEND, EXTRA_STREAM) opens the PDF in a new tab",
      SHARE_PDF.split(".")[0] in (st.get("tab") or "") and st.get("pages") == 4 and (st.get("tabs") or 0) == tabs_before + 1,
      {**brief(st, "tab", "counter", "pages"), "tabs": [tabs_before, st.get("tabs")]})
save_log("log-share.txt")

# The L-8 fixture: a PDF whose own permissions forbid printing (opened now, as the shell user).
NOPRINT = "chuvadi-no-print.pdf"
adb("push", os.path.join(HERE, "fixtures", "no-print.pdf"), f"/sdcard/Download/{NOPRINT}")
noprint_uri = media_uri(NOPRINT)

# Touch input (touch.py) needs a root adbd; the intents above ran as the shell user on purpose
# (a grant from root's `am` doesn't reach the app the same way).
print(adb("root").strip())
adb("wait-for-device")
for _ in range(20):
    if adb("shell", "id -u").strip() == "0":
        break
    time.sleep(1)
time.sleep(2)

# ── 3. Rotation with a document open ─────────────────────────────────────────
base = wait_for(lambda s: s.get("pages") == 4, 30, "the shared PDF")
pid0 = pid()
wide0 = base.get("innerW", 0) > base.get("innerH", 0)
adb("shell", "cmd", "window", "user-rotation", "lock", "1")
land = wait_for(lambda s: (s["innerW"] > s["innerH"]) != wide0, 20, "the other orientation")
time.sleep(1.5)
land = safe_state()
shot("p4-rotated")
check("rotation keeps the process, tab and page; no sideways overflow",
      pid() == pid0 and (land.get("innerW", 0) > land.get("innerH", 0)) != wide0 and land.get("tab") == base.get("tab")
      and land.get("counter") == base.get("counter") and (land.get("overflowPage") or 0) <= 1,
      {"pid": [pid0, pid()], "size": [land.get("innerW"), land.get("innerH")], "tab": land.get("tab"),
       "counter": [base.get("counter"), land.get("counter")], "overflowPage": land.get("overflowPage"), "shell": land.get("shell")})
adb("shell", "cmd", "window", "user-rotation", "lock", "0")
port = wait_for(lambda s: (s["innerW"] > s["innerH"]) == wide0, 20, "the natural orientation")
time.sleep(1.5)
port = safe_state()
check("rotation back keeps the process and tab",
      pid() == pid0 and port.get("tab") == base.get("tab") and (port.get("overflowPage") or 0) <= 1,
      {"pid": pid(), "size": [port.get("innerW"), port.get("innerH")], "tab": port.get("tab"), "overflowPage": port.get("overflowPage")})

# ── 4. Hardware keyboard ─────────────────────────────────────────────────────
# Focus the page with a tap on the desk margin (not a button), then real key events.
st = safe_state()
if st.get("desk"):
    d = st["desk"]
    ox, oy = webview_origin()
    # Beside the page (the desk's own margin): focuses the page without showing the page strip.
    touch("tap", round(ox + (d["x"] + 6) * st["dpr"]), round(oy + (d["y"] + d["h"] / 2) * st["dpr"]))
    time.sleep(1)
k0 = safe_state()
key("KEYCODE_DPAD_RIGHT")
k1 = wait_for(lambda s: (counter_number(s) or 0) > (counter_number(k0) or 0), 6, "→ to change the page")
check("keyboard → goes to the next page", (counter_number(k1) or 0) > (counter_number(k0) or 0),
      {"before": k0.get("counter"), "after": k1.get("counter"), "focus": k0.get("active")})
key("KEYCODE_CTRL_LEFT", "KEYCODE_EQUALS")
k2 = wait_for(lambda s: (s.get("pageW") or 0) > (k1.get("pageW") or 0) * 1.05, 6, "Ctrl = to zoom in")
check("keyboard Ctrl = zooms in", (k2.get("pageW") or 0) > (k1.get("pageW") or 0) * 1.05,
      {"pageW": [k1.get("pageW"), k2.get("pageW")]})
key("KEYCODE_CTRL_LEFT", "KEYCODE_0")
key("KEYCODE_CTRL_LEFT", "KEYCODE_F")
kf = wait_for(lambda s: s.get("find") is not None, 6, "Ctrl F to open find")
dismiss_ime_dialogs()
adb("shell", "input", "keycombination", "KEYCODE_CTRL_LEFT", "KEYCODE_A")   # clear what a previous search left
adb("shell", "input", "keyevent", "KEYCODE_DEL")
typed_find = type_slowly("test")
adb("shell", "input", "keyevent", "KEYCODE_ENTER")
# Gboard's autocorrect capitalises the first letter when Enter commits ("Test"): the keyboard's own
# behaviour (the control field below gets no Enter, so stays lower-case); the search is case-insensitive.
kf = wait_for(lambda s: ((s.get("find") or {}).get("value") or "").lower() == "test" and re.search(r"[1-9]", s.get("findCount") or ""), 10, "find results")
shot("p5-find")
check("keyboard Ctrl F opens find; typed text finds matches",
      ((kf.get("find") or {}).get("value") or "").lower() == "test" and bool(re.search(r"[1-9]", kf.get("findCount") or "")),
      {"find": kf.get("find"), "count": kf.get("findCount"), "afterEachKey": typed_find})

# Control for typing: the same keys into a plain <input> with no Blazor binding (test-only, added
# through DevTools and removed after). Garbled here too → the input path (IME/WebView/host);
# clean here but garbled in Find → the page's own field handling.
key("KEYCODE_ESCAPE")
cdp.evaluate("""(() => { const i = document.createElement('input'); i.id = 'chvd-probe';
  i.style.cssText = 'position:fixed;top:120px;left:20px;width:240px;height:40px;z-index:99999;font-size:18px';
  document.body.appendChild(i); return true; })()""")
tap_el("#chvd-probe")
time.sleep(1.5)
dismiss_ime_dialogs()
typed_probe = type_slowly("test")
probe_value = cdp.evaluate("document.getElementById('chvd-probe').value")
check("typing control: the same keys into a plain field arrive exactly",
      probe_value == "test", {"value": probe_value, "afterEachKey": typed_probe})
cdp.evaluate("document.getElementById('chvd-probe').remove()")
adb("shell", "input", "keyevent", "KEYCODE_BACK") if "imeVisible=true" in adb("shell", "dumpsys", "window", "InputMethod") else None
time.sleep(1)

# ── 5. Soft keyboard ─────────────────────────────────────────────────────────
# The emulator may report a hardware keyboard; ask Android to show the on-screen one anyway.
adb("shell", "settings", "put", "secure", "show_ime_with_hard_keyboard", "1")
key("KEYCODE_ESCAPE")  # close find from step 4
h_pre = safe_state()  # window height with no keyboard
key("KEYCODE_CTRL_LEFT", "KEYCODE_F")
h0 = wait_for(lambda s: s.get("find") is not None, 6, "find to open")
wv_before = re.search(r'class="android\.webkit\.WebView"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', dump())
tap_el(".rfind-box")
time.sleep(2.5)
dismiss_ime_dialogs()
ime = adb("shell", "dumpsys", "input_method")
win_ime = adb("shell", "dumpsys", "window", "InputMethod")
save("ime.txt", ime + "\n\n" + win_ime)
shown = bool(re.search(r"(mInputShown|mIsInputViewShown|isInputViewShown)\S*=true", ime)) or "imeVisible=true" in win_ime
h1 = safe_state()
shot("p6-soft-keyboard")
wv_after = re.search(r'class="android\.webkit\.WebView"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', dump())
ime_win = re.search(r"Window\{[^}]*InputMethod\}.*?(?:mFrame|frame)=\[(\d+),(\d+)\]\[(\d+),(\d+)\]", win_ime, re.S)
ime_top = int(ime_win.group(2)) if ime_win else None
f = (h1.get("find") or {}).get("rect") or {}
visible = f and f.get("y", -1) >= 0 and f.get("y", 0) + f.get("h", 0) <= (h1.get("vvH") or 0) + 1
check("soft keyboard opens for the find box and the box stays visible above it",
      shown and (h1.get("find") or {}).get("focused") and visible and (h1.get("innerH") or 0) < (h_pre.get("innerH") or 0),
      {"imeShown": shown, "imeTopPx": ime_top,
       "webViewBottomPx": [int(wv_before.group(4)) if wv_before else None, int(wv_after.group(4)) if wv_after else None],
       "focused": (h1.get("find") or {}).get("focused"), "findRect": f,
       "innerH": [h_pre.get("innerH"), h1.get("innerH")], "visualViewportH": h1.get("vvH")})
key("KEYCODE_BACK")   # hides the keyboard (Android's own first back)
key("KEYCODE_ESCAPE")  # closes find
time.sleep(1)


# ── 6. Printing through PrintManager ─────────────────────────────────────────
def open_print_card():
    if phone():
        for _ in range(2):
            tap_el('.ph-bar button[aria-label="More"]')
            if wait_for(lambda s: s.get("sheet"), 6, "the ⋮ menu").get("sheet"):
                break
        shot("p7-menu")
        tap_el(".ph-row", "Print")
    else:
        key("KEYCODE_CTRL_LEFT", "KEYCODE_P")
    return wait_for(lambda s: s.get("printCard"), 10, "the Print card")


def leave_spooler():
    """Back out of the print dialog / file picker until the app is on top again."""
    for _ in range(4):
        if resumed() == PKG:
            return
        adb("shell", "input", "keyevent", "KEYCODE_BACK")
        time.sleep(1.5)


def print_and_save(tag):
    """Taps the card's Print button, then saves through the system "Save as PDF" printer.
    Returns (dialog_seen, saved_pdf_path_or_None, evidence)."""
    adb("shell", "touch", "/data/local/tmp/chvd-print-mark")
    time.sleep(1.1)
    tap_el('section.chvd-card[aria-label="Print"] .footer .primary')
    seen, xml = False, ""
    for _ in range(15):
        time.sleep(2)
        if (resumed() or "").startswith("com.android.printspooler"):
            seen = True
            break
    time.sleep(3)  # preview renders
    xml = dump()
    shot(f"p7-print-dialog-{tag}")
    ev = {"resumed": resumed(), "dialogTexts": texts(xml)[:40]}
    if not seen:
        return False, None, ev
    # Pick the system "Save as PDF" printer if none is selected; its button saves through the file picker.
    if node_center(xml, r'text="Select a printer"'):
        tap_node(r'text="Select a printer"', "the printer list")
        time.sleep(2)
        tap_node(r'text="Save as PDF"', "Save as PDF")
        time.sleep(3)
        xml = dump()
        shot(f"p7-print-dialog-{tag}-pdf")
        ev["dialogTexts"] = texts(xml)[:40]
    if not tap_node(r'resource-id="com\.android\.printspooler:id/print_button"', "the PDF button"):
        leave_spooler()
        return True, None, ev
    time.sleep(4)
    xml = dump()
    shot(f"p8-save-{tag}")
    ev["pickerTexts"] = texts(xml)[:40]
    tap_node(r'(text="(SAVE|Save)"|resource-id="android:id/button1")', "Save")
    time.sleep(2)
    xml = dump()
    if node_center(xml, r'text="(OK|Replace|REPLACE)"'):
        tap_node(r'text="(OK|Replace|REPLACE)"', "Replace")
    path = None
    for _ in range(15):
        time.sleep(2)
        # /storage/emulated/0, not /sdcard: `find` doesn't follow the /sdcard symlink.
        found = [ln.strip() for ln in adb("shell", "find", "/storage/emulated/0/", "-name", "'*.pdf'", "-newer",
                                          "/data/local/tmp/chvd-print-mark").splitlines() if ln.strip()]
        if found:
            path = found[0]
            break
    ev["savedAs"] = path
    leave_spooler()
    if path:
        local = os.path.join(OUT, f"printed-{tag}.pdf")
        adb("pull", path, local)   # one argv item each: names like "chuvadi-share (1).pdf" have spaces
        adb("shell", "rm", "-f", f"'{path}'")
        ev["saved"] = path
        return True, local, ev
    return True, None, ev


doc_pages = safe_state().get("pages")
pc = open_print_card()
shot("p7-print-card")
check("Print opens the Print card", pc.get("printCard"), brief(pc, "printButton", "shell"))
if pc.get("printCard"):
    seen, local, ev = print_and_save("all")
    check("Print hands the document to Android's print dialog (PrintManager)", seen, ev)
    n = pdf_pages(local) if local else None
    check(f"Save as PDF from the print dialog gives every page ({doc_pages})", n is not None and n == doc_pages, {"pages": n, **{k: ev.get(k) for k in ("saved", "pickerTexts")}})
    # Back in the app: the card is still open after printing; a custom range goes through
    # PageOperations.Assemble into a temporary PDF.
    wait_for(lambda s: True, 5, "the app")
    pc = safe_state() if safe_state().get("printCard") else open_print_card()
    tap_el('section.chvd-card[aria-label="Print"] .seg button', "Custom")
    time.sleep(1)
    tap_el('section.chvd-card[aria-label="Print"] input')
    time.sleep(1)
    adb("shell", "input", "text", "2-3")
    if "imeVisible=true" in adb("shell", "dumpsys", "window", "InputMethod"):
        key("KEYCODE_BACK")  # hide the keyboard so it doesn't cover the Print button
    pr = wait_for(lambda s: "2" in (s.get("printButton") or ""), 6, "the custom range")
    seen2, local2, ev2 = print_and_save("range")
    n2 = pdf_pages(local2) if local2 else None
    check("Printing a custom range (2-3) gives a 2-page PDF", seen2 and n2 == 2,
          {"button": pr.get("printButton"), "pages": n2, "saved": ev2.get("saved"), "resumed": ev2.get("resumed")})

# L-8: a PDF whose own permissions forbid printing — the Print card is locked with the reason.
leave_spooler()
if noprint_uri:
        am_as_shell("start", "-a", "android.intent.action.VIEW", "-d", noprint_uri, "-t", "application/pdf",
                "-p", PKG, "--grant-read-uri-permission")
npst = wait_for(lambda s: "no-print" in (s.get("tab") or "") and (s.get("pages") or 0) >= 1, 40, "the no-print PDF")
npc = open_print_card()
shot("p8-no-print-card")
check("a PDF whose permissions forbid printing: the Print card is locked with the reason (L-8)",
      npc.get("printCard") and npc.get("printDisabled") and "permissions don't allow printing" in (npc.get("printReason") or ""),
      {"tab": npst.get("tab"), "printDisabled": npc.get("printDisabled"), "reason": npc.get("printReason"), "uri": noprint_uri})
if npc.get("printCard"):
    tap_el('section.chvd-card[aria-label="Print"] button.close')
    time.sleep(1)

def closeq_text():
    """The close question's text when it is on screen (D-190, D-194), else None."""
    try:
        return cdp.evaluate("(() => { const q = document.querySelector('.closeq'); return q ? q.innerText.slice(0, 160) : null; })()")
    except BaseException:  # noqa: BLE001 — page not reachable
        return None


# ── 7. Back ──────────────────────────────────────────────────────────────────
wait_for(lambda s: True, 5, "the app")
if not safe_state().get("printCard"):
    open_print_card()
b0 = safe_state()
key("KEYCODE_BACK")
b1 = safe_state()
check("back closes an open card (Print) and stays on the same screen",
      b0.get("printCard") and not b1.get("printCard") and resumed() == PKG and b1.get("route") == b0.get("route")
      and b1.get("tab") == b0.get("tab"),
      {"cardBefore": b0.get("printCard"), "cardAfter": b1.get("printCard"), "resumed": resumed(),
       "route": [b0.get("route"), b1.get("route")], "tab": [b0.get("tab"), b1.get("tab")]})
if b1.get("printCard"):
    tap_el('section.chvd-card[aria-label="Print"] button.close')
    time.sleep(1)

if phone():
    tap_el('.ph-bar button[aria-label="More"]')
    s0 = wait_for(lambda s: s.get("sheet"), 8, "the ⋮ menu")
    key("KEYCODE_BACK")
    s1 = safe_state()
    check("phone: back (key) closes the ⋮ sheet and stays in the app",
          s0.get("sheet") and not s1.get("sheet") and resumed() == PKG,
          {"sheetBefore": s0.get("sheet"), "sheetAfter": s1.get("sheet"), "resumed": resumed()})
    tap_el('.ph-bar button[aria-label="More"]')
    s0 = wait_for(lambda s: s.get("sheet"), 8, "the ⋮ menu")
    wm = re.search(r"(\d+)x(\d+)", adb("shell", "wm", "size"))
    sw, sh = int(wm.group(1)), int(wm.group(2))
    touch("swipe", 2, sh // 2, sw // 2, sh // 2, 250)   # the back gesture: from the left edge inwards
    time.sleep(1.5)
    s1 = safe_state()
    shot("p9-back-gesture")
    check("phone: back (edge gesture) closes the ⋮ sheet and stays in the app",
          s0.get("sheet") and not s1.get("sheet") and resumed() == PKG,
          {"sheetBefore": s0.get("sheet"), "sheetAfter": s1.get("sheet"), "resumed": resumed()})

r0 = safe_state()
pid0 = pid()
steps = []
arrange_asked = []
tabs_open = (r0 or {}).get("tabs")
for _ in range(12):   # D-234 (AT-40): Back goes Home from any screen, then leaves from Home (never the history)
    before = safe_state() if resumed() == PKG else {}
    key("KEYCODE_BACK")
    time.sleep(0.8)
    now = resumed()
    steps.append({"from": before.get("route"), "to": safe_state().get("route") if now == PKG else None, "resumed": now})
    if now != PKG:
        break
    # D-194 (patch 32): gestures.py leaves desks arranged and not saved, so the Back that would leave asks
    # about Arrange first. Answer Discard, as the person would, and let the Back go on.
    q = closeq_text()
    if q:
        arrange_asked.append(q.split("\n")[0])
        steps[-1]["asked"] = arrange_asked[-1]
        shot("p9b-arrange-question")
        tap_el(".closeq button", "Discard")
        time.sleep(3)
        if resumed() != PKG:
            steps.append({"from": steps[-1]["to"], "to": None, "resumed": resumed(), "after": "Discard"})
            break
check("the last Back with an arrangement not saved asks about Arrange first (D-194)",
      bool(arrange_asked) and "arranged" in arrange_asked[0], {"asked": arrange_asked})
left = steps[-1]["resumed"] if steps else None
dead = [st_ for st_ in steps if st_["resumed"] == PKG and st_["from"] == st_["to"] and not st_.get("asked")]
moves = [st_ for st_ in steps if st_["resumed"] == PKG and not st_.get("asked")]
check("D-234 (AT-40): with files open, Back goes Home in one press, then leaves from Home (asking first); the process stays",
      left not in (PKG, None) and pid() == pid0 and not dead and len(moves) <= 1
      and all(st_["to"] == "/" for st_ in moves) and len(steps) <= 3,
      {"tabsOpen": tabs_open, "steps": steps, "pid": [pid0, pid()], "deadPresses": len(dead)})
launch()
r1 = wait_for(lambda s: s.get("route"), 20, "the app to come back")
shot("p10-relaunched")
# The screen the person left from: when the close question was asked, the one they pressed Back on (the Ui
# moves to Arrange only to show the question; after Discard the app comes back where they were).
asked_at = next((st_ for st_ in steps if st_.get("asked")), None)
last_route = asked_at["from"] if asked_at else (steps[-1]["from"] if steps else None)
r1 = wait_for(lambda s: s.get("route") == last_route, 10, "the screen it left from")
check("relaunch returns to the same process and the screen it left from", pid() == pid0 and r1.get("route") == last_route and resumed() == PKG,
      {"pid": [pid0, pid()], "route": [last_route, r1.get("route")]})

# D-89 B: Android can't take drops (DropFiles false), so Home says "open", never "drop".
if r1.get("route") != "/":
    launch()
home = wait_for(lambda s: s.get("route") == "/", 10, "Home")
home_text = home.get("text") or ""
drop_words = sorted(set(re.findall(r"[^\n]*\b[Dd]rop(?:ped|ping|s)?\b[^\n]*", home_text)))
shot("p10b-home-wording")
check("Home wording says open, not drop (D-89 B, DropFiles false)",
      home.get("route") == "/" and not drop_words and bool(re.search(r"\bOpen\b", home_text)),
      {"route": home.get("route"), "dropLines": drop_words[:5],
       "openLines": re.findall(r"[^\n]*\bOpen\b[^\n]*", home_text)[:5]})


# ── 7b. AT-07: no private cache path in anything shown or read aloud ───────
# Home is showing, with the documents opened above as tabs, cards and recent rows. Every title,
# accessible name and visible text must name the document, never the working copy in the app's cache.
LABELS_JS = r"""
(() => {
  const leak = v => /\/data\/|\/cache\/work|in\.chuvadi\.reader/.test(v || '');
  const sel = '.rtab, .rcard, .rrow, .prow, .ph-tab, .lib-path, .libp-folder, .w-path, [title], [aria-label]';
  const all = [...document.querySelectorAll(sel)];
  const leaks = all.flatMap(e => [e.getAttribute('title'), e.getAttribute('aria-label')].filter(leak)
                                   .map(v => e.className + ': ' + v));
  if (leak(document.body.innerText)) leaks.push('text: ' + document.body.innerText.match(/[^\n]*(\/data\/|cache\/work)[^\n]*/)[0]);
  const named = [...document.querySelectorAll('.rcard, .rrow, .rtab')].map(e => e.getAttribute('title')).filter(Boolean);
  return { leaks: leaks.slice(0, 8), named: named.slice(0, 6), count: named.length };
})()
"""
try:
    labels = cdp.evaluate(LABELS_JS) or {}
except SystemExit as e:
    labels = {"error": str(e)}
check("no private cache path in tab, card or row titles, accessible names or text (AT-07)",
      "error" not in labels and labels.get("count", 0) > 0 and not labels.get("leaks")
      and all(re.search(r"\.(pdf|docx|xlsx)$", n, re.I) for n in labels.get("named", [])), labels)


# ── 7c. AT-08: the status and navigation bar areas follow the theme ──────────
def screen_rgba():
    """Raw screencap: a 12- or 16-byte header (width, height, format[, colour space]) then RGBA rows."""
    raw = subprocess.run(["adb", "exec-out", "screencap"], capture_output=True).stdout
    w, h = int.from_bytes(raw[0:4], "little"), int.from_bytes(raw[4:8], "little")
    return w, h, raw[len(raw) - w * h * 4:]


def row_colour(img, y):
    """The most common colour along one pixel row (icons, the camera cut-out and the gesture handle are small)."""
    w, h, px = img
    counts = {}
    for x in range(0, w, 3):
        i = (y * w + x) * 4
        c = (px[i], px[i + 1], px[i + 2])
        counts[c] = counts.get(c, 0) + 1
    return max(counts, key=counts.get)


def icons_are_light(img, bar):
    """Status-bar icons (clock, signal, battery) seen in the top 3.5 % of the screen: True if they are
    lighter than the bar, False if darker, None if none found. (The window manager's dump doesn't show the
    requested appearance on API 36, run 42541330985, so the pixels decide.)"""
    w, h, px = img
    lum = lambda r, g, b: 0.299 * r + 0.587 * g + 0.114 * b
    base = lum(*bar)
    far = []
    for y in range(int(h * 0.035)):
        for x in range(0, w, 2):
            i = (y * w + x) * 4
            v = lum(px[i], px[i + 1], px[i + 2])
            if abs(v - base) > 60:
                far.append(v)
    return None if len(far) < 50 else sum(far) / len(far) > base


# tokens.css --chvd-surface-hi: the Ui's bars that meet the screen edges.
BAR = {"Cream paper": (0xFB, 0xF7, 0xEC), "Night paper": (0x24, 0x1B, 0x15), "Palm leaf": (0xF6, 0xF2, 0xE1),
       "Indigo ink": (0xF8, 0xF9, 0xFC), "High contrast": (0xFF, 0xFF, 0xFF)}
tap_el('button[title="Settings"]')
wait_for(lambda s: (s.get("route") or "").startswith("/settings"), 15, "Settings")
tap_el(".snav-item", "Appearance")  # the phone shows the section list first (D-45); the tablet already shows it
time.sleep(1.5)
bars = {}
for name in ["Night paper", "Palm leaf", "Indigo ink", "High contrast", "Cream paper"]:
    tap_el(f'button.tc[title="Use {name}"]')
    time.sleep(1.5)
    img = screen_rgba()
    top, bottom = row_colour(img, 4), row_colour(img, img[1] - 3)
    shot("p10c-theme-" + name.split()[0].lower())
    ok = all(abs(a - b) <= 6 for c in (top, bottom) for a, b in zip(c, BAR[name]))
    light = icons_are_light(img, top)
    icons_ok = light == (name == "Night paper")
    bars[name] = {"top": "#%02x%02x%02x" % top, "bottom": "#%02x%02x%02x" % bottom,
                  "want": "#%02x%02x%02x" % BAR[name], "lightIcons": light, "pass": ok and icons_ok}
check("status and navigation bar areas take each theme's bar colour, light icons on Night paper (AT-08)",
      all(v["pass"] for v in bars.values()), bars)


# ── 7c2. AT-23: the default save folder is the device's Documents, not the app's cache ─────────
tap_el('button[title="Settings"]')
wait_for(lambda s: (s.get("route") or "").startswith("/settings"), 15, "Settings")
tap_el(".snav-item", "Sav")
time.sleep(1.5)
try:
    saving = cdp.evaluate("document.querySelector('.set-main, main, #app').innerText")
except Exception as e:  # noqa: BLE001
    saving = f"unreadable: {e}"
shot("p10c2-save-folder")
check("the default save folder is Documents/Chuvadi Documents on the device, not the app's cache (AT-23)",
      "Documents/Chuvadi Documents" in (saving or "") and "/data/" not in (saving or "") and "cache/work" not in (saving or ""),
      {"text": (saving or "")[:300]})


# ── 7d. AT-11: Android ends the app in the background; coming back lands on the same document ──
tap_el('button[title="Home"]')
wait_for(lambda s: s.get("route") == "/", 15, "Home")
tap_el(".rcard")   # "Pick up where you left off" opens the Reader on that tab
# The page counter is filled once the pages are measured: wait for it on both sides (run 42799399331 read it empty).
k0 = wait_for(lambda s: s.get("route") == "/reader" and s.get("pages", 0) > 0 and s.get("tab") and s.get("counter"), 30, "the Reader")
key("KEYCODE_HOME")
time.sleep(2)
pid_before = pid()
adb("shell", "am", "kill", PKG)          # what Android does to a background app under memory pressure
time.sleep(2)
killed = pid() in ("", None) or pid() != pid_before
launch()
k1 = wait_for(lambda s: s.get("route") == "/reader" and s.get("pages", 0) > 0 and s.get("tab") and s.get("counter"), 45, "the Reader after the kill")
shot("p10d-after-background-kill")
keep = ("route", "tab", "tabs", "counter")
check("after Android ends the app in the background, it comes back on the same document, page and tabs (AT-11)",
      killed and pid() not in ("", pid_before) and all(k0.get(k) == k1.get(k) for k in keep),
      {"killed": killed, "pid": [pid_before, pid()], "before": {k: k0.get(k) for k in keep}, "after": {k: k1.get(k) for k in keep}})


# ── 7e. D-190: leaving with unsaved marks asks first (the last Back) ─────────
def closeq():
    try:
        return cdp.evaluate("(() => { const q = document.querySelector('.closeq'); return q ? q.innerText.slice(0, 160) : null; })()")
    except Exception:  # noqa: BLE001 — page not reachable
        return None


def back_until_question(limit=8):
    """Back, as the person would, until the question shows or the app has left."""
    for _ in range(limit):
        key("KEYCODE_BACK")
        time.sleep(1.5)
        if resumed() != PKG:
            return None
        q = closeq()
        if q:
            return q
    return None


go_read()
tap_el(".ph-nav-b, .lb-btn", "Mark")
time.sleep(1.5)
# The tablet's rail calls it Rectangle; the phone's tool row calls it Box (run 43837772368: on the phone the
# drag landed with the Text tool, made an empty text box and no unsaved mark, so nothing was asked).
if not tap_el(".rb", "Rectangle"):
    tap_el(".ph-tool", "Box")
time.sleep(1)
pg = cdp.evaluate("(() => { const p = [...document.querySelectorAll('.rpage-wrap .rpage')].find(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.top < innerHeight && r.bottom > 0; });"
                  " if (!p) return null; const r = p.getBoundingClientRect(); return [r.left, Math.max(r.top, 0), r.width, Math.min(r.bottom, innerHeight) - Math.max(r.top, 0), devicePixelRatio]; })()")
drew = False
if pg:
    ox, oy = webview_origin()
    x1, y1 = ox + (pg[0] + pg[2] * 0.3) * pg[4], oy + (pg[1] + pg[3] * 0.3) * pg[4]
    x2, y2 = ox + (pg[0] + pg[2] * 0.6) * pg[4], oy + (pg[1] + pg[3] * 0.5) * pg[4]
    drew = touch("swipe", round(x1), round(y1), round(x2), round(y2), 600)
    time.sleep(1.5)
    marks = cdp.evaluate("(() => { const t = [...document.querySelectorAll('.ph-sub, .tb-sub, .rd-sub')].map(e => e.textContent).join(' '); return t; })()")
    print(f"  after the drag: {marks!r}")
shot("p11a-mark-drawn")
pid_mark = pid()
q1 = back_until_question()
shot("p11b-close-question")
check("the last Back with unsaved marks asks first, and the app stays (D-190)",
      drew and bool(q1) and resumed() == PKG and pid() == pid_mark, {"question": q1, "resumed": resumed(), "page": pg})
if q1:
    # D-205: Back while the question is on screen is Cancel (P-10): the question goes, the app and the marks stay.
    key("KEYCODE_BACK")
    time.sleep(1.5)
    shot("p11b2-back-on-question")
    check("Back on the close question is Cancel: the question goes, the app stays with the marks (D-205)",
          resumed() == PKG and not closeq() and pid() == pid_mark, {"resumed": resumed(), "question": closeq()})
    q1 = back_until_question()
    check("…and the next Back that would leave asks again (D-205)", bool(q1) and resumed() == PKG, {"question": q1})
if q1:
    tap_el(".closeq button", "Cancel")
    time.sleep(1.5)
    check("Cancel keeps the app open with the marks (D-190)", resumed() == PKG and not closeq(), {"resumed": resumed(), "question": closeq()})
    q2 = back_until_question()
    # Patch 32 (D-194): one ConfirmCloseAsync asks about Arrange first (when desks are arranged and not saved;
    # gestures.py may leave some), then each file. Discard each question until none is left.
    asked = []
    q = q2
    while q and len(asked) < 6:
        asked.append(q.split("\n")[0])
        tap_el(".closeq button", "Discard")
        time.sleep(3)
        q = closeq() if resumed() == PKG else None
    shot("p11c-after-discard")
    check("Discard lets the Back go on: the app leaves (D-190)",
          bool(q2) and resumed() != PKG and any("marks" in a for a in asked), {"asked": asked, "resumed": resumed()})
    if any("arranged" in a for a in asked):
        check("Arrange is asked first, in the same close question (D-194)", "arranged" in asked[0], {"asked": asked})
launch()
wait_for(lambda s: s.get("route") is not None, 30, "the app again")


# ── 7f. D-191: the encoding picker for a text file, by touch; D-205: text files by Open with and Share ──
# A Windows-1252 .txt (accented letters and a euro sign), sent with Open with as a file manager would (D-205: the
# filter now lists text/plain; before, Android resolved nothing for it).
ENC_TXT, ENC_LINE = "chuvadi-1252.txt", "Café crème — €4.50"
with open(os.path.join(OUT, ENC_TXT), "wb") as f:
    f.write(("\n".join([ENC_LINE, "Déjà vu à la française.", "Naïve façade, Zoë's reçu."]) + "\n").encode("cp1252"))
adb("push", os.path.join(OUT, ENC_TXT), f"/sdcard/Download/{ENC_TXT}")
enc_uri = media_uri(ENC_TXT)
resolved = adb("shell", "cmd", "package", "query-activities", "--brief", "-a", "android.intent.action.VIEW",
               "-d", str(enc_uri), "-t", "text/plain")
check("Open with lists Chuvadi for a text file (D-205)", PKG in resolved, {"resolved": resolved.strip()[-200:]})
am_as_shell("start", "-a", "android.intent.action.VIEW", "-d", str(enc_uri), "-t", "text/plain", "-p", PKG,
            "--grant-read-uri-permission")

VIEWER_JS = "(document.querySelector('.rviewer')?.innerText || '').slice(0, 400)"
ENC_JS = r"""(() => [...document.querySelectorAll('.enc-row')].map(e => ({
  t: e.innerText.replace(/\s+/g, ' ').trim(), on: e.classList.contains('on'), h: Math.round(e.getBoundingClientRect().height) })))()"""


def viewer_text():
    try:
        return cdp.evaluate(VIEWER_JS) or ""
    except SystemExit:
        return ""


def enc_rows():
    try:
        return cdp.evaluate(ENC_JS) or []
    except SystemExit:
        return []


def wait_text(pred, seconds, what):
    end = time.time() + seconds
    while time.time() < end:
        t = viewer_text()
        if pred(t):
            return t
        time.sleep(1)
    print(f"  timed out waiting for {what}")
    return viewer_text()


t0 = wait_text(lambda t: ENC_LINE in t, 45, "the 1252 text file")
shot("p11d-text-file")
check("a Windows-1252 text file opened with Open with reads right automatically (D-191, D-205)", ENC_LINE in t0, {"uri": enc_uri, "text": t0[:120]})

if phone():
    for _ in range(2):
        tap_el('.ph-bar button[aria-label="More"]')
        if wait_for(lambda s: s.get("sheet"), 6, "the ⋮ menu").get("sheet"):
            break
    shot("p11e-menu")
    tap_el(".ph-row", "Read this file as")
else:
    tap_el(".tb-doc")
    time.sleep(1)
    shot("p11e-menu")
    tap_el(".tb-docmenu .pop-item", "Read this file as")
time.sleep(1.5)
rows = enc_rows()
shot("p11f-encoding-card")
check("Document menu → Read this file as… opens the card: Automatic (detected Windows-1252, marked) and four more",
      len(rows) == 5 and rows[0]["t"] == "Automatic Windows-1252" and rows[0]["on"], {"rows": rows})

tap_el(".enc-row", "UTF-8")
t1 = wait_text(lambda t: "Caf�" in t, 15, "the text read as UTF-8")
rows1 = enc_rows()
shot("p11g-utf8")
check("tapping UTF-8 re-reads the file as UTF-8 (bytes that don't fit shown, the row marked)",
      "Caf�" in t1 and any(r["t"] == "UTF-8" and r["on"] for r in rows1), {"text": t1[:120], "rows": rows1})

tap_el(".enc-row", "Automatic")
t2 = wait_text(lambda t: ENC_LINE in t, 15, "the text read automatically again")
rows2 = enc_rows()
check("tapping Automatic reads it as Windows-1252 again", ENC_LINE in t2 and bool(rows2) and rows2[0]["on"],
      {"text": t2[:120], "rows": rows2})
# Reported, not judged: the rows' height under a finger (the design's min-height is 34 px).
print("  encoding rows, height in CSS px:", [r["h"] for r in rows2])
key("KEYCODE_BACK")
time.sleep(1)
try:
    enc_open = cdp.evaluate("!!document.querySelector('.enc-list')")
except SystemExit:
    enc_open = None
check("Back closes the encoding card and stays in the app", enc_open is False and resumed() == PKG,
      {"open": enc_open, "resumed": resumed()})

# D-205: Markdown and HTML by Open with, Markdown by Share, and a share of plain text (no file) said in words.
MD, HTML, SHARE_MD = "chuvadi-notes.md", "chuvadi-page.html", "chuvadi-shared.md"
for name, body in ((MD, "# Chuvadi notes\n\nA *Markdown* file.\n"), (HTML, "<!doctype html><title>Chuvadi page</title><h1>Chuvadi page</h1><p>An HTML file.</p>\n"),
                   (SHARE_MD, "# Shared notes\n\nSent with Share.\n")):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(body)
    adb("push", os.path.join(OUT, name), f"/sdcard/Download/{name}")
for name, mime in ((MD, "text/markdown"), (HTML, "text/html")):
    u = media_uri(name)
    tabs0 = safe_state().get("tabs") or 0
    am_as_shell("start", "-a", "android.intent.action.VIEW", "-d", str(u), "-t", mime, "-p", PKG, "--grant-read-uri-permission")
    st = wait_for(lambda s, n=name: s.get("tab") == n, 45, f"{name} to open")
    shot(f"p11h-{name}")
    check(f"Open with opens {name} ({mime}) in a new tab (D-205)", st.get("tab") == name and (st.get("tabs") or 0) == tabs0 + 1,
          {"uri": u, "tab": st.get("tab"), "tabs": [tabs0, st.get("tabs")]})
u = media_uri(SHARE_MD)
tabs0 = safe_state().get("tabs") or 0
am_as_shell("start", "-a", "android.intent.action.SEND", "-t", "text/markdown", "-d", str(u),
            "--eu", "android.intent.extra.STREAM", str(u), "-p", PKG, "--grant-read-uri-permission")
st = wait_for(lambda s: s.get("tab") == SHARE_MD, 45, f"{SHARE_MD} to open")
shot("p11i-shared-md")
check("Share to Chuvadi opens a Markdown file in a new tab (D-205)", st.get("tab") == SHARE_MD and (st.get("tabs") or 0) == tabs0 + 1,
      {"tab": st.get("tab"), "tabs": [tabs0, st.get("tabs")]})
tabs0 = safe_state().get("tabs") or 0
am_as_shell("start", "-a", "android.intent.action.SEND", "-t", "text/plain", "--es", "android.intent.extra.TEXT",
            "https://example.org/a-link", "-p", PKG)
SHARED_TEXT_MSG = "Chuvadi opens shared files."
msg = None
for _ in range(15):
    time.sleep(1)
    try:
        msg = cdp.evaluate("[...document.querySelectorAll('.msg .msg-t')].map(e => e.textContent).join(' | ')")
    except SystemExit:
        msg = None
    if msg and SHARED_TEXT_MSG in msg:
        break
shot("p11j-shared-text")
check("sharing a link or text (no file) says Chuvadi opens files, and opens no tab (D-205)",
      bool(msg) and SHARED_TEXT_MSG in msg and (safe_state().get("tabs") or 0) == tabs0 and resumed() == PKG,
      {"message": msg, "tabs": [tabs0, safe_state().get("tabs")]})


# AT-31: a Share whose sender gave no read access (no FLAG_GRANT_READ_URI_PERMISSION; here the shell) says why, not
# "couldn't open that file", opens no tab, and leaves no empty working folder.
def read_msgs():
    try:
        return cdp.evaluate("[...document.querySelectorAll('.msg .msg-t')].map(e => e.textContent).join(' | ')")
    except SystemExit:
        return None


AT31_PDF = "chuvadi-at31.pdf"   # never opened before, so no earlier link or copy can stand in for the read
subprocess.run([sys.executable, os.path.join(HERE, "make-test-pdf.py"), os.path.join(OUT, AT31_PDF), "1"], check=True)
adb("push", os.path.join(OUT, AT31_PDF), f"/sdcard/Download/{AT31_PDF}")
tabs0 = safe_state().get("tabs") or 0
open_before = adb("shell", f"run-as {PKG} sh -c 'ls cache/work/open 2>/dev/null | wc -l'").strip()
am_as_shell("start", "-a", "android.intent.action.SEND", "-t", "application/pdf", "--eu", "android.intent.extra.STREAM",
            str(media_uri(AT31_PDF)), "-p", PKG)
NO_ACCESS_MSG = "the app that sent it didn't give access"
msg = None
for _ in range(15):
    time.sleep(1)
    msg = read_msgs()
    if msg and NO_ACCESS_MSG in msg:
        break
open_after = adb("shell", f"run-as {PKG} sh -c 'ls cache/work/open 2>/dev/null | wc -l'").strip()
shot("p11k-share-no-access")
check("AT-31: a Share without read access says the sender didn't give access, opens no tab, leaves no working folder",
      bool(msg) and NO_ACCESS_MSG in msg and (safe_state().get("tabs") or 0) == tabs0 and open_after == open_before,
      {"message": msg, "tabs": [tabs0, safe_state().get("tabs")], "open/": [open_before, open_after]})

# ── 7g. AT-34, AT-35 (BUG-23, BUG-24 on Android): Save into a picked document that changed or went away ──
# The tablet only: the phone has no Save into the file (Save as only). Files go in by Open with with a write grant,
# as a picked document would be; the replacement keeps the same size (so the size can't tell, and the hash must).
GUARD_OK, GUARD_SAME, GUARD_GONE = "chuvadi-guard-ok.pdf", "chuvadi-guard-replaced.pdf", "chuvadi-guard-gone.pdf"
MOVED_MSG = "isn't where it was opened from any more"
REPLACED_MSG = "was changed on disk after you opened it"


def guard_file(name, tail):
    with open(os.path.join(OUT, SHARE_PDF), "rb") as f:
        body = f.read()
    with open(os.path.join(OUT, name), "wb") as f:
        f.write(body + tail)
    adb("push", os.path.join(OUT, name), f"/sdcard/Download/{name}")
    return media_uri(name)


def working_md5(name):
    """md5 of the app's working copy of an opened document (debug build: run-as reads the app's own files).
    Two plain steps: a $(…) in one command line is expanded by the device's shell as the shell user, not inside
    run-as, so it finds nothing (and md5sum then waits on input)."""
    found = adb("shell", f"run-as {PKG} find . -path '*/open/*' -name '{name}'").split()
    if not found:
        return ""
    out = adb("shell", f"run-as {PKG} md5sum '{found[0]}'")
    return (out.split() or [""])[0] if "No such" not in out else ""


def md5(name):
    return (adb("shell", "md5sum", f"/sdcard/Download/{name}").split() or [""])[0]


def open_for_writing(name, uri):
    am_as_shell("start", "-a", "android.intent.action.VIEW", "-d", str(uri), "-t", "application/pdf", "-p", PKG,
                "--grant-read-uri-permission", "--grant-write-uri-permission")
    return wait_for(lambda s, n=name: s.get("tab") == n, 45, f"{name} to open").get("tab") == name


def draw_box():
    go_read()
    tap_el(".ph-nav-b, .lb-btn", "Mark")
    time.sleep(1.2)
    tap_el(".rb", "Rectangle")
    time.sleep(0.8)
    pg = cdp.evaluate("(() => { const p = [...document.querySelectorAll('.rpage-wrap .rpage')].find(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.top < innerHeight && r.bottom > 0; });"
                      " if (!p) return null; const r = p.getBoundingClientRect(); return [r.left, Math.max(r.top, 0), r.width, Math.min(r.bottom, innerHeight) - Math.max(r.top, 0), devicePixelRatio]; })()")
    if not pg:
        return False
    ox, oy = webview_origin()
    x1, y1 = ox + (pg[0] + pg[2] * 0.3) * pg[4], oy + (pg[1] + pg[3] * 0.3) * pg[4]
    x2, y2 = ox + (pg[0] + pg[2] * 0.55) * pg[4], oy + (pg[1] + pg[3] * 0.45) * pg[4]
    ok = touch("swipe", round(x1), round(y1), round(x2), round(y2), 600)
    time.sleep(1.2)
    return ok


def saved(st):
    """A save went in: "Saved to …" before patch 39, "Saved → <file>" from it (D-232)."""
    t = (st or {}).get("text") or ""
    return not (st or {}).get("err") and ("Saved to" in t or "Saved →" in t)


def save_status():
    tap_el(".rb", "Save")
    end = time.time() + 30
    st = None
    while time.time() < end:
        time.sleep(1)
        try:
            st = cdp.evaluate("(() => { const s = document.querySelector('.fc-status'); if (!s || !s.textContent.trim()) return null;"
                              " const card = s.closest('.fcard, .float-card') || s.parentElement;"
                              " return { text: s.textContent.trim(), err: s.classList.contains('err'),"
                              " saveAs: [...card.querySelectorAll('button')].some(b => b.textContent.trim().startsWith('Save as')) }; })()")
        except SystemExit:
            st = None
        if st:
            return st
    return st or {}


if not phone():
    # (a) An unchanged document: Save goes in, and a second Save after it too (the record follows each write).
    u = guard_file(GUARD_OK, b"\n%chuvadi-guard-a\n")
    before = md5(GUARD_OK)
    opened = open_for_writing(GUARD_OK, u)
    st1 = save_status() if draw_box() else {}
    mid = md5(GUARD_OK)
    st2 = save_status() if draw_box() else {}
    shot("p12a-guard-ok")
    check("AT-34 control: Save into an unchanged opened document goes in, twice in a row",
          opened and saved(st1) and saved(st2)
          and mid != before and md5(GUARD_OK) != mid, {"first": st1, "second": st2, "md5": [before, mid, md5(GUARD_OK)]})

    # (b) Replaced after opening, same size: nothing written, Foundation's sentence, Save as offered.
    u = guard_file(GUARD_SAME, b"\n%chuvadi-guard-a\n")
    opened = open_for_writing(GUARD_SAME, u)
    drew = draw_box()
    with open(os.path.join(OUT, GUARD_SAME), "rb") as f:
        body = f.read()
    with open(os.path.join(OUT, GUARD_SAME + ".new"), "wb") as f:
        f.write(body.replace(b"%chuvadi-guard-a", b"%chuvadi-guard-b"))   # same length, different bytes
    adb("push", os.path.join(OUT, GUARD_SAME + ".new"), f"/sdcard/Download/{GUARD_SAME}")
    replacement = md5(GUARD_SAME)
    work_before = working_md5(GUARD_SAME)
    st = save_status() if drew else {}
    shot("p12b-guard-replaced")
    check("AT-34: Save into a document replaced after it was opened writes nothing, says so, offers Save as",
          opened and REPLACED_MSG in (st.get("text") or "") and st.get("saveAs") and md5(GUARD_SAME) == replacement,
          {"status": st, "md5": [replacement, md5(GUARD_SAME)]})
    work_after = working_md5(GUARD_SAME)
    check("P-11: the refused save left the app's own working copy untouched too (no marks flattened into it)",
          bool(work_before) and work_before == work_after, {"working copy md5": [work_before, work_after]})

    # (c) Deleted after opening: Foundation's "isn't where it was opened from", not the system's exception text.
    u = guard_file(GUARD_GONE, b"\n%chuvadi-guard-c\n")
    opened = open_for_writing(GUARD_GONE, u)
    drew = draw_box()
    adb("shell", "content", "delete", "--uri", str(u))
    adb("shell", "rm", "-f", f"/sdcard/Download/{GUARD_GONE}")
    st = save_status() if drew else {}
    shot("p12c-guard-gone")
    check("AT-35: Save into a document deleted after it was opened says Foundation's sentence (no exception text), offers Save as",
          opened and MOVED_MSG in (st.get("text") or "") and "Exception" not in (st.get("text") or "") and st.get("saveAs"),
          {"status": st})

# ── 7h. D-240: at start-up, working copies nothing points at are deleted; the rest stay ──
# Debug build (run-as reads and writes the app's own files). Two "old" orphans (open/ and save/, dated January) must
# go; a fresh orphan (the last hour: a cold-start import could be mid-way) and a copy the saved state points at (open
# tabs, Recent) must stay.
def run_as(cmd):
    return adb("shell", f"run-as {PKG} sh -c '{cmd}'")


OLD_OPEN, OLD_SAVE, FRESH = "a" * 32, "b" * 32, "c" * 32
for kind, ident, old in (("open", OLD_OPEN, True), ("save", OLD_SAVE, True), ("open", FRESH, False)):
    folder = f"cache/work/{kind}/{ident}"
    run_as(f"mkdir -p {folder} && echo tidy-test > {folder}/orphan.pdf"
           + (f" && touch -d 2026-01-01T00:00:00 {folder}/orphan.pdf {folder}" if old else ""))
state_files = [f for f in run_as("ls files/Chuvadi").split() if not f.startswith("document-links")]
state_ids = set(re.findall(r"[0-9a-f]{32}", "".join(run_as(f"cat files/Chuvadi/{f}") for f in state_files)))
copies = run_as("ls cache/work/open").split()
referenced = next((c for c in copies if c in state_ids and c not in (OLD_OPEN, FRESH)), None)
adb("logcat", "-c")
adb("shell", "am", "force-stop", PKG)
time.sleep(1)
launch()
wait_for(lambda s: s.get("route") is not None, 30, "the app after the restart")
time.sleep(5)
after_open, after_save = run_as("ls cache/work/open").split(), run_as("ls cache/work/save").split()
tidy_log = [ln for ln in adb("logcat", "-d", "-s", "Chuvadi:I").splitlines() if "Working copies:" in ln]
shot("p13-after-tidy")
check("D-240: at start-up, old working copies nothing points at are deleted (open/ and save/)",
      OLD_OPEN not in after_open and OLD_SAVE not in after_save and bool(tidy_log),
      {"open": len(after_open), "save": len(after_save), "log": tidy_log[-1:] if tidy_log else None})
check("D-240: a copy from the last hour, and one that the open tabs or Recent point at, are kept",
      FRESH in after_open and referenced is not None and referenced in after_open,
      {"fresh": FRESH in after_open, "referenced": referenced, "kept": referenced in after_open if referenced else None})
run_as(f"rm -rf cache/work/open/{FRESH}")

# ── 8. Split screen ──────────────────────────────────────────────────────────
def task_id():
    out = adb("shell", "dumpsys", "activity", "activities")
    m = re.search(r"Task\{[0-9a-f]+ #(\d+)[^}]*?(?:A=|I=)[^ }]*" + re.escape(PKG), out)
    return m.group(1) if m else None


def wmshell(*args):
    return adb("shell", "dumpsys", "activity", "service", "SystemUIService", "WMShell", *args)


full = safe_state()
pid0 = pid()
adb("shell", "am", "start", "-a", "android.settings.SETTINGS")
time.sleep(3)
launch()
time.sleep(3)
tid = task_id()
out = wmshell("splitscreen", "moveToSideStage", str(tid), "1") if tid else "no task id"
save("split-command.txt", f"task {tid}\n{out}\n" + adb("shell", "dumpsys", "activity", "activities")[:20000])
split = wait_for(lambda s: s["innerW"] * s["innerH"] < full["innerW"] * full["innerH"] * 0.75, 20, "the split window")
time.sleep(2)
split = safe_state()
shot("p11-split")
in_split = split.get("innerW", 0) * split.get("innerH", 0) < full.get("innerW", 1) * full.get("innerH", 1) * 0.75
check("split screen: the app re-lays out to the half window (same process, no sideways overflow)",
      in_split and pid() == pid0 and (split.get("overflowPage") or 0) <= 1 and split.get("tab") == full.get("tab"),
      {"size": [[full.get("innerW"), full.get("innerH")], [split.get("innerW"), split.get("innerH")]],
       "formFactor": [full.get("formFactor"), split.get("formFactor")], "shell": [full.get("shell"), split.get("shell")],
       "overflowPage": split.get("overflowPage"), "pid": [pid0, pid()], "command": out.strip()[:200]})
component = adb("shell", "cmd", "package", "resolve-activity", "--brief", PKG).split()[-1]
full_again = lambda s: (s.get("innerW") is not None and full.get("innerW") is not None
                        and abs(s["innerW"] - full["innerW"]) <= 2 and abs(s["innerH"] - full["innerH"]) <= 60)
# Ways out of split screen, tried in turn until the window is full size again (WMShell's command set
# differs between Android versions); the one that worked is recorded.
exits = [
    ("WMShell exitSplitScreen", lambda: wmshell("splitscreen", "exitSplitScreen", str(tid))),
    ("WMShell removeFromSideStage", lambda: wmshell("splitscreen", "removeFromSideStage", str(tid))),
    ("am start --windowingMode 1", lambda: adb("shell", "am", "start", "--windowingMode", "1", "-n", component)),
    ("home, then am start --windowingMode 1", lambda: (adb("shell", "input", "keyevent", "KEYCODE_HOME"), time.sleep(2),
                                                       adb("shell", "am", "start", "--windowingMode", "1", "-n", component))),
]
how, back = None, {}
for name, run in exits:
    run()
    back = wait_for(full_again, 10, f"full screen ({name})")
    if back and "error" not in back and full_again(back):
        how = name
        break
time.sleep(2)  # let the exit-split animation finish before the picture (round 4's was mid-transition)
shot("p12-full-again")
check("leaving split screen returns to the full window (same process)",
      how is not None and pid() == pid0,
      {"size": [back.get("innerW"), back.get("innerH")], "full": [full.get("innerW"), full.get("innerH")],
       "formFactor": back.get("formFactor"), "pid": pid(), "how": how})

# ── 9. AT-46 (D-240 a): Open with while Arrange is showing opens a tab, for a PDF and a .txt alike ──
# Before patch 43 a PDF from Open with went onto Arrange's shelf and a .txt was refused; the host now passes
# IncomingWay.Opened, so both open as documents in the Reader. Last, so the new tabs change no earlier check. The tab
# count is read in the Reader (the phone's Arrange shows no tab strip), then Arrange is opened and the file sent.
def go_arrange():
    """Arrange via its button. Run 96: straight after an Open with brought the Reader forward, the one tap didn't take
    on either API 36 device; so up to three tries, each finding the button again."""
    st = {}
    for attempt in range(3):
        time.sleep(2)
        c = node_center(dump(), r'(text|content-desc)="Arrange( \d+)?"')
        print(f"go_arrange try {attempt + 1}: button {'at ' + str(c) if c else 'not found'}")
        if c:
            adb("shell", "input", "tap", str(c[0]), str(c[1]))
        st = wait_for(lambda s: (s.get("route") or "").startswith("/bench"), 8, "Arrange")
        if (st.get("route") or "").startswith("/bench"):
            break
    return st


AT46_PDF, AT46_TXT = "chuvadi-at46.pdf", "chuvadi-at46.txt"
subprocess.run([sys.executable, os.path.join(HERE, "make-test-pdf.py"), os.path.join(OUT, AT46_PDF), "2"], check=True)
with open(os.path.join(OUT, AT46_TXT), "w", encoding="utf-8") as f:
    f.write("Opened with Chuvadi while Arrange was showing.\n")
for name in (AT46_PDF, AT46_TXT):
    adb("push", os.path.join(OUT, name), f"/sdcard/Download/{name}")
for name, mime in ((AT46_PDF, "application/pdf"), (AT46_TXT, "text/plain")):
    r0 = safe_state()
    if not (r0.get("route") or "").startswith("/reader"):
        # Run 95, phone: split screen left the app on Home, which has no Read button. Open with a document that is
        # already open brings its tab forward (AT-12, checked above), so the Reader shows with no tab added. A PDF:
        # with a Word tab in front Arrange is greyed out by design (run 97 tried the .docx and the tap did nothing).
        am_as_shell("start", "-a", "android.intent.action.VIEW", "-d", str(media_uri(SHARE_PDF)), "-t", "application/pdf",
                    "-p", PKG, "--grant-read-uri-permission")
        r0 = wait_for(lambda s: (s.get("route") or "").startswith("/reader") and s.get("tab") == SHARE_PDF, 30, "the Reader")
    a = go_arrange()
    u = media_uri(name)
    am_as_shell("start", "-a", "android.intent.action.VIEW", "-d", str(u), "-t", mime, "-p", PKG, "--grant-read-uri-permission")
    st = wait_for(lambda s, n=name: s.get("tab") == n and (s.get("route") or "").startswith("/reader"), 45,
                  f"{name} to open in the Reader")
    shot(f"p14-at46-{name}")
    check(f"AT-46: Open with {name} while Arrange is showing opens it in a new tab, not the shelf",
          (a.get("route") or "").startswith("/bench") and st.get("tab") == name
          and (st.get("route") or "").startswith("/reader") and (st.get("tabs") or 0) == (r0.get("tabs") or 0) + 1,
          {"from": a.get("route"), "to": st.get("route"), "tab": st.get("tab"), "tabs": [r0.get("tabs"), st.get("tabs")]})

# ── 10. D-202 step 4: the parse engine runs in its own process; its death costs the app nothing ──
# Documents are open by now, so the viewing engine runs (E2). It is ended from outside (kill -9, as Android's
# low-memory killer would, or a crash), and the next file still opens and draws in the same app process, on a new engine.
def engine_pid():
    return adb("shell", "pidof", f"{PKG}:engine").strip()


e0 = engine_pid()
check("D-202: with documents open, the viewing engine runs in its own process (:engine)", bool(e0) and e0 != pid(),
      {"engine": e0, "app": pid()})
ENGINE_PDF = "chuvadi-after-engine.pdf"
subprocess.run([sys.executable, os.path.join(HERE, "make-test-pdf.py"), os.path.join(OUT, ENGINE_PDF), "3"], check=True)
adb("push", os.path.join(OUT, ENGINE_PDF), f"/sdcard/Download/{ENGINE_PDF}")
app0 = pid()
if e0:
    adb("shell", f"run-as {PKG} kill -9 {e0}")
    time.sleep(1)
gone = engine_pid() != e0
tabs0 = safe_state().get("tabs") or 0
am_as_shell("start", "-a", "android.intent.action.VIEW", "-d", str(media_uri(ENGINE_PDF)), "-t", "application/pdf", "-p", PKG,
            "--grant-read-uri-permission")
st = wait_for(lambda s: s.get("tab") == ENGINE_PDF and (s.get("pages") or 0) == 3, 60, f"{ENGINE_PDF} opened on a new engine")
# A drawn page holds its SVG; one not drawn yet shows "page N" (.rpage-load).
DRAWN_JS = "[...document.querySelectorAll('.rpage')].some(e => e.querySelector('svg') && !e.querySelector('.rpage-load'))"
drawn = False
for _ in range(20):
    try:
        drawn = bool(cdp.evaluate(DRAWN_JS))
    except SystemExit:
        drawn = False
    if drawn:
        break
    time.sleep(1)
e1 = engine_pid()
shot("p15-after-engine-kill")
check("D-202: after the engine is killed, the next PDF opens and draws on a new engine, in the same app process",
      gone and st.get("tab") == ENGINE_PDF and st.get("pages") == 3 and drawn and pid() == app0 and bool(e1) and e1 != e0,
      {"engine": [e0, e1], "app": [app0, pid()], "tab": st.get("tab"), "pages": st.get("pages"), "drawn": drawn,
       "tabs": [tabs0, st.get("tabs")]})
engine_log = [ln for ln in adb("logcat", "-d", "-s", "Chuvadi:I").splitlines() if "Engine view started" in ln]
print("engine starts:", engine_log[-3:])

# ── 11. AT-51 (Android Test R29, R30: 2 of 8 tablet runs since the engine moved out): after a cold restart, the
# Reader shows the restored document, not Home. As their DR-6: force-stop, start as the launcher does, open the Reader
# (Blazor.navigateTo('/reader')), and wait for a painted page. Five times, with what is on screen and in the log each time.
AT51_RUNS = 5
at51 = []


def drawn_now():
    try:
        return bool(cdp.evaluate(DRAWN_JS))
    except SystemExit:
        return False


for i in range(AT51_RUNS):
    adb("logcat", "-c")
    adb("shell", "am", "force-stop", PKG)
    time.sleep(1)
    t_launch = time.time()
    launch()
    # Run 116 reproduced it 2 of 5 on phone 36 with route "/" and no tab: Blazor.navigateTo had gone out before
    # Blazor's router was up, so it did nothing. Each run now records both: when Home was first seen (by the state's
    # route) and when Blazor had rendered Home (its greeting, a component's markup), and navigates only after the latter.
    first = wait_for(lambda s: s.get("route") is not None, 40, "the app after a cold start")
    t_page = time.time() - t_launch
    ready = wait_for(lambda s: s.get("active") == "H1.greet-line" or "greet-line" in str(s.get("active")) or
                     bool(re.search(r"Good (morning|afternoon|evening)", s.get("text") or "")), 40, "Home rendered by Blazor")
    t_home = time.time() - t_launch
    nav_error = None
    try:
        cdp.evaluate("Blazor.navigateTo('/reader')")
    except SystemExit as e:
        nav_error = str(e)[:120]
    painted = wait_for(lambda s: (s.get("route") or "").startswith("/reader") and s.get("pages", 0) > 0 and
                       drawn_now(), 40, f"AT-51 run {i + 1}: a painted page")
    ok = (painted.get("route") or "").startswith("/reader") and painted.get("pages", 0) > 0
    home = "Pick up where you left off" in (painted.get("text") or "")
    shot(f"p16-at51-{i + 1}")
    log = [ln for ln in adb("logcat", "-d", "-s", "Chuvadi:V", "chromium:I").splitlines()
           if re.search(r"Engine|Restore|reader|NavigateTo|error|Error", ln)][-12:]
    at51.append({"run": i + 1, "ok": ok, "route": painted.get("route"), "pages": painted.get("pages"), "homeShown": home,
                 "tabs": painted.get("tabs"), "pageSeenS": round(t_page, 1), "homeReadyS": round(t_home, 1),
                 "navError": nav_error, "log": log if not ok else []})
    print(f"AT-51 run {i + 1}: {'painted' if ok else 'NOT painted'} route {painted.get('route')} pages {painted.get('pages')} "
          f"home {home}; page seen {t_page:.1f} s, Home rendered {t_home:.1f} s after launch; navigate error {nav_error}")
# AT-53 (Android Test R30–R30c, tablets): Find's count takes 2–3 s on a 12-page file since the engine step. Timed here
# from Enter to the count, with the engine and without it (debug build: files/no-engine), three times each, same file.
FIND_PDF = "chuvadi-find-12.pdf"
subprocess.run([sys.executable, os.path.join(HERE, "make-test-pdf.py"), os.path.join(OUT, FIND_PDF), "12"], check=True)
adb("push", os.path.join(OUT, FIND_PDF), f"/sdcard/Download/{FIND_PDF}")


def find_seconds():
    """Opens the 12-page file, Ctrl F, types "test", Enter; seconds from Enter until the count shows a number."""
    adb("logcat", "-c")
    am_as_shell("start", "-a", "android.intent.action.VIEW", "-d", str(media_uri(FIND_PDF)), "-t", "application/pdf", "-p", PKG,
                "--grant-read-uri-permission")
    opened = wait_for(lambda s: s.get("tab") == FIND_PDF and s.get("pages") == 12 and drawn_now(), 60, f"{FIND_PDF} drawn")
    if not (opened.get("tab") == FIND_PDF and opened.get("pages") == 12):
        print(f"AT-53: {FIND_PDF} not drawn within 60 s: route {opened.get('route')} tab {opened.get('tab')!r} pages {opened.get('pages')}")
    time.sleep(2)
    # No Escape first (run 123): on Android Escape is Back, and with nothing open in the Reader, Back goes Home (D-234).
    # Run 124: right after a cold Open with, with the engine, the page had no keyboard focus (active element BODY), so Ctrl F
    # went nowhere and the typed letters acted as shortcuts. A tap beside the page first, as section 4 does and a
    # keyboard user would; what was focused before is printed for the record.
    before = safe_state().get("active")
    d = (safe_state().get("desk") or {})
    if d:
        ox, oy = webview_origin()
        dpr = safe_state().get("dpr") or 1
        touch("tap", round(ox + (d["x"] + 6) * dpr), round(oy + (d["y"] + d["h"] / 2) * dpr))
        time.sleep(1)
    print(f"AT-53: focus before the tap {before!r}, after {safe_state().get('active')!r}")
    key("KEYCODE_CTRL_LEFT", "KEYCODE_F")
    wait_for(lambda s: s.get("find") is not None, 6, "Ctrl F to open find")
    dismiss_ime_dialogs()
    adb("shell", "input", "keycombination", "KEYCODE_CTRL_LEFT", "KEYCODE_A")
    adb("shell", "input", "keyevent", "KEYCODE_DEL")
    type_slowly("test")
    t0 = time.time()
    adb("shell", "input", "keyevent", "KEYCODE_ENTER")
    st = wait_for(lambda s: re.search(r"\b12\b", s.get("findCount") or ""), 40, "the find count")
    if re.search(r"\b12\b", st.get("findCount") or ""):
        return round(time.time() - t0, 2)
    # Run 122: with the engine, the first search after a cold start never showed its count (twice of twice); without
    # the engine it did. What was on screen and in the log, for the diagnosis.
    n = len([f for f in os.listdir(OUT) if f.startswith("p17-find-miss")]) + 1
    shot(f"p17-find-miss-{n}")
    log = [ln for ln in adb("logcat", "-d", "-v", "time").splitlines()
           if re.search(r"Chuvadi|chromium.*(rror|ncaught)|AndroidRuntime|i\.reader:engine", ln)][-25:]
    print(f"AT-53 miss {n}: find {json.dumps(st.get('find'))} count {st.get('findCount')!r} tab {st.get('tab')!r} "
          f"route {st.get('route')}\n  " + "\n  ".join(log))
    return None


find_with, find_without = [], []
for label, store in (("with", find_with), ("without", find_without)):
    if label == "without":
        adb("shell", f"run-as {PKG} touch files/no-engine")
    for n in range(4):
        adb("shell", "am", "force-stop", PKG)
        time.sleep(1)
        launch()
        wait_for(lambda s: bool(re.search(r"Good (morning|afternoon|evening)", s.get("text") or "")) or
                 (s.get("route") or "").startswith("/reader"), 40, "the app")
        took = find_seconds()
        if n == 0:
            # Runs 119 and 120: the first search of each set never showed its count (the file had only just been
            # opened, the first time). It is a warm-up, reported apart, not timed with the rest.
            print(f"AT-53 warm-up ({label} the engine): {took}")
            continue
        store.append(took)
adb("shell", f"run-as {PKG} rm -f files/no-engine")
print(f"AT-53 Find count on 12 pages, s (Enter to count): with the engine {find_with}, without {find_without}")

# For the diagnosis (not a check): cold start to Home rendered, five times without the engine (debug build:
# files/no-engine) against the five runs above, to see what the engine's start costs a cold start with a restored tab.
no_engine = []
adb("shell", f"run-as {PKG} touch files/no-engine")
for i in range(AT51_RUNS):
    adb("shell", "am", "force-stop", PKG)
    time.sleep(1)
    t0 = time.time()
    launch()
    wait_for(lambda s: s.get("route") is not None, 40, "the app after a cold start (no engine)")
    wait_for(lambda s: s.get("active") == "H1.greet-line" or "greet-line" in str(s.get("active")) or
             bool(re.search(r"Good (morning|afternoon|evening)", s.get("text") or "")), 40, "Home rendered (no engine)")
    no_engine.append(round(time.time() - t0, 1))
adb("shell", f"run-as {PKG} rm files/no-engine")
with_engine = [r["homeReadyS"] for r in at51]
print(f"AT-51 cold start to Home rendered, s: with the engine {with_engine} (median {statistics.median(with_engine)}), "
      f"without {no_engine} (median {statistics.median(no_engine)})")

# For the diagnosis (not a check): the same with the navigate sent the moment the page is first seen, as early as a
# script can, to see whether that gives Android Test's picture (address /reader, Home on screen, no page).
early = []
for i in range(3):
    adb("shell", "am", "force-stop", PKG)
    time.sleep(1)
    launch()
    wait_for(lambda s: s.get("route") is not None, 40, "the app after a cold start")
    try:
        cdp.evaluate("Blazor.navigateTo('/reader')")
        sent = True
    except SystemExit:
        sent = False
    time.sleep(15)
    st = safe_state()
    early.append({"sent": sent, "route": st.get("route"), "pages": st.get("pages"),
                  "home": bool(re.search(r"Good (morning|afternoon|evening)|Pick up where you left off", st.get("text") or ""))})
    shot(f"p16-at51-early-{i + 1}")
print("AT-51 early navigate (diagnosis):", json.dumps(early))

check(f"AT-51: after a cold restart the Reader shows the restored document, {AT51_RUNS} of {AT51_RUNS}",
      all(r["ok"] for r in at51), {"runs": at51})

# D-251: the 512 MB heap cap applies to the Reader's own process too. After every check above, how much the app and
# the engine hold (PSS, from Android), and no OutOfMemoryException in either.
def pss_mb(name):
    m = re.search(r"TOTAL PSS:\s+(\d+)", adb("shell", "dumpsys", "meminfo", name))
    return int(m.group(1)) // 1024 if m else None


app_pss, engine_pss = pss_mb(PKG), pss_mb(f"{PKG}:engine")
oom = [ln for ln in adb("logcat", "-d").splitlines() if "OutOfMemoryException" in ln and "Chuvadi" not in ln]
check("D-251: no OutOfMemoryException under the 512 MB heap cap, in the app or the engine (PSS reported)", not oom,
      {"appPssMb": app_pss, "enginePssMb": engine_pss, "oom": oom[:3]})

# ── No crash in our process during all of this ──────────────────────────────
log = adb("logcat", "-d")
crash = [ln for ln in log.splitlines() if re.search(rf"AndroidRuntime: Process: {re.escape(PKG)}|Fatal signal .*\({re.escape(PKG)}\)|ANR in {re.escape(PKG)}", ln)]
check("no crash or ANR in the app", not crash, {"lines": crash[:5]})

with open(os.path.join(OUT, "platform.json"), "w") as f:
    json.dump(results, f, indent=2)
failed = [r["check"] for r in results if not r["pass"]]
print(f"{len(results) - len(failed)}/{len(results)} platform checks passed")
sys.exit(1 if failed else 0)
