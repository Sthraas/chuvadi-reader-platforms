#!/usr/bin/env python3
"""Mac Test orchestrator — TESTING ONLY, never shipped.

Runs the T2–T5 cases against an installed /Applications/Chuvadi.app using the macdrive driver, and writes
every observation to <out>/results.json plus screenshots, AX dumps and logs. It never stops on a failure:
each case records pass / fail / info with its evidence, and the next case starts from a known state.

  run_ui.py <macdrive> <fixtures> <out> --suite full|core [--runs 10]
"""
import argparse
import json
import os
import plistlib
import re
import shutil
import statistics
import subprocess
import sys
import time
import traceback

APP = "/Applications/Chuvadi.app"
BID = "in.sthraas.chuvadi.reader"
NAME = "Chuvadi"
HOME = os.path.expanduser("~")
STATE = f"{HOME}/Library/Application Support/Chuvadi"
LOGS = f"{HOME}/Library/Logs/Chuvadi"
WEBKIT = [f"{HOME}/Library/WebKit/{BID}", f"{HOME}/Library/Caches/{BID}", f"{HOME}/Library/HTTPStorages/{BID}",
          f"{HOME}/Library/Saved Application State/{BID}.savedState", f"{HOME}/Library/Preferences/{BID}.plist"]
THEMES = ["light", "dark", "palm", "indigo", "contrast"]

ap = argparse.ArgumentParser()
ap.add_argument("drive")
ap.add_argument("fixtures")
ap.add_argument("out")
ap.add_argument("--suite", default="core")
ap.add_argument("--runs", type=int, default=10)
A = ap.parse_args()
OUT = A.out
os.makedirs(f"{OUT}/shots", exist_ok=True)
os.makedirs(f"{OUT}/ax", exist_ok=True)
os.makedirs(f"{OUT}/timing", exist_ok=True)
FX = A.fixtures
RESULTS = []


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def sh(cmd, timeout=60, check=False):
    try:
        p = subprocess.run(cmd, shell=isinstance(cmd, str), capture_output=True, text=True, errors="replace", timeout=timeout)
        out = (p.stdout or "") + (p.stderr or "")
        if check and p.returncode != 0:
            raise RuntimeError(f"{cmd} → {p.returncode}: {out[-800:]}")
        return p.returncode, out.strip()
    except subprocess.TimeoutExpired as e:
        return 124, f"timeout after {timeout}s: {cmd}"


def drive(*args, timeout=60):
    return sh([A.drive, *[str(a) for a in args]], timeout=timeout)


def record(case, status, note="", **evidence):
    RESULTS.append({"case": case, "status": status, "note": note, **evidence})
    log(f"[{status.upper()}] {case}: {note}")
    with open(f"{OUT}/results.json", "w") as f:
        json.dump(RESULTS, f, indent=1, ensure_ascii=False)


def case(cid):
    def wrap(fn):
        def run(*a, **k):
            try:
                fn(*a, **k)
            except Exception as e:
                record(cid, "error", f"{type(e).__name__}: {e}", trace=traceback.format_exc()[-1500:])
                quit_app()
        run.cid = cid
        return run
    return wrap


def _procs():
    """(pid, args) of every ChuvadiReader.Mac process: the app and its engines (the same program with --chvd-engine…)."""
    _, out = sh(["pgrep", "-x", "ChuvadiReader.Mac"])
    res = []
    for x in (out.split() if out else []):
        _, a = sh(["ps", "-o", "args=", "-p", x])
        res.append((int(x), a))
    return res


def pids():
    """The app's own processes, not its engines (engine on by default from patch 48 / D-259): an engine starting or
    ending must not read as a second app or as the app ending."""
    return [p for p, a in _procs() if "--chvd-engine" not in a]


def engine_pids():
    return [p for p, a in _procs() if "--chvd-engine" in a]


def quit_app(force=False):
    if not pids():
        return
    drive("quit", NAME, *(["--force"] if force else []), timeout=20)
    for _ in range(50):
        if not pids():
            break
        time.sleep(0.1)
    for _ in range(50):   # engines must end with the app
        if not engine_pids():
            break
        time.sleep(0.1)
    if pids() or engine_pids():
        if engine_pids() and not pids():
            ENGINE_LEFT.append(engine_pids())
        sh(["pkill", "-9", "-x", "ChuvadiReader.Mac"])
        time.sleep(0.5)


ENGINE_LEFT = []   # engines still running 5 s after their app ended (should never happen)


def write_settings(values):
    os.makedirs(STATE, exist_ok=True)
    with open(f"{STATE}/settings.json", "w") as f:
        json.dump(values, f)


def read_settings():
    try:
        with open(f"{STATE}/settings.json") as f:
            return json.load(f)
    except Exception:
        return None


SAVED_LOGS = [0]


def reset_state(settings=None):
    quit_app()
    # keep the app's own error log (D-132) before the folder is cleared
    if os.path.isdir(LOGS) and os.listdir(LOGS):
        SAVED_LOGS[0] += 1
        shutil.copytree(LOGS, f"{OUT}/chuvadi-logs/{SAVED_LOGS[0]:03d}", dirs_exist_ok=True)
    for d in [STATE, LOGS, *WEBKIT]:
        shutil.rmtree(d, ignore_errors=True) if os.path.isdir(d) else (os.path.exists(d) and os.remove(d))
    if settings is not None:
        write_settings(settings)


def window_up(timeout=30):
    t0 = time.time()
    while time.time() - t0 < timeout:
        _, out = drive("windows")
        for line in out.splitlines():
            if line.startswith(NAME + "\t") and "layer=0" in line:
                return line
        time.sleep(0.2)
    return None


LAUNCHES = [0]


def launch(*files, settle=3.0, fresh=False):
    """Launches through LaunchServices with the app's stdout/stderr kept (unhandled .NET exceptions land there)."""
    if fresh:
        quit_app()
    if not pids():
        LAUNCHES[0] += 1
        os.makedirs(f"{OUT}/applogs", exist_ok=True)
        lp = f"{OUT}/applogs/{LAUNCHES[0]:03d}.txt"
        sh(["open", "--stdout", lp, "--stderr", lp, "-a", APP, *files], timeout=30)
    else:
        sh(["open", "-a", APP, *files], timeout=30)
    w = window_up()
    time.sleep(settle)
    drive("activate", NAME)
    time.sleep(0.3)
    return w


def shot(name):
    rc, out = drive("capture", NAME, f"{OUT}/shots/{name}.png")
    return f"shots/{name}.png" if rc == 0 else f"(capture failed: {out})"


def axdump(name):
    drive("axdump", NAME, f"{OUT}/ax/{name}.txt", timeout=120)
    try:
        return open(f"{OUT}/ax/{name}.txt", encoding="utf-8").read()
    except Exception:
        return ""


def menu(*path):
    return drive("menu", NAME, *path)


def press(text, contains=False, role=None, index=0, click=False):
    args = ["press", NAME, text] + (["--click"] if click else [])
    if contains:
        args.append("--contains")
    if role:
        args += ["--role", role]
    if index:
        args += ["--index", str(index)]
    return drive(*args)


def find(text, contains=False, timeout=10):
    return drive("find", NAME, text, *(["--contains"] if contains else []), "--timeout", timeout, timeout=timeout + 15)


def rss_mb():
    p = pids()
    if not p:
        return None
    _, out = sh(["ps", "-o", "rss=", "-p", str(p[0])])
    try:
        return round(int(out.strip()) / 1024, 1)
    except ValueError:
        return None


def last_startup_block():
    try:
        txt = open(f"{LOGS}/startup.log").read().strip().split("\n\n")[-1]
        return {m[0]: float(m[1]) for m in re.findall(r"^(\S+)\s+(\d+) ms$", txt, re.M)}
    except Exception:
        return {}


def find_menu_item(menus, pred):
    """Depth-first search of a menudump JSON for the first item matching pred; returns its title path."""
    def rec(items, path):
        for it in items:
            p = path + [it.get("title", "")]
            if pred(it):
                return p
            if "items" in it:
                r = rec(it["items"], p)
                if r:
                    return r
        return None
    for top in menus:
        r = rec(top.get("items", []), [top["title"]])
        if r:
            return r
    return None


def menu_dump(name, live=True):
    path = f"{OUT}/ax/menus-{name}.json"
    drive("menudump", NAME, path, *(["--live"] if live else []), timeout=120)
    try:
        return json.load(open(path))
    except Exception:
        return []


def menu_by_title(menus, title, contains=False):
    return find_menu_item(menus, lambda it: (title.lower() in it.get("title", "").lower()) if contains
                          else it.get("title", "") == title)


def press_menu(menus, title, contains=False):
    p = menu_by_title(menus, title, contains)
    if not p:
        return 1, f"no menu item '{title}'"
    return menu(*p)


def stats(vals):
    vals = [v for v in vals if v is not None]
    if not vals:
        return None
    return {"n": len(vals), "median": round(statistics.median(vals)), "worst": round(max(vals)),
            "best": round(min(vals)), "all": [round(v) for v in vals]}


# ───────────────────────────── Ui-driven helpers (round 2) ─────────────────────────────
# Round 1 showed that files handed over by macOS never open and the menu bar has no Chuvadi items (BUGS M-01,
# M-02), so documents are opened through the app's own Open panel (⌘O) and commands run through ⌘K.

DIAG = f"{HOME}/Library/Logs/DiagnosticReports"


def crash_reports():
    try:
        return sorted(f for f in os.listdir(DIAG) if "ChuvadiReader" in f)
    except FileNotFoundError:
        return []


def screen(name):
    sh(["screencapture", "-x", f"{OUT}/shots/{name}.png"])
    return f"shots/{name}.png"


def open_doc(path, settle=4.0, label=None, how="button"):
    """Opens a document through Chuvadi's own Open panel: the left bar's Open button (or ⌘O), then ⇧⌘G in the
    panel and the path. Returns (opened, first_page_ms). Leaves a screen capture of the panel the first time."""
    if not pids():
        launch(settle=3)
    drive("activate", NAME)
    time.sleep(0.3)
    def panel_up(timeout):
        t0 = time.time()
        while time.time() - t0 < timeout:
            _, w = drive("windows")
            # the Open panel is a separate window of the app (layer 8), next to the main window (layer 0)
            if sum(1 for l in w.splitlines() if l.startswith(NAME + "\t")) > 1:
                return round(time.time() - t0, 1)
            time.sleep(0.3)
        return None
    if how == "key":
        drive("key", "cmd+o")
    else:
        rc, o = press("Open ⌘O")
        if rc != 0:
            press("Open document")
    waited = panel_up(10)
    if waited is None and find("Open a document", timeout=1)[0] != 0:
        PANEL_RETRIES.append(os.path.basename(path))
        press("Open ⌘O")
        waited = panel_up(10)
    PANEL_WAITS.append(waited)
    time.sleep(0.8)
    global PANEL_SHOT
    if not PANEL_SHOT:
        PANEL_SHOT = screen("open-panel-" + how)
        drive("windows")
    drive("activate", NAME)
    drive("key", "cmd+shift+g")
    time.sleep(2.5)
    rc, o = drive("focusset", NAME, path)
    if "set: ok" not in o:
        drive("type", path)
    time.sleep(1.5)
    drive("key", "return")
    time.sleep(2.5)
    ms = None
    if label:
        rc, out = drive("waitpage", NAME, f"{OUT}/timing", label, "--key", "return", "--timeout", 20, timeout=40)
        try:
            ms = json.loads(out.splitlines()[-1]).get("first_page")
        except Exception:
            ms = None
    else:
        drive("key", "return")
    time.sleep(settle)
    rc, _ = find(os.path.basename(path), contains=True, timeout=3)
    return rc == 0, ms


PANEL_SHOT = None
PANEL_WAITS = []
PANEL_RETRIES = []


def run_cmd(label, settle=1.5):
    """Runs a command through the ⌘K bar, as a person would: ⌘K, type, Return."""
    drive("activate", NAME)
    drive("key", "cmd+k")
    time.sleep(0.8)
    drive("type", label)
    time.sleep(0.8)
    drive("key", "return")
    time.sleep(settle)


def focus_field(label):
    """Clicks the centre of the AX element whose label is `label` (puts the caret in a text field)."""
    rc, out = find(label, timeout=3)
    m = re.search(r"@(-?\d+),(-?\d+) (\d+)x(\d+)", out)
    if rc != 0 or not m:
        return False
    x, y, w, h = map(int, m.groups())
    drive("click", x + w // 2, y + h // 2)
    time.sleep(0.5)
    return True


def ax_text(name):
    return axdump(name)


def ui_error():
    """True when Blazor's "An error occurred. Reload" bar is showing (an unhandled exception in the Ui)."""
    rc, _ = find("Reload", timeout=1)
    return rc == 0


def app_log():
    try:
        return open(f"{OUT}/applogs/{LAUNCHES[0]:03d}.txt", errors="replace").read()
    except Exception:
        return ""


def exceptions_in(text):
    out = []
    lines = text.splitlines()
    for i, l in enumerate(lines):
        if re.search(r"Exception|Unhandled|crit:|fail:", l):
            out.append("\n".join(lines[i:i + 14]))
    return out[:6]


@case("T4.0b Settings page")
def t4_0b():
    reset_state({"theme": "light"})
    launch(settle=4)
    clean = not ui_error()
    press("Settings")
    time.sleep(3)
    err = ui_error()
    s = shot("settings-fresh")
    axdump("settings-fresh")
    time.sleep(1)
    record("T4.0b Settings page", "fail" if err else "pass",
           f"Ui clean before={clean}; error bar after pressing Settings={err}", shot=s, exceptions=exceptions_in(app_log()))
    quit_app()


def secure_input_holder():
    """Which process has Secure Event Input on (it silently drops synthetic keystrokes for every app)."""
    _, out = sh("ioreg -l -w 0 | grep -o '\"kCGSSessionSecureInputPID\"=[0-9]*' | head -1")
    m = re.search(r"=(\d+)", out)
    if not m:
        return None
    pid = m.group(1)
    _, name = sh(["ps", "-o", "comm=", "-p", pid])
    return f"{pid} {name.strip()}"


def open_licences(mouse=True):
    """About is open: scroll its column so the Help card shows, then press the Open button on the Licences row
    (the third plain "Open" button; the row's label is static text)."""
    rc, out = find("About", timeout=3)
    m = re.search(r"@(-?\d+),(-?\d+) (\d+)x(\d+)", out)
    if m:
        drive("scroll", 1200, 500, 15)
        time.sleep(0.8)
    return press("Open", role="AXButton", index=2, click=mouse)



@case("M-18 Settings after the Reader")
def m18():
    """M-18 (D-154): an Accessibility press on Settings › Appearance or About › Licences ends WebKit's content process on
    macOS 26. Expected since ac4e1a2: the app reopens the same screen with a plain message, no "An error occurred",
    and chuvadi.log gets the first error (M-19). Mouse-click paths are the control."""
    LOG = f"{HOME}/Library/Logs/Chuvadi/chuvadi.log"
    flows = {
        # name: (open a doc first?, how to get to the section, final press, AX or mouse, marker of the target screen)
        "ax-appearance-home": (False, None, "Appearance", False, "Cream paper"),
        "ax-appearance-reader": (True, None, "Appearance", False, "Cream paper"),
        "ax-licences-home": (False, "About", "Licences", False, ".NET runtime"),
        "mouse-appearance-home": (False, None, "Appearance", True, "Cream paper"),
        "mouse-licences-home": (False, "About", "Licences", True, ".NET runtime"),
    }
    ev, bad = {}, []
    for fname, (with_doc, section, target, mouse, marker) in flows.items():
        reset_state({"theme": "light"})
        launch(settle=4)
        if with_doc:
            open_doc(f"{FX}/five-pages.pdf")
        press("Settings")
        time.sleep(2)
        if section:
            press(section, contains=True, index=-1, click=True)
            time.sleep(1.5)
        before_log = open(LOG, errors="replace").read() if os.path.exists(LOG) else ""
        _, before_diag = sh(f"ls {DIAG} 2>/dev/null")
        if target == "Licences":
            rc, out = open_licences(mouse)
        else:
            rc, out = press(target, contains=True, index=-1, click=mouse)
        e = {"press": out[:120]}
        # the message may be short-lived: look early, then again once things settle
        time.sleep(1.5)
        t1 = axdump(f"m18-{fname}-early")
        e["early_shot"] = shot(f"m18-{fname}-early")
        e["early_error_bar"] = ui_error()
        time.sleep(5)
        t2 = axdump(f"m18-{fname}-late")
        e["late_shot"] = shot(f"m18-{fname}-late")
        e["late_error_bar"] = ui_error()
        e["on_target_screen"] = marker in t2
        e["doc_tab_kept"] = ("five-pages.pdf" in t2) if with_doc else None
        msg_re = r"reopen|reload|restart|sorry|went wrong|problem|stopped|again|recover"
        e["messages"] = sorted({l.strip()[:200] for l in (t1 + "\n" + t2).splitlines() if re.search(msg_re, l, re.I)})[:6]
        after_log = open(LOG, errors="replace").read() if os.path.exists(LOG) else ""
        e["new_log"] = [l[:400] for l in after_log[len(before_log):].splitlines() if l.strip()][:6]
        _, after_diag = sh(f"ls {DIAG} 2>/dev/null")
        new_reports = sorted(set(after_diag.split()) - set(before_diag.split()))
        e["new_crash_reports"] = [x for x in new_reports if re.search(r"WebContent|Chuvadi", x, re.I)]
        for x in e["new_crash_reports"][:2]:
            sh(["cp", f"{DIAG}/{x}", f"{OUT}/logs/"])
        e["alive"] = bool(pids())
        crashed = bool(e["new_crash_reports"])
        if mouse:
            e["verdict"] = "ok" if (not e["late_error_bar"] and e["on_target_screen"] and not crashed) else "FAIL"
        elif crashed:
            # the content process ended: the app must come back on the same screen, explain, and log the first error
            ok = (e["alive"] and not e["late_error_bar"] and e["on_target_screen"] and bool(e["messages"]) and bool(e["new_log"])
                  and (e["doc_tab_kept"] is not False))
            e["verdict"] = "recovered" if ok else "FAIL"
        else:
            e["verdict"] = "ok (no content-process end)" if (not e["late_error_bar"] and e["on_target_screen"]) else "FAIL"
        ev[fname] = e
        if e["verdict"] == "FAIL":
            bad.append(fname)
        quit_app()
    record("M-18 Settings after the Reader", "fail" if bad else "pass",
           f"failed: {bad}" if bad else "; ".join(f"{k}: {v['verdict']}" for k, v in ev.items()), **ev)


@case("T4.0c single keys on Home and Reader")
def t4_0c():
    bad = {}
    keys = list("abcdefghijklmnopqrstuvwxyz0123456789") + ["-", "=", "/", ".", ",", "[", "]", "space", "escape", "return", "tab"]
    reset_state({"theme": "light"})
    launch(settle=4)
    for k in keys:
        drive("key", k)
        time.sleep(0.4)
        if ui_error():
            bad[k] = exceptions_in(app_log())[-1:] if exceptions_in(app_log()) else []
            shot("key-error-" + k)
            quit_app()
            launch(settle=4)
    quit_app()
    record("T4.0c single keys on Home", "fail" if bad else "pass", f"keys that break the Ui: {list(bad)}" if bad else "no key breaks the Ui", details=bad)


# ───────────────────────────── T1.6 / T2 ─────────────────────────────

@case("T1.6 Launch Services")
def t1_6():
    sh(["/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister", "-f", APP])
    rows = {}
    ok = True
    for f in ["five-pages.pdf", "sample.docx", "sample.xlsx", "notes.md", "notes.txt", "page.html"]:
        _, out = drive("lsquery", f"{FX}/{f}")
        can = APP in out
        lines = out.splitlines()
        default = lines[0] if lines else ""
        others = [l for l in lines[1:] if APP not in l]
        rows[f] = {"candidate": can, "default": default, "other_handlers": len(others)}
        # Chuvadi may be the default only when no other app on the machine can open the type.
        if f in ("five-pages.pdf", "sample.docx", "sample.xlsx") and (not can or (APP in default and others)):
            ok = False
    record("T1.6 Launch Services", "pass" if ok else "fail",
           "candidate for pdf/docx/xlsx; default only where it is the sole handler" if ok else "see rows", rows=rows)


def timing_runs(label, runs, cold, file=None):
    res = []
    for i in range(1, runs + 1):
        quit_app()
        time.sleep(1.0)
        if cold:
            sh("sudo purge", timeout=120)
            time.sleep(1.0)
        rc, out = drive("firstframe", APP, *([file] if file else []), f"{OUT}/timing", "--label", f"{label}-{i}", "--timeout", 30, timeout=70)
        try:
            j = json.load(open(f"{OUT}/timing/{label}-{i}.json"))
        except Exception:
            j = {"marks": {}, "error": out[-400:]}
        time.sleep(0.5)
        j["app"] = last_startup_block()
        res.append(j)
        if i > 2:
            for suffix in ("first-paint", "first-render", "settled", "first-page"):
                p = f"{OUT}/timing/{label}-{i}-{suffix}.png"
                if os.path.exists(p):
                    os.remove(p)
    quit_app()
    return res


@case("T2 startup")
def t2(runs):
    reset_state({"theme": "light"})
    first = timing_runs("first-launch", 1, cold=True)
    summary = {"first_launch": first[0]}
    sets = {"cold": timing_runs("cold", runs, cold=True), "warm": timing_runs("warm", runs, cold=False),
            "pdf-cold": timing_runs("pdf-cold", runs, cold=True, file=f"{FX}/five-pages.pdf"),
            "pdf-warm": timing_runs("pdf-warm", runs, cold=False, file=f"{FX}/five-pages.pdf")}
    for k, rs in sets.items():
        summary[k] = {
            "probe_window": stats([r["marks"].get("window") for r in rs]),
            "probe_first_render": stats([r["marks"].get("first_render") for r in rs]),
            "probe_first_page": stats([r["marks"].get("first_page") for r in rs]),
            "probe_process_start": stats([r["marks"].get("process_start") for r in rs]),
            "app_first_render": stats([r["app"].get("first-render") for r in rs]),
            "app_webview_ready": stats([r["app"].get("webview-ready") for r in rs]),
            "app_maui_built": stats([r["app"].get("maui-built") for r in rs]),
            "app_main": stats([r["app"].get("main") for r in rs]),
            "missing": sum(1 for r in rs if r["marks"].get("first_page" if k.startswith("pdf") else "first_render") is None),
        }
    # T2.3 launch with a file (Finder double-click): does the page appear at all?
    reset_state({"theme": "light"})
    lw = timing_runs("launch-with-pdf", 2, cold=False, file=f"{FX}/five-pages.pdf")
    summary["launch_with_pdf"] = [r["marks"] for r in lw]
    # T2.3 time to first page through the Open panel (from the panel's Open to the page on screen), warm app
    pages = []
    for i in range(1, runs + 1):
        reset_state({"theme": "light"})
        launch(settle=3)
        ok, ms = open_doc(f"{FX}/five-pages.pdf", settle=0.5, label=f"open-page-{i}")
        pages.append(ms)
        quit_app()
    summary["open_panel_first_page"] = stats(pages)
    with open(f"{OUT}/timing/summary.json", "w") as f:
        json.dump(summary, f, indent=1)
    missing = sum(v["missing"] for k, v in summary.items() if k in ("cold", "warm", "pdf-cold", "pdf-warm"))
    lwp = sum(1 for m in summary["launch_with_pdf"] if m.get("first_page"))
    record("T2 startup", "info" if missing == 0 else "fail",
           f"{missing} launches without a first frame; launch-with-PDF showed the page in {lwp}/2; "
           f"Open-panel first page in {summary['open_panel_first_page']['n'] if summary['open_panel_first_page'] else 0}/{runs}",
           summary={k: v for k, v in summary.items() if k != "first_launch"},
           first_launch=summary["first_launch"].get("marks"))


# ───────────────────────────── crash on quit (M-03) ─────────────────────────────

@case("T5.10 quit")
def t5_10():
    reset_state({"theme": "light"})
    ev = {}
    for how in ["cmd+q", "terminate"]:
        before = crash_reports()
        log_path = f"{OUT}/logs-quit-{how.replace('+', '')}.txt"
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        p = subprocess.Popen(["open", "-W", "--stdout", log_path, "--stderr", log_path, APP])
        window_up()
        time.sleep(4)
        if how == "cmd+q":
            drive("activate", NAME)
            time.sleep(0.5)
            drive("key", "cmd+q")
        else:
            drive("quit", NAME)
        try:
            p.wait(timeout=20)
        except subprocess.TimeoutExpired:
            pass
        time.sleep(4)
        new = sorted(set(crash_reports()) - set(before))
        ev[how] = {"new_crash_reports": new, "screen": screen(f"after-quit-{how.replace('+', '')}")}
        try:
            ev[how]["stdout_tail"] = open(log_path, errors="replace").read()[-12000:]
        except Exception:
            pass
        for n in new:
            shutil.copy(f"{DIAG}/{n}", f"{OUT}/logs-{n}")
        quit_app(force=True)
        sh(["osascript", "-e", 'tell application "System Events" to keystroke return'], timeout=10)  # dismiss "quit unexpectedly"
    crashed = [k for k, v in ev.items() if v["new_crash_reports"] or "Terminating app due to uncaught exception" in v.get("stdout_tail", "")
               or "Got a SIGABRT" in v.get("stdout_tail", "")]
    for k, v in ev.items():
        m = re.search(r"Terminating app due to uncaught exception '([^']+)'", v.get("stdout_tail", ""))
        if m:
            v["exception"] = m.group(1)
    record("T5.10 quit", "fail" if crashed else "pass", f"crash report written on quit via: {crashed}" if crashed else "clean quit both ways", **ev)


# ───────────────────────────── T3 look + menus ─────────────────────────────

@case("T3.7 menu bar")
def t3_7():
    reset_state({"theme": "light"})
    launch(settle=4)
    ok, _ = open_doc(f"{FX}/five-pages.pdf")
    menus = menu_dump("reader-pdf", live=True)
    tops = [m["title"] for m in menus]
    counts = {m["title"]: len([i for i in m.get("items", []) if i.get("title")]) for m in menus}
    expected = ["Chuvadi", "File", "Edit", "View", "Document", "Window", "Help"]
    bad = []
    if [t for t in tops if t != "Apple"] != expected:
        bad.append(f"menus {tops} ≠ {expected}")
    for m in ("File", "Document", "View"):
        if counts.get(m, 0) < 3:
            bad.append(f"{m} menu has {counts.get(m, 0)} items")
    if menu_by_title(menus, "Enter Full Screen"):
        bad.append("system 'Enter Full Screen' still in the menu (decision: Immersive ⌃⌘F replaces it)")
    if not find_menu_item(menus, lambda it: it.get("shortcut", "").endswith("⌘,")):
        bad.append("no Settings… ⌘, item")
    record("T3.7 menu bar", "pass" if not bad else "fail", "; ".join(bad) or "menus as designed", doc_opened=ok,
           menus=tops, item_counts=counts)
    # waiting longer and switching modes must not change the result if the rebuild were only late
    run_cmd("Mark mode")
    time.sleep(5)
    menus2 = menu_dump("reader-pdf-after-mark", live=True)
    counts2 = {m["title"]: len([i for i in m.get("items", []) if i.get("title")]) for m in menus2}
    record("T3.7d menu bar after mode switch + 5 s", "pass" if counts2.get("File", 0) >= 3 else "fail", f"item counts {counts2}")
    quit_app()


SECTIONS = ["Appearance", "Reading", "Saving", "Library", "Language", "Accessibility", "Shortcuts", "Kiosk", "Account", "About"]


@case("T3.1 screens light")
def t3_1():
    reset_state({"theme": "light"})
    launch(settle=4)
    ev = {"home": shot("light-home-first-run")}
    axdump("home-first-run")
    ok, _ = open_doc(f"{FX}/five-pages.pdf")
    ev["opened"] = ok
    ev["reader-read"] = shot("light-reader-read")
    reader = axdump("reader-read")
    texts = reader
    for mode in ["Mark", "Arrange", "Protect", "Read"]:
        press(f"{mode} ", contains=True)  # left bar "Mark 2" etc.
        time.sleep(2.5)
        ev[mode] = shot("light-reader-" + mode.lower())
        texts += axdump("reader-" + mode.lower())
    # Document ▾ menu and the View rail hover
    rc, o = press("Document")
    time.sleep(1.2)
    ev["document-menu"] = shot("light-reader-document-menu") + f" ({o[:60]})"
    texts += axdump("reader-document-menu")
    drive("key", "escape")
    drive("key", "cmd+k")
    time.sleep(1)
    ev["command-bar"] = shot("light-command-bar")
    texts += axdump("command-bar")
    drive("key", "escape")
    for target in ["Library", "Settings", "Home"]:
        press(target)
        time.sleep(2.5)
        ev[target] = shot("light-" + target.lower())
        if target == "Settings":
            texts += axdump("settings")
            for sec in SECTIONS:
                rc2, o2 = press(sec, contains=True, index=-1, click=True)
                time.sleep(1.2)
                ev["settings-" + sec] = shot("light-settings-" + sec.lower()) + f" ({o2[:70]})"
                t = axdump("settings-" + sec.lower())
                texts += t
                if sec == "About":
                    rc3, o3 = open_licences(True)
                    time.sleep(1.5)
                    ev["licences"] = shot("light-licences") + f" ({o3[:70]})"
                    lic = axdump("licences")
                    rc4, o4 = press(".NET runtime", contains=True, click=True)
                    time.sleep(1.5)
                    ev["licences-dotnet"] = shot("light-licences-dotnet") + f" ({o4[:70]})"
                    dot = axdump("licences-dotnet")
                    tabs = [x for x in ["Licence agreement", "Privacy", "notices", ".NET runtime"] if x.lower() in lic.lower()]
                    record("T1.10 Licences tabs", "pass" if ".NET runtime" in tabs and "Mono" in dot else "fail",
                           f"tabs found: {tabs}; Mono notices shown: {'Mono' in dot}")
    bad = sorted(set(l.strip()[:170] for l in texts.splitlines() if re.search(r"\bCtrl\b|\bF11\b|⌘Tab|⌘ Tab", l)))
    record("T3.7c no Ctrl / F11 / ⌘Tab labels in the Ui", "pass" if not bad else "fail",
           f"{len(bad)} AX texts" if bad else "none", lines=bad[:60])
    record("T3.1 screens light", "info", "screenshots", shots=ev)
    quit_app()


@case("T3.2 themes")
def t3_2():
    ev = {}
    for th in THEMES:
        reset_state({"theme": th})
        launch(settle=4)
        ev[th + "-home"] = shot(f"{th}-home")
        open_doc(f"{FX}/five-pages.pdf")
        ev[th + "-reader"] = shot(f"{th}-reader")
        press("Settings")
        time.sleep(2)
        press("Appearance", contains=True, index=-1, click=True)
        time.sleep(1.2)
        ev[th + "-settings"] = shot(f"{th}-settings")
        ev[th + "-kept"] = (read_settings() or {}).get("theme")
        quit_app()
    record("T3.2 themes", "info", "5 themes × home/reader/settings", shots=ev)


@case("T3.3 interface size")
def t3_3():
    ev = {}
    for pct in ["125", "150"]:
        reset_state({"theme": "light", "ui-scale": pct})
        launch(settle=4)
        open_doc(f"{FX}/five-pages.pdf")
        ev[pct] = shot(f"light-reader-scale{pct}")
        quit_app()
    record("T3.3 interface size", "info", "125 % and 150 %", shots=ev)


def top_crop(name, h=90):
    """Bytes of the top strip of a window capture (tabs live there; the clock does not)."""
    from struct import unpack
    p = f"{OUT}/shots/{name}.png"
    drive("capture", NAME, p)
    try:
        import zlib
        return open(p, "rb").read()  # fallback: whole file
    except Exception:
        return b""


@case("T4.0 keyboard reaches the app at launch")
def t4_0():
    reset_state({"theme": "light"})
    launch(settle=4)
    n0 = len(axdump("kbd-before").splitlines())
    drive("key", "cmd+k")
    time.sleep(1.5)
    t1 = axdump("kbd-after-cmdk")
    opened_without_click = len(t1.splitlines()) != n0 or "Find or do anything" in t1 and "AXTextField" in t1
    s1 = shot("kbd-after-cmdk-no-click")
    drive("key", "escape")
    time.sleep(0.5)
    w = window_up(5)
    m = re.search(r"\t(\d+),(\d+) (\d+)x(\d+)", w or "")
    if m:
        x, y, wd, ht = map(int, m.groups())
        drive("click", x + wd // 2, y + ht - 60)  # an empty spot low in the page
        time.sleep(0.8)
    drive("key", "cmd+k")
    time.sleep(1.5)
    t2 = axdump("kbd-after-click-cmdk")
    opened_after_click = len(t2.splitlines()) != n0
    s2 = shot("kbd-after-click-cmdk")
    drive("key", "escape")
    drive("key", "cmd+o")
    # the Open panel is its own window ("Open a document", layer 8) — counting only layer-0 windows was my bug until 10 Nov.
    # Poll for up to 10 s and record when it came (a fixed 2.5 s wait missed a slow panel on the Intel VM, 25 Dec).
    t0, panel, panel_at = time.time(), False, None
    while time.time() - t0 < 10:
        time.sleep(0.5)
        _, wins = drive("windows")
        if any(l.startswith(NAME + "\t") and "Open a document" in l for l in wins.splitlines()):
            panel, panel_at = True, round(time.time() - t0, 1)
            break
    sc = screen("kbd-after-cmdo")
    ev_focus = {"last_click": "an empty spot low in the page, then ⌘K and Esc, then ⌘O", "panel_after_s": panel_at}
    drive("key", "escape")
    record("T4.0 keyboard reaches the app at launch", "pass" if opened_without_click and panel else "fail",
           f"⌘K before any click opens the bar={opened_without_click}; after a click={opened_after_click}; ⌘O opens a panel={panel} (after {panel_at} s)",
           shots=[s1, s2, sc], windows=wins, **ev_focus)
    quit_app()


@case("T3.5 window + immersive + keys")
def t3_5():
    reset_state({"theme": "light"})
    launch(settle=4)
    ok, _ = open_doc(f"{FX}/five-pages.pdf")
    ok2, _ = open_doc(f"{FX}/second.pdf")
    ev = {"docs_opened": [ok, ok2]}
    _, ev["before"] = drive("winstate", NAME)
    # Immersive is an in-app mode on every platform (chrome hidden, "exit" button); ⌃⌘F is its Mac key.
    drive("key", "ctrl+cmd+f")
    time.sleep(2.5)
    ev["immersive-shot"] = shot("light-reader-immersive")
    ev["immersive_on_ctrl_cmd_f"] = find("exit", timeout=2)[0] == 0
    if not ev["immersive_on_ctrl_cmd_f"]:
        # seen once on 15-Intel (a7be951): Immersive on, page left as its "page 1" placeholder, no exit button, keys dead.
        # Keep what the process is doing (main-thread stack) and look again later to tell slow from stuck.
        os.makedirs(f"{OUT}/logs", exist_ok=True)
        pid = (pids() or [""])[0]
        sh(f"sample {pid} 3 -file {OUT}/logs/t3_5-stuck-sample.txt", timeout=60)
        _, cpu = sh(f"ps -o %cpu=,rss=,state= -p {pid}")
        ev["stuck_ps"] = cpu.strip()
        time.sleep(15)
        ev["stuck_shot_after_20s"] = shot("t3_5-stuck-after-20s")
        ev["stuck_exit_after_20s"] = find("exit", timeout=2)[0] == 0
        ev["stuck_ax_lines"] = len(axdump("t3_5-stuck").splitlines())
    drive("key", "escape")
    time.sleep(1.5)
    ev["escape_leaves"] = find("exit", timeout=1)[0] != 0
    if not ev["escape_leaves"]:
        press("exit")
        time.sleep(1.5)
    drive("key", "f11")
    time.sleep(2)
    ev["f11_enters"] = find("exit", timeout=1)[0] == 0
    if ev["f11_enters"]:
        press("exit")
        time.sleep(1.5)
    _, ev["window_after"] = drive("winstate", NAME)
    drive("activate", NAME)
    # Next tab: the Ui says ⌘Tab (macOS app switcher); try ⌃Tab, the Mac convention
    t_a = axdump("tabs-before")
    shot("tabs-before")
    drive("key", "ctrl+tab")
    time.sleep(1.5)
    t_b = axdump("tabs-after-ctrl-tab")
    shot("tabs-after-ctrl-tab")
    # the page counter / title in the top bar differs between five-pages.pdf (active last opened = second.pdf) and the other
    strip = lambda t: "\n".join(l for l in t.splitlines() if not re.search(r"\d{2}:\d{2}:\d{2}", l))
    ev["ctrl_tab_changed_screen"] = strip(t_a) != strip(t_b)
    # traffic lights
    press("Zoom")
    time.sleep(1.5)
    _, ev["zoomed"] = drive("winstate", NAME)
    rc, ev["green_label_when_zoomed"] = press("Exit full screen")
    time.sleep(1.5)
    press("Minimize")
    time.sleep(1.5)
    _, st = drive("winstate", NAME)
    ev["minimized"] = "minimized=true" in st
    drive("setwin", NAME, "minimized", "false")
    time.sleep(1)
    ev["dock"] = screen("screen-with-dock")
    record("T3.5 window + immersive + keys", "pass" if ev["immersive_on_ctrl_cmd_f"] and ev["escape_leaves"] and ev["minimized"] else "fail",
           f"⌃⌘F → Immersive={ev['immersive_on_ctrl_cmd_f']}; Esc leaves={ev['escape_leaves']}; F11 enters={ev['f11_enters']}; "
           f"minimise={ev['minimized']} (tab keys: see the M-08 case)", **ev)
    quit_app()


# ───────────────────────────── T4 function ─────────────────────────────

@case("T4.14 single instance")
def t4_14():
    reset_state({"theme": "light"})
    launch(settle=4)
    open_doc(f"{FX}/five-pages.pdf")
    p0 = pids()
    sh(["open", "-a", APP, f"{FX}/second.pdf", f"{FX}/third.pdf"])
    time.sleep(5)
    p1 = pids()
    txt = axdump("single-instance")
    tabs = [n for n in ["five-pages.pdf", "second.pdf", "third.pdf"] if n in txt]
    ok = len(p1) == 1 and p0 == p1 and len(tabs) == 3
    record("T4.14 single instance", "pass" if ok else "fail", f"processes {len(p1)}, tabs {tabs}",
           shot=shot("single-instance-3-tabs"))
    quit_app()


@case("T4.12 clipboard + T4.13 reveal")
def t4_12():
    reset_state({"theme": "light"})
    launch(settle=4)
    ok, _ = open_doc(f"{FX}/five-pages.pdf")
    sh("pbcopy < /dev/null")
    rc, o = menu("File", "Copy file path")
    time.sleep(1.5)
    _, pb = sh("pbpaste")
    good = pb.strip() in (f"{FX}/five-pages.pdf", os.path.realpath(f"{FX}/five-pages.pdf"))
    record("T4.12 copy file path (text clipboard)", "pass" if good else "fail", f"doc opened={ok}; pasteboard: {pb[:200]!r}")
    # image: Snapshot a region → copies PNG?
    menu("View", "Snapshot a region")
    time.sleep(1)
    w = window_up(5)
    m = re.search(r"\t(\d+),(\d+) (\d+)x(\d+)", w or "")
    if m:
        x, y, wd, ht = map(int, m.groups())
        cx, cy = x + wd // 2, y + ht // 2
        drive("drag", cx - 120, cy - 120, cx + 120, cy + 40)
        time.sleep(1.5)
        shot("snapshot-panel")
        press("Copy", contains=True, role="AXButton")
        time.sleep(1.5)
    _, types = drive("pasteboard", f"{OUT}/pasteboard")
    record("T4.12b snapshot → image clipboard", "info", types, shot=shot("after-snapshot"))
    menu("File", "Show in folder")
    time.sleep(4)
    _, sel = sh(["osascript", "-e", 'tell application "Finder" to get POSIX path of (item 1 of (get selection) as alias)'], timeout=20)
    drive("axdump", "Finder", f"{OUT}/ax/finder-after-reveal.txt", timeout=60)
    ok2 = sel.strip().endswith("five-pages.pdf")
    record("T4.13 Show in Finder", "pass" if ok2 else "fail", f"Finder selection: {sel[:200]!r}", screen=screen("finder-after-reveal"))
    sh(["osascript", "-e", 'tell application "Finder" to close every window'], timeout=15)
    quit_app()


def spool_files():
    _, out = sh("sudo ls /var/spool/cups")
    return set(x for x in out.split() if x.startswith("d"))


def cups_jobs():
    _, out = sh("lpstat -o ChvdTest; lpstat -W completed -o ChvdTest")
    return out


def check_printed(f, ev, phrase):
    _, kind = sh(["file", "-b", f])
    ev["kind"] = kind
    if "PDF" not in kind:
        return False
    _, fonts = sh(["pdffonts", f])
    _, imgs = sh(["pdfimages", "-list", f])
    _, text = sh(["pdftotext", f, "-"])
    _, info = sh(["pdfinfo", f])
    _, js = sh(f"qpdf --json '{f}'", timeout=60)
    img_lines = [l for l in imgs.splitlines()[2:] if l.strip()]
    ev.update(fonts=fonts, images=imgs, text=text[:500], info=info, live_annots=js.count('"/Annots"'), forms=js.count('"/AcroForm"'))
    return phrase in text and not img_lines and len(fonts.splitlines()) > 2


@case("T4.7 print vector")
def t4_7():
    reset_state({"theme": "light"})
    launch(settle=4)
    ok, _ = open_doc(f"{FX}/annotated.pdf")
    before = spool_files()
    ev = {"opened": ok}
    drive("key", "cmd+p")
    time.sleep(2)
    ev["card"] = shot("print-card")
    axdump("print-card")
    rc, ev["card-press"] = press("Print 2 pages", contains=True)
    time.sleep(4)
    ev["panel"] = screen("print-panel")
    axdump("print-panel")
    # Print to the paused test queue (ChvdTest): the job macOS submits stays in the CUPS spool as the PDF the
    # print system generated — the same document "Save as PDF" writes. The panel's Save sheet could not be driven
    # reliably from outside (local-network alert, M-22), so this is the check.
    _, ev["panel_printer"] = sh("defaults read org.cups.PrintingPrefs UseLastPrinter 2>&1; lpstat -d 2>&1")
    rc, ev["print-press"] = press("Print", role="AXButton", index=-1)
    time.sleep(3)
    # "Printing of jobs for this printer is stopped…" → Add to Printer keeps the job in the spool
    rc, ev["add-to-printer"] = press("Add to Printer", role="AXButton")
    time.sleep(10)
    ev["after-print"] = screen("print-after-print")
    new = sorted(spool_files() - before)
    ev["spool-new"] = new
    ev["jobs"] = cups_jobs()
    good = False
    if new:
        f = f"{OUT}/printed-annotated.pdf"
        sh(f"sudo cp /var/spool/cups/{new[-1]} '{f}' && sudo chmod 644 '{f}'")
        good = check_printed(f, ev, "marker-1")
        ev["flattened"] = ev.get("live_annots", 1) == 0 and ev.get("forms", 1) == 0
        good = good and ev["flattened"]
    record("T4.7 print vector", "pass" if good else "fail",
           "vector PDF reached CUPS: fonts, no images, text extractable" if good else "see evidence", **ev)
    quit_app()


@case("T4.8 print refused")
def t4_8():
    reset_state({"theme": "light"})
    launch(settle=4)
    ok, _ = open_doc(f"{FX}/noprint.pdf")
    jobs0 = spool_files()
    drive("key", "cmd+p")
    time.sleep(2)
    s1 = shot("noprint-card")
    txt = axdump("noprint-card")
    msg = "permissions don" in txt
    press("Print", role="AXButton", index=-1)
    time.sleep(4)
    s2 = screen("noprint-after-press")
    txt2 = axdump("noprint-after-press")
    panel = "AXSheet" in txt2
    jobs1 = spool_files()
    good = ok and msg and not panel and jobs0 == jobs1
    record("T4.8 print refused", "pass" if good else "fail",
           f"opened={ok}, message shown={msg}, native panel opened={panel}, new CUPS job={jobs0 != jobs1}", shots=[s1, s2])
    quit_app()


@case("T4.9 formats")
def t4_9():
    ev = {}
    for f, marker in [("sample.xlsx", "marker-xlsx"), ("sample.docx", "marker-docx"), ("notes.md", "marker-md"),
                      ("notes.txt", "marker-txt"), ("page.html", "marker-html"), ("ஆவணம்-tamil-name.pdf", "Page 1")]:
        reset_state({"theme": "light"})
        launch(settle=3)
        ok, _ = open_doc(f"{FX}/{f}", settle=5)
        nm = re.sub(r"[^a-z0-9.-]", "_", f.lower())
        ev[f] = {"opened": ok, "shot": shot("format-" + nm)}
        txt = axdump("format-" + nm)
        ev[f]["marker_in_ax"] = marker in txt
        if f == "sample.xlsx":
            press("Second sheet", contains=True)
            time.sleep(1.5)
            ev[f]["sheet2"] = "marker-xlsx" in axdump("format-xlsx-sheet2")
            ev[f]["sheet2_shot"] = shot("format-xlsx-sheet2")
            ev[f]["cells"] = [l.strip()[:120] for l in txt.splitlines() if re.search(r"1234|1,234|₹|3\.14|6\.28|Merged|2026", l)][:12]
        quit_app()
    bad = [k for k, v in ev.items() if not (v["opened"] and v["marker_in_ax"])]
    record("T4.9 formats", "pass" if not bad else "fail", f"not shown: {bad}" if bad else "all formats show their text", **ev)


@case("T4.6 passwords")
def t4_6():
    """Session A: right password straight away. Session B (AES-256 only): wrong, then right.
    Before each submit the harness presses "show" so the typed value is readable in the AX tree,
    then re-focuses the field and presses Return, so a failure can't be a lost keystroke."""
    ev = {}
    # In the full suite on macOS 26 keystrokes stopped reaching the field after the print cases; check whether some
    # process (a print or auth sheet) still holds Secure Event Input, and end it — testing only.
    holder = secure_input_holder()
    ev["secure_input_before"] = holder
    if holder and "Chuvadi" not in holder:
        sh(["sudo", "kill", holder.split()[0]])
        time.sleep(1)
        ev["secure_input_after_kill"] = secure_input_holder()

    def submit(tag, f, pw):
        r = {"focused": focus_field("Password to open")}
        press("show")
        time.sleep(0.6)
        focus_field("Password to open")
        for ch in pw:  # real key codes, one key at a time (unicode-string events did not reach the field)
            drive("key", ch)
            time.sleep(0.08)
        time.sleep(0.6)
        t = axdump(f"pw-{tag}-typed-" + f)
        r["typed_values"] = [l.strip()[:160] for l in t.splitlines() if "AXTextField" in l][:3]
        r["typed_ok"] = f'value="{pw}"' in t
        r["open_button"] = [l.strip()[:120] for l in t.splitlines() if 'AXButton desc="Open"' in l][:1]
        focus_field("Password to open")
        drive("key", "return")
        time.sleep(4)
        rt = axdump(f"pw-{tag}-" + f)
        r["messages"] = [l.strip()[:200] for l in rt.splitlines() if re.search(r"wrong|incorrect|doesn|password", l, re.I)][:4]
        r["shows_page"] = "marker-1" in rt or "Page 1 of five" in rt or "of 5" in rt
        r["ui_error"] = ui_error()
        r["shot"] = shot(f"pw-{tag}-" + f.replace(".", "_"))
        return r

    for f in ["aes256.pdf", "aes128.pdf", "rc4.pdf", "owner-only.pdf"]:
        reset_state({"theme": "light"})
        launch(settle=3)
        ok, _ = open_doc(f"{FX}/{f}", settle=4)
        txt = axdump("pw-" + f)
        field = "AXSecureTextField" in txt
        e = {"tab": ok, "prompt": field, "shot": shot("pw-" + f.replace(".", "_"))}
        if f == "owner-only.pdf":
            e["shows_page"] = "marker-1" in txt or "Page 1 of five" in txt
        elif field:
            e["right_first"] = submit("right", f, "user1")
        ev[f] = e
        quit_app()

    reset_state({"theme": "light"})
    launch(settle=3)
    open_doc(f"{FX}/aes256.pdf", settle=4)
    ev["aes256 wrong then right"] = {"wrong": submit("wrong", "aes256.pdf", "wrong"),
                                     "right": submit("right2", "aes256.pdf", "user1")}
    quit_app()

    bad = []
    for k in ("aes256.pdf", "aes128.pdf", "rc4.pdf"):
        r = ev[k].get("right_first") or {}
        if not ev[k].get("prompt") or not r.get("shows_page") or r.get("ui_error"):
            bad.append(k)
    seq = ev["aes256 wrong then right"]
    if seq["wrong"].get("ui_error") or seq["right"].get("ui_error") or not seq["right"].get("shows_page"):
        bad.append("aes256 wrong-then-right")
    if not ev["owner-only.pdf"].get("shows_page"):
        bad.append("owner-only.pdf")
    record("T4.6 passwords", "pass" if not bad else "fail", f"failed: {bad}" if bad else "prompt, wrong and right password", **ev)


# ───────────────────────────── T5 robustness ─────────────────────────────

@case("T5.1 damaged and hostile files")
def t5_1():
    ev = {}
    for f in ["damaged-truncated.pdf", "damaged-badxref.pdf", "damaged-garbage.pdf", "damaged-empty.pdf", "missing-part.docx"]:
        reset_state({"theme": "light"})
        launch(settle=3)
        ok, _ = open_doc(f"{FX}/{f}", settle=4)
        alive = bool(pids())
        e = {"alive": alive, "shot": shot("robust-" + f.replace(".", "_")) if alive else None}
        if alive:
            txt = axdump("robust-" + f)
            e["messages"] = [l.strip()[:220] for l in txt.splitlines() if re.search(r"could not|couldn|damaged|error|offset|startxref|expected", l, re.I)][:6]
        ev[f] = e
        quit_app()
    for f in ["bomb.docx", "far-cell.xlsx"]:
        reset_state({"theme": "light"})
        launch(settle=3)
        open_doc(f"{FX}/{f}", settle=1)
        peak = 0
        for _ in range(20):
            time.sleep(1)
            peak = max(peak, rss_mb() or 0)
        ok2, _ = open_doc(f"{FX}/five-pages.pdf", settle=4)
        ev[f] = {"peak_rss_mb_20s": peak, "alive": bool(pids()), "next_file_opened": ok2,
                 "shot": shot("hostile-" + f.replace(".", "_"))}
        quit_app(force=True)
    crashed = [k for k, v in ev.items() if not v.get("alive")]
    stuck = [k for k in ("bomb.docx", "far-cell.xlsx") if not ev[k]["next_file_opened"]]
    record("T5.1 damaged and hostile files", "fail" if crashed or stuck else "info",
           f"died on {crashed}; later open blocked after {stuck}", **ev)


@case("T5.3 large files")
def t5_3():
    ev = {}
    for f in ["heavy-vector.pdf", "many-pages.pdf"]:
        reset_state({"theme": "light"})
        launch(settle=3)
        ok, ms = open_doc(f"{FX}/{f}", settle=1, label="large-" + f)
        ev[f] = {"opened": ok, "first_page_ms": ms, "rss_mb": rss_mb(), "shot": shot("large-" + f.replace(".", "_"))}
        for _ in range(10):
            drive("key", "pagedown")
        time.sleep(2)
        ev[f]["after_scroll_rss_mb"] = rss_mb()
        ev[f]["after_scroll_shot"] = shot("large-scrolled-" + f.replace(".", "_"))
        quit_app()
    record("T5.3 large files", "info", "stand-ins (the 7.9 MB CAD PDF is not available here)", **ev)


@case("T5.4 many tabs")
def t5_4():
    reset_state({"theme": "light"})
    d = "/tmp/chvd-many"
    os.makedirs(d, exist_ok=True)
    launch(settle=3)
    r0 = rss_mb()
    opened = 0
    for i in range(1, 16):
        p = f"{d}/doc-{i:02d}.pdf"
        shutil.copy(f"{FX}/five-pages.pdf", p)
        ok, _ = open_doc(p, settle=1.5)
        opened += ok
    r1 = rss_mb()
    s = shot("many-tabs")
    quit_app()
    launch(settle=6)
    txt2 = axdump("many-tabs-restored")
    restored = sum(1 for i in range(1, 16) if f"doc-{i:02d}.pdf" in txt2)
    record("T5.4 many tabs", "pass" if opened == 15 else "fail",
           f"opened {opened}/15 through the panel, RSS {r0} → {r1} MB, restored after relaunch {restored}/15",
           shots=[s, shot("many-tabs-restored")])
    quit_app()


@case("T5.7 network use")
def t5_7():
    reset_state({"theme": "light"})
    launch(settle=3)
    open_doc(f"{FX}/page.html")
    open_doc(f"{FX}/links.pdf")
    conns = []
    for _ in range(8):
        p = pids()
        if p:
            _, out = sh(["lsof", "-nP", "-a", "-i", "-p", ",".join(map(str, p))])
            conns += [l for l in out.splitlines()[1:] if l.strip()]
        _, wk = sh("lsof -nP -i | grep -i -E 'WebContent|WebKit.Networking|com.apple.WebKit' || true")
        conns += [l for l in wk.splitlines() if l.strip()]
        time.sleep(1)
    uniq = sorted(set(conns))
    record("T5.7 network use", "pass" if not uniq else "fail",
           "no sockets from the app or its WebKit processes (incl. an HTML page with a remote image)" if not uniq else f"{len(uniq)} socket lines",
           lines=uniq[:40], shot=shot("html-remote-image"))
    quit_app()


@case("T5.8 locale")
def t5_8():
    ev = {}
    for loc in ["en_IN", "de_DE", "ta_IN"]:
        sh(["defaults", "write", "-g", "AppleLocale", loc])
        reset_state({"theme": "light"})
        launch(settle=3)
        open_doc(f"{FX}/sample.xlsx", settle=4)
        ev[loc] = {"shot": shot("locale-" + loc)}
        txt = axdump("locale-" + loc)
        ev[loc]["texts"] = [l.strip()[:160] for l in txt.splitlines() if re.search(r"\d{1,2}:\d{2}:\d{2}|1234|1,234|1\.234|3,14|3\.14|2026|₹", l)][:10]
        quit_app()
    sh(["defaults", "delete", "-g", "AppleLocale"])
    record("T5.8 locale", "info", "en_IN, de_DE, ta_IN — see texts", **ev)


@case("T5.9 fresh, upgrade, corrupt, read-only")
def t5_9():
    ev = {}
    reset_state({"theme": "dark", "ui-scale": "125"})
    launch(settle=5)
    ev["upgrade"] = {"shot": shot("upgrade-dark-125"), "settings_after": read_settings()}
    quit_app()
    reset_state()
    os.makedirs(STATE, exist_ok=True)
    open(f"{STATE}/settings.json", "w").write("{ not json")
    launch(settle=5)
    ev["corrupt"] = {"alive": bool(pids()), "shot": shot("corrupt-settings")}
    quit_app()
    ev["corrupt"]["file_after"] = open(f"{STATE}/settings.json").read()[:200]
    reset_state({"theme": "light"})
    os.chmod(STATE, 0o500)
    sh(["open", "-a", APP])
    w = window_up(20)
    time.sleep(4)
    ok = open_doc(f"{FX}/five-pages.pdf")[0] if pids() else False
    ev["readonly"] = {"window": bool(w), "alive": bool(pids()), "opened": ok, "shot": shot("readonly-state") if pids() else None}
    quit_app()
    os.chmod(STATE, 0o700)
    reset_state()
    launch(settle=5)
    txt = axdump("fresh-home")
    ev["fresh"] = {"shot": shot("fresh-home"),
                   "sample_data_present": [n for n in ["patient_chart.pdf", "aerb_submission.pdf", "consent_form.pdf", "IMCHRC"] if n in txt]}
    quit_app()
    record("T5.9 fresh, upgrade, corrupt, read-only", "pass" if ev["corrupt"]["alive"] and ev["readonly"]["alive"] else "fail",
           f"corrupt alive={ev['corrupt']['alive']}, read-only alive={ev['readonly']['alive']}, "
           f"sample data on a fresh install={ev['fresh']['sample_data_present']} (D-94 H-12)", **ev)


@case("T4.15 folders")
def t4_15():
    reset_state({"theme": "light"})
    marker = "/tmp/chvd-t415-marker"
    open(marker, "w").write("x")
    time.sleep(1)
    launch(settle=3)
    open_doc(f"{FX}/five-pages.pdf")
    quit_app()
    _, newer = sh(f"find {HOME}/Library {HOME}/Documents {HOME}/.config /tmp -newer {marker} -type f 2>/dev/null | grep -i -E 'chuvadi|sthraas' | head -80", timeout=180)
    in_config = os.path.exists(f"{HOME}/.config/Chuvadi")
    record("T4.15 folders", "pass" if not in_config else "fail", f"~/.config/Chuvadi exists={in_config}", files=newer.splitlines())


@case("T5.5 low memory")
def t5_5():
    reset_state({"theme": "light"})
    launch(settle=3)
    open_doc(f"{FX}/many-pages.pdf")
    p = subprocess.Popen(["sudo", "memory_pressure", "-S", "-l", "critical"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    time.sleep(12)
    ok, _ = open_doc(f"{FX}/heavy-vector.pdf")
    alive = bool(pids())
    s = shot("low-memory") if alive else None
    p.terminate()
    sh("sudo pkill memory_pressure")
    record("T5.5 low memory", "pass" if alive and ok else "fail", f"alive={alive}, opened under pressure={ok}", shot=s, rss=rss_mb())
    quit_app()


def ax_paths(text, pattern):
    """Lines of an AX dump that match `pattern`, each with its role and the path of its ancestors (from indentation)."""
    out, stack = [], []
    for line in text.splitlines():
        if not line.strip():
            continue
        ind = len(line) - len(line.lstrip(" "))
        stack = [(i, l) for i, l in stack if i < ind]
        if re.search(pattern, line):
            path = " › ".join(re.sub(r"\s*@.*$", "", l.strip())[:60] for _, l in stack[-5:])
            out.append({"element": re.sub(r"\s*@.*$", "", line.strip())[:160], "role": line.strip().split(" ")[0], "path": path})
        stack.append((ind, line))
    return out


@case("M-08/M-09/M-10 shared patch")
def m_shared():
    reset_state({"theme": "light"})
    launch(settle=4)
    open_doc(f"{FX}/five-pages.pdf")
    open_doc(f"{FX}/many-pages.pdf")  # different page count, so the status bar says which tab is active
    ev = {}
    t = axdump("shared-reader")
    status = lambda tx: [l.strip()[:120] for l in tx.splitlines() if re.search(r"page \d+ of \d+", l)][:2]
    ev["status_before"] = status(t)
    ev["shot_before"] = shot("tabkeys-0-before")
    drive("activate", NAME)
    time.sleep(0.6)

    def which(tag):
        st = status(axdump("tabkeys-" + tag))
        shot("tabkeys-" + tag)
        j = " ".join(st)
        return "many" if "of 500" in j else ("five" if "of 5" in j else "?" + j[:60])

    # Two tabs: 1 = five-pages, 2 = many-pages (active). Each key must land exactly where a person expects, in two
    # states: A as the app stands after opening files (no first responder), B after a click on the page (page focused).
    seq = [("ctrl+tab", "five"), ("ctrl+shift+tab", "many"), ("cmd+1", "five"), ("cmd+2", "many")]
    ev["tabkeys"] = {}
    for state in ("A-as-opened", "B-page-clicked"):
        if state.startswith("B"):
            w = window_up(3)
            m = re.search(r"\t(\d+),(\d+) (\d+)x(\d+)", w or "")
            if m:
                x, y, wd, ht = map(int, m.groups())
                drive("click", x + wd // 2, y + ht // 2)
                time.sleep(0.8)
        r = {"focused": drive("focused", NAME)[1][:120], "start": which(state + "-start")}
        for key, want in seq:
            drive("key", key)
            time.sleep(2)
            got = which(f"{state}-{key.replace('+', '-')}")
            r[key] = {"want": want, "got": got, "ok": got == want}
        ev["tabkeys"][state] = r
    ev["tabkeys_failed"] = [f"{st}: {k} → {v['got']} (want {v['want']})" for st, r in ev["tabkeys"].items()
                            for k, v in r.items() if isinstance(v, dict) and not v["ok"]]
    ev["m08_ctrl_tab_switches"] = not ev["tabkeys_failed"]
    # M-09: every Immersive / F11 mention in the Reader (View rail included)
    ev["m09_reader_immersive"] = ax_paths(t, r"Immersive|F11")
    # hover the View rail's Immersive button so a tooltip, if any, is in the tree too
    rc, o = find("Immersive", contains=True, timeout=2)
    m = re.search(r"@(-?\d+),(-?\d+) (\d+)x(\d+)", o)
    if m:
        x, y, w, h = map(int, m.groups())
        drive("move", x + w // 2, y + h // 2)
        time.sleep(1.5)
        ev["m09_hover"] = ax_paths(axdump("shared-immersive-hover"), r"Immersive|F11|⌃⌘F")
        ev["m09_hover_shot"] = shot("shared-immersive-hover")
    # M-10: traffic-light labels, before and after Zoom
    lights = lambda tx: [l.strip()[:90] for l in tx.splitlines() if re.search(r'desc="(Close|Minimize|Zoom|Exit full screen|Enter full screen|Full screen)"', l)][:4]
    ev["m10_lights_before"] = lights(t)
    press("Zoom")
    time.sleep(1.5)
    ev["m10_lights_zoomed"] = lights(axdump("shared-zoomed"))
    press("Zoom")
    time.sleep(1)
    # M-08 / M-09 in Settings › Shortcuts
    press("Settings")
    time.sleep(2)
    press("Shortcuts", role="AXButton", click=True)
    time.sleep(2.5)
    sc = axdump("shared-shortcuts")
    ev["on_shortcuts_screen"] = "Next / previous tab" in sc
    ev["shortcuts_shot"] = shot("shared-shortcuts")
    ev["shortcuts_lines"] = ax_paths(sc, r"Immersive|tab|Tab|F11|Ctrl|⌃")[:30]
    ev["shortcuts_bad"] = [x for x in ev["shortcuts_lines"] if re.search(r"F11|⌘Tab|⌘ Tab|\bCtrl\b", x["element"])]
    ev["m09_bad"] = [x for x in ev["m09_reader_immersive"] + ev.get("m09_hover", []) if "F11" in x["element"]]
    ev["m10_ok"] = any('"Zoom"' in l for l in ev["m10_lights_zoomed"]) and not any("full screen" in l for l in ev["m10_lights_zoomed"])
    ok = ev["m08_ctrl_tab_switches"] and ev["on_shortcuts_screen"] and not ev["shortcuts_bad"] and not ev["m09_bad"] and ev["m10_ok"]
    record("M-08/M-09/M-10 shared patch", "pass" if ok else "fail",
           f"tab keys (⌃Tab, ⌃⇧Tab, ⌘1, ⌘2 in two focus states) all right={ev['m08_ctrl_tab_switches']} {ev['tabkeys_failed']}; Shortcuts screen={ev['on_shortcuts_screen']}; F11 left={len(ev['m09_bad'])}; bad shortcut labels={len(ev['shortcuts_bad'])}; green light when zoomed={ev['m10_lights_zoomed']}", **ev)
    quit_app()


@case("T4.0d ⌘O in several states")
def t4_0d():
    """T4.0 failed twice on 15-Intel in the full suite (Esc then ⌘O with no pause, Library behind). Which state is it?"""
    def panel_now(wait=2.5):
        time.sleep(wait)
        _, wins = drive("windows")
        up = any(l.startswith(NAME + "\t") and "Open a document" in l for l in wins.splitlines())
        if up:
            drive("key", "escape")
            time.sleep(1.2)
        return up
    reset_state({"theme": "light"})
    launch(settle=4)
    ev = {}
    drive("key", "cmd+o"); ev["home"] = panel_now()
    press("Library"); time.sleep(1.5)
    drive("key", "cmd+o"); ev["library"] = panel_now()
    drive("key", "cmd+k"); time.sleep(1.5); drive("key", "escape"); time.sleep(1.0)
    drive("key", "cmd+o"); ev["cmdk_esc_wait_1s"] = panel_now()
    drive("key", "cmd+k"); time.sleep(1.5); drive("key", "escape")
    drive("key", "cmd+o"); ev["cmdk_esc_no_wait"] = panel_now()
    ev["shot_no_wait"] = shot("cmdo-after-esc-no-wait")
    if not ev["cmdk_esc_no_wait"]:
        drive("key", "cmd+o"); ev["cmdk_esc_no_wait_second_press"] = panel_now()
    drive("key", "cmd+k"); time.sleep(1.5)
    drive("key", "cmd+o"); ev["while_cmdk_open"] = panel_now()
    ev["shot_while_open"] = shot("cmdo-while-cmdk-open")
    drive("key", "escape")
    bad = [k for k in ("home", "library", "cmdk_esc_wait_1s", "cmdk_esc_no_wait") if not ev[k]]
    record("T4.0d ⌘O in several states", "fail" if bad else "pass", f"no panel in: {bad}; all: " + str({k: v for k, v in ev.items() if isinstance(v, bool)}), **ev)
    quit_app()


@case("P25 files from Finder (cold, several at once, Word)")
def p25():
    """Foundation patch 25: cold open goes straight into the Reader; several files at once all become tabs."""
    ev, bad = {}, []

    def tabs_in(txt, names):
        return [n for n in names if n in txt]

    # (a) cold start, Open With one PDF
    reset_state({"theme": "light"})
    quit_app()
    launch(f"{FX}/five-pages.pdf", settle=0.5)
    ev["a_early_shot"] = shot("p25-a-cold-one-early")
    time.sleep(6)
    drive("activate", NAME)
    t = axdump("p25-a-cold-one")
    for _ in range(5):  # the accessibility tree of a just-launched window can be empty for a few seconds
        if len(t.splitlines()) > 20:
            break
        time.sleep(2)
        t = axdump("p25-a-cold-one")
    ev["a"] = {"tab": "five-pages.pdf" in t, "page": bool(re.search(r"page \d+ of 5|of 5", t)), "home_showing": "Open a document to begin" in t,
               "error": ui_error(), "procs": len(pids()), "shot": shot("p25-a-cold-one")}
    if not (ev["a"]["tab"] and ev["a"]["page"] and not ev["a"]["error"] and ev["a"]["procs"] == 1):
        bad.append("cold start with one PDF")
    quit_app()

    # (b) cold start with four files at once, one of them Word
    four = ["five-pages.pdf", "second.pdf", "third.pdf", "sample.docx"]
    reset_state({"theme": "light"})
    launch(*[f"{FX}/{n}" for n in four], settle=10)
    t = axdump("p25-b-cold-four")
    got = tabs_in(t, four)
    ev["b"] = {"tabs": got, "error": ui_error(), "procs": len(pids()), "shot": shot("p25-b-cold-four")}
    if len(got) != 4 or ev["b"]["error"] or ev["b"]["procs"] != 1:
        bad.append(f"cold start with four files (tabs {got})")

    # (c) six more while running, in one go
    six = ["many-pages.pdf", "annotated.pdf", "sample.xlsx", "notes.md", "notes.txt", "page.html"]
    sh(["open", "-a", APP, *[f"{FX}/{n}" for n in six]])
    time.sleep(12)
    t = axdump("p25-c-six-more")
    got = tabs_in(t, four + six)
    ev["c"] = {"tabs": got, "missing": [n for n in four + six if n not in got], "error": ui_error(), "procs": len(pids()),
               "shot": shot("p25-c-six-more")}
    if len(got) != 10 or ev["c"]["error"] or ev["c"]["procs"] != 1:
        bad.append(f"six more while running (missing {ev['c']['missing']})")
    # tab order as shown (left to right), against the order the files were handed over
    def strip_order(txt, names):
        pos = {}
        for l in txt.splitlines():
            m = re.search(r'AXStaticText desc="([^"]+)" @(-?\d+),', l)
            if m and m.group(1) in names and m.group(1) not in pos:
                pos[m.group(1)] = int(m.group(2))
        return sorted(pos, key=pos.get)
    order = strip_order(t, four + six)
    ev["c"]["order_shown"] = order
    name_key = lambda n: (os.path.splitext(n)[0].lower(), os.path.splitext(n)[1].lower())
    ev["c"]["order_given"] = four + six
    ev["c"]["order_expected_m24"] = sorted(four, key=name_key) + sorted(six, key=name_key)  # each batch in Finder's Name order
    ev["c"]["order_kept"] = order == ev["c"]["order_expected_m24"]
    if not ev["c"]["order_kept"]:
        bad.append(f"M-24 tab order: shown {order}")
    # the tab keys still land right with ten tabs: ⌘n for the position of many-pages.pdf → "of 500"
    if "many-pages.pdf" in order and order.index("many-pages.pdf") < 9:
        n = order.index("many-pages.pdf") + 1
        drive("key", "cmd+1" if n != 1 else "cmd+2")
        time.sleep(1.5)
        drive("key", f"cmd+{n}")
        time.sleep(2)
        t = axdump("p25-c-cmdn")
        ev["c"]["cmd_n"] = n
        ev["c"]["cmd_n_lands_on_many_pages"] = "of 500" in " ".join(l for l in t.splitlines() if re.search(r"page \d+ of \d+", l))
        ev["c"]["cmd_n_shot"] = shot("p25-c-cmdn")
        if not ev["c"]["cmd_n_lands_on_many_pages"]:
            bad.append(f"⌘{n} with ten tabs")
    quit_app()

    # (d) Word file on a cold start
    reset_state({"theme": "light"})
    launch(f"{FX}/sample.docx", settle=8)
    t = axdump("p25-d-word")
    ev["d"] = {"tab": "sample.docx" in t, "text": "marker-docx" in t, "error": ui_error(), "shot": shot("p25-d-word"),
               "notes": [l.strip()[:200] for l in t.splitlines() if re.search(r"skipp|not shown|left out|couldn", l, re.I)][:5]}
    if not (ev["d"]["tab"] and ev["d"]["text"] and not ev["d"]["error"]):
        bad.append("Word file on a cold start")
    quit_app()
    record("P25 files from Finder (cold, several at once, Word)", "fail" if bad else "pass",
           f"failed: {bad}" if bad else f"cold one → Reader; cold four → 4 tabs; six more → 10 tabs; each batch in name order (M-24)={ev['c']['order_kept']}; ⌘n lands right={ev['c'].get('cmd_n_lands_on_many_pages')}; Word shows its text", **ev)


def zoom_percent(tag):
    t = axdump(tag)
    L = t.splitlines()
    for i, l in enumerate(L):
        if 'AXStaticText desc="%"' in l:
            for j in range(i - 1, max(0, i - 4), -1):
                m = re.search(r'desc="(\d+)"', L[j])
                if m:
                    return int(m.group(1))
    return None


def main_centre():
    rc, o = find("main", timeout=3)
    w = window_up(3)
    m = re.search(r"\t(\d+),(\d+) (\d+)x(\d+)", w or "")
    x, y, wd, ht = map(int, m.groups())
    return x + wd // 2 - 20, y + ht // 2, (x, y, wd, ht)


@case("P26 rotated page, Excel grid, pinch")
def p26():
    ev, bad = {}, []
    # ── a /Rotate 90 page: view, mark, save, print ────────────────────────────────────────────
    work = f"{FX}/rotated-work.pdf"
    shutil.copy(f"{FX}/rotated.pdf", work)
    reset_state({"theme": "light"})
    launch(settle=4)
    ok, _ = open_doc(work, settle=4)
    r = {"opened": ok, "view_shot": shot("p26-rotated-view")}
    t = axdump("p26-rotated-view")
    r["error"] = ui_error()
    press("Mark 2")
    time.sleep(1.5)
    rc, o = rail_press("Rectangle")  # a real click on the icon (an Accessibility press misfires on macOS 26: M-34)
    r["tool_press"] = o[:100]
    time.sleep(1)
    cx, cy, win = main_centre()
    r["window"] = win
    # In Mark mode at this window size the page sits at window (378,213)–(812,520). Drag well inside it.
    r["drag_window"] = [480, 300, 600, 400]
    r["drag_screen"] = [win[0] + 480, win[1] + 300, win[0] + 600, win[1] + 400]
    # /Rotate 90: across the screen = up the page's y (842), down the screen = along its x (595)
    r["expected_rect_approx"] = [round((300 - 213) / 307 * 595), round((480 - 378) / 434 * 842),
                                 round((400 - 213) / 307 * 595), round((600 - 378) / 434 * 842)]
    drive("drag", *r["drag_screen"])
    time.sleep(1.5)
    r["marked_shot"] = shot("p26-rotated-marked")
    r["status_after_mark"] = [re.sub(r"\s*@.*$", "", l.strip())[:120] for l in axdump("p26-rotated-marked").splitlines() if re.search(r"shape|unsaved", l)][:3]
    rc, o = rail_press("Save")
    r["save_press"] = o[:100]
    time.sleep(4)
    r["after_save_shot"] = shot("p26-rotated-after-save")
    r["after_save_windows"] = [l for l in drive("windows")[1].splitlines() if l.startswith(NAME)]
    shutil.copy(work, f"{OUT}/p26-rotated-saved.pdf")
    _, js = sh(f"qpdf --json '{work}'", timeout=60)
    try:
        objs = json.loads(js)["qpdf"][1]
        sq = [v["value"] for v in objs.values() if isinstance(v.get("value"), dict) and v["value"].get("/Subtype") == "/Square"]
        r["squares"] = [{"Rect": q.get("/Rect"), "has_AP": "/AP" in q} for q in sq]
        pages = [v["value"] for v in objs.values() if isinstance(v.get("value"), dict) and v["value"].get("/Type") == "/Page"]
        r["page_rotate"] = [pg.get("/Rotate") for pg in pages]
    except Exception as e:  # noqa
        r["qpdf_error"] = str(e)[:200]
    r["new_square_saved"] = len(r.get("squares", [])) >= 2  # the fixture has one Square already
    exp = r["expected_rect_approx"]
    r["new_square_where_expected"] = any(
        q["Rect"] and all(abs(float(a) - b) <= 25 for a, b in zip(sorted(map(float, q["Rect"][0::2])) + sorted(map(float, q["Rect"][1::2])),
                                                                 sorted(exp[0::2]) + sorted(exp[1::2])))
        for q in r.get("squares", []) if q["Rect"] != [100, 600, 260, 680])
    # reopen-free check on screen: the saved mark must still sit where it was drawn
    r["after_save_status"] = [re.sub(r"\s*@.*$", "", l.strip())[:120] for l in axdump("p26-rotated-saved").splitlines() if re.search(r"shape|saved", l)][:3]
    # print it
    before = spool_files()
    drive("key", "cmd+p")
    time.sleep(2)
    r["print_card"] = shot("p26-rotated-print-card")
    rc, r["card_press"] = press("Print 2 pages", contains=True)
    time.sleep(4)
    r["panel"] = screen("p26-rotated-print-panel")
    press("Print", role="AXButton", index=-1)
    time.sleep(3)
    press("Add to Printer", role="AXButton")
    time.sleep(10)
    new = sorted(spool_files() - before)
    r["spool_new"] = new
    if new:
        f = f"{OUT}/p26-rotated-printed.pdf"
        sh(f"sudo cp /var/spool/cups/{new[-1]} '{f}' && sudo chmod 644 '{f}'")
        pr = {}
        r["print_vector"] = check_printed(f, pr, "marker-1")
        r["print_text"] = pr.get("text", "")[:200]
        r["print_has_page_text"] = "marker-1" in pr.get("text", "")
        r["print_info"] = [l for l in pr.get("info", "").splitlines() if re.search(r"Page size|Page rot|Pages", l)]
        r["print_images"] = pr.get("images", "")[:300]
        r["print_live_annots"] = pr.get("live_annots")
        sh(f"pdftoppm -r 50 -png '{f}' '{OUT}/shots/p26-rotated-printed'")
    else:
        r["print_vector"] = False
    quit_app()
    ev["rotated"] = r
    r["mark_drawn"] = any("1 shape" in x for x in r.get("status_after_mark", []))
    if not (ok and not r["error"] and r["mark_drawn"] and r["print_vector"] and r.get("print_has_page_text")):
        bad.append(f"rotated page (mark drawn={r['mark_drawn']}, print vector={r['print_vector']}, page text on paper={r.get('print_has_page_text')})")

    # ── control: the same mark on an unrotated page (does a mark land under the pointer at all?) ──
    ctl = f"{FX}/mark-control.pdf"
    shutil.copy(f"{FX}/five-pages.pdf", ctl)
    reset_state({"theme": "light"})
    launch(settle=4)
    open_doc(ctl, settle=4)
    press("Mark 2")
    time.sleep(1.5)
    pointer_at_press = drive("mouseat")[1].strip()
    rails_at_press = {n: [(lab, bw) for _, lab, _, _, bw, _, _, _ in v if lab == "Rectangle"] for n, v in rail_groups(axdump("p26-control-at-press")).items()}
    shot_at_press = shot("p26-control-at-press")
    press("Rectangle", role="AXButton")
    time.sleep(1)
    _, _, win = main_centre()
    k = {"window": win, "drag_window": [450, 200, 570, 300], "zoom": zoom_percent("p26-control-zoom"),
         "pointer_at_press": pointer_at_press, "rectangle_frame_at_press": rails_at_press, "shot_at_press": shot_at_press}
    # diagnostic (14 Dec): on macOS 26 this control draws nothing while a rail flyout is open — record the rails first
    k["before_shot"] = shot("p26-control-before-drag")
    k["rails_before"] = {n: len(v) for n, v in rail_groups(axdump("p26-control-before-drag")).items()}
    drive("drag", win[0] + 450, win[1] + 200, win[0] + 570, win[1] + 300)
    time.sleep(1.5)
    k["marked_shot"] = shot("p26-control-marked")
    k["status_after_mark"] = [l.strip()[:90] for l in axdump("p26-control-marked").splitlines() if "shape" in l][:3]
    press("Save", role="AXButton")
    time.sleep(4)
    k["saved_shot"] = shot("p26-control-saved")
    shutil.copy(ctl, f"{OUT}/p26-control-saved.pdf")
    _, q = sh(f"qpdf --qdf --object-streams=disable '{ctl}' - | strings | grep -E ' re$' | tail -3", timeout=60)
    k["rects_in_file"] = q.strip().splitlines()
    quit_app()
    # diagnostic variant: the same drag after parking the pointer on the status line (no rail open), no Save press
    ctl2 = f"{FX}/mark-control-parked.pdf"
    shutil.copy(f"{FX}/five-pages.pdf", ctl2)
    reset_state({"theme": "light"})
    launch(settle=4)
    open_doc(ctl2, settle=4)
    press("Mark 2")
    time.sleep(1.5)
    press("Rectangle", role="AXButton")
    time.sleep(1)
    park()
    k["parked_before_shot"] = shot("p26-control-parked-before")
    drive("drag", win[0] + 450, win[1] + 200, win[0] + 570, win[1] + 300)
    time.sleep(1.5)
    k["parked_marked_shot"] = shot("p26-control-parked-marked")
    k["parked_status"] = [l.strip()[:90] for l in axdump("p26-control-parked").splitlines() if "shape" in l][:3]
    quit_app()
    ev["mark_control"] = k

    # ── Excel: formats, Find on value and on shown text, hidden sheet ─────────────────────────
    reset_state({"theme": "light"})
    launch(settle=4)
    ok, _ = open_doc(f"{FX}/formats.xlsx", settle=5)
    t = axdump("p26-xlsx")
    x = {"opened": ok, "shot": shot("p26-xlsx"), "error": ui_error(),
         "cells": [l.strip()[:110] for l in t.splitlines() if re.search(r"1234|1,234|₹|3\.14|6\.28|Merged|2026|46334|A4\*2", l)][:14],
         "sheet_tabs": [re.sub(r"\s*@.*$", "", l.strip())[:120] for l in t.splitlines() if re.search(r"Charges|Second sheet|Hidden notes|sheets\"", l)][:8]}
    x["hidden_sheet_listed"] = "Hidden notes" in t
    x["currency_as_file_holds"] = bool(re.search(r"₹1,234\.50", t))
    fields = lambda tx: [re.sub(r"\s*@.*$", "", l.strip())[:120] for l in tx.splitlines() if "AXTextField" in l or "AXSearchField" in l]
    base_fields = fields(t)
    # does the ⌘F key open Find here (no click on the page first)?
    drive("key", "cmd+f")
    time.sleep(1.5)
    kt = axdump("p26-xlsx-cmdf")
    x["cmd_f_key_new_fields"] = [f for f in fields(kt) if f not in base_fields]
    x["cmd_f_key_shot"] = shot("p26-xlsx-cmdf")
    drive("key", "escape")
    time.sleep(0.8)
    for tag, needle in (("value", "1234"), ("shown", "50"), ("absent", "7777")):  # "50" is only in the shown text ₹1,234.50
        rc, o = press("Find ⌘F", role="AXButton", click=True)
        time.sleep(1.5)
        ft0 = axdump(f"p26-xlsx-find-{tag}-open")
        x[f"find_{tag}_fields"] = [f for f in fields(ft0) if f not in base_fields]
        m = re.search(r'AXTextField value="Find in Excel…" @(-?\d+),(-?\d+) (\d+)x(\d+)', ft0)
        if m:
            fx, fy, fw, fh = map(int, m.groups())
            drive("click", fx + fw // 2, fy + fh // 2)
            time.sleep(0.5)
        drive("key", "cmd+a")
        for ch in needle:
            drive("key", ch)
            time.sleep(0.08)
        time.sleep(0.5)
        drive("key", "return")
        time.sleep(2)
        ft = axdump(f"p26-xlsx-find-{tag}")
        x[f"find_{tag}"] = [re.sub(r"\s*@.*$", "", l.strip())[:140] for l in ft.splitlines() if l not in t and "AXStaticText" in l][:8]
        x[f"find_{tag}_shot"] = shot(f"p26-xlsx-find-{tag}")
        drive("key", "escape")
        time.sleep(0.8)
    # D-214 / B-40 (patch 36): off by default the workbook shows as Excel does, the hidden sheet is not listed;
    # "Show hidden rows, columns and sheets" lists it, dimmed, and it opens view-only.
    # the View rail's eye button: its label overflows the 54 px rail, so a click at the frame's centre misses it;
    # click near its left edge instead
    # the rail's label slides out on hover (the frame moves left), so hover first, let it settle, find it again,
    # then click the icon, which stays where it was in the rail
    mm = None
    rc, o = find("Show hidden rows, columns and sheets", timeout=3)
    m0 = re.search(r"@(-?\d+),(-?\d+) (\d+)x(\d+)", o)
    if m0:
        bx, by, bw, bh = map(int, m0.groups())
        drive("move", bx + 18, by + bh // 2)
        time.sleep(1.5)
        rc, o = find("Show hidden rows, columns and sheets", timeout=3)
        mm = re.search(r"@(-?\d+),(-?\d+) (\d+)x(\d+)", o)
        if mm:
            bx, by, bw, bh = map(int, mm.groups())
            x["show_hidden_frame"] = [bx, by, bw, bh]
            ix, iy = int(m0.group(1)) + 18, int(m0.group(2)) + int(m0.group(4)) // 2   # the icon stays in the rail
            x["show_hidden_click"] = [ix, iy]
            drive("click", ix, iy)
    x["show_hidden_pressed"] = bool(mm)
    time.sleep(3)
    st = axdump("p26-xlsx-show-hidden")
    x["hidden_listed_when_shown"] = "Hidden notes" in st
    x["after_first_click_frame"] = (re.search(r'desc="Show hidden rows, columns and sheets" @(-?\d+),(-?\d+) (\d+)x(\d+)', st) or [None])[0]
    if not x["hidden_listed_when_shown"]:
        # 15-Intel: the first click only opened the rail (as a tap does on a touch screen); a second click on the
        # opened item acts. Recorded, so the first-click behaviour can be reported on its own.
        x["first_click_only_opened_rail"] = True
        x["first_click_shot"] = shot("p26-xlsx-first-click")
        m2 = re.search(r'desc="Show hidden rows, columns and sheets" @(-?\d+),(-?\d+) (\d+)x(\d+)', st)
        if m2:
            bx, by, bw, bh = map(int, m2.groups())
            x["second_click"] = [bx + 18, by + bh // 2]
            drive("click", bx + 18, by + bh // 2)
            time.sleep(3)
            st = axdump("p26-xlsx-show-hidden-2")
            x["hidden_listed_when_shown"] = "Hidden notes" in st
    rc, o = press("Hidden notes", contains=True, click=True)
    time.sleep(1.5)
    ht = axdump("p26-xlsx-hidden")
    x["hidden_sheet_opens"] = "marker-hidden" in ht
    x["hidden_shot"] = shot("p26-xlsx-hidden")
    quit_app()
    ev["xlsx"] = x
    if not (ok and not x["error"] and x["currency_as_file_holds"] and not x["hidden_sheet_listed"] and x["hidden_listed_when_shown"]):
        bad.append(f"Excel (currency shown={x['currency_as_file_holds']}, hidden sheet listed by default={x['hidden_sheet_listed']} (should be no), "
                   f"listed with Show hidden={x['hidden_listed_when_shown']})")

    # ── zoom by wheel + Ctrl (real events), and a synthetic trackpad pinch ────────────────────
    reset_state({"theme": "light"})
    launch(settle=4)
    open_doc(f"{FX}/five-pages.pdf", settle=4)
    cx, cy, _ = main_centre()
    z = {"start": zoom_percent("p26-zoom-0")}
    drive("scroll", cx, cy, -4, "--ctrl")
    time.sleep(1.5)
    z["after_ctrl_wheel_up"] = zoom_percent("p26-zoom-1")
    drive("scroll", cx, cy, 4, "--ctrl")
    time.sleep(1.5)
    z["after_ctrl_wheel_down"] = zoom_percent("p26-zoom-2")
    _, z["pinch_out"] = drive("pinch", cx, cy, 0.6)
    time.sleep(1.5)
    z["after_pinch_in_gesture"] = zoom_percent("p26-zoom-3")
    drive("pinch", cx, cy, -0.4)
    time.sleep(1.5)
    z["after_pinch_out_gesture"] = zoom_percent("p26-zoom-4")
    z["shot"] = shot("p26-zoom")
    z["ctrl_wheel_zooms"] = None not in (z["start"], z["after_ctrl_wheel_up"]) and z["after_ctrl_wheel_up"] != z["start"]
    z["synthetic_pinch_zooms"] = None not in (z["after_ctrl_wheel_down"], z["after_pinch_in_gesture"]) and z["after_pinch_in_gesture"] != z["after_ctrl_wheel_down"]
    quit_app()
    ev["zoom"] = z
    record("P26 rotated page, Excel grid, pinch", "fail" if bad else "pass",
           (f"failed: {bad}; " if bad else "") + f"rotated: squares {r.get('squares')}, print {r.get('print_info')}; xlsx tabs hidden listed={x['hidden_sheet_listed']}, "
           f"⌘F key opens Find={bool(x['cmd_f_key_new_fields'])}, find value={x['find_value'][:3]}, find shown={x['find_shown'][:3]}, find absent={x['find_absent'][:3]}; zoom {z['start']}→{z['after_ctrl_wheel_up']}→{z['after_ctrl_wheel_down']} (wheel+Ctrl), "
           f"→{z['after_pinch_in_gesture']}→{z['after_pinch_out_gesture']} (synthetic pinch)", **ev)


@case("M-27 mark lands under the pointer")
def m27():
    """Mark › Rectangle, drag inside the page, screenshot. Offline: the red shape's box in the screenshot against
    the drag's window coordinates. Three zooms, each from a fresh launch so only one shape is on screen."""
    ev = {}
    for tag, zoom_ins in (("fit", 0), ("zoom-in-1", 1), ("zoom-in-2", 2), ("zoom-in-4", 4)):
        reset_state({"theme": "light"})
        launch(settle=4)
        open_doc(f"{FX}/five-pages.pdf", settle=4)
        press("Mark 2")
        time.sleep(1.5)
        z = zoom_percent(f"m27-{tag}-z0")
        n = 0
        while n < min(zoom_ins, 10) and (zoom_ins < 99 or (z or 0) < 100):
            press("Zoom in", role="AXButton")
            time.sleep(0.8)
            n += 1
            z = zoom_percent(f"m27-{tag}-z")
        rail_press("Rectangle")
        time.sleep(1)
        _, _, win = main_centre()
        d = [470, 260, 590, 360]
        drive("drag", win[0] + d[0], win[1] + d[1], win[0] + d[2], win[1] + d[3])
        time.sleep(1.5)
        st = [re.sub(r"\s*@.*$", "", l.strip())[:100] for l in axdump(f"m27-{tag}").splitlines() if re.search(r"\d shape", l)][:1]
        ev[tag] = {"zoom": z, "zoom_in_presses": n, "window": win, "drag_window": d, "status": st, "shot": shot(f"m27-{tag}")}
        quit_app()
    record("M-27 mark lands under the pointer", "info", "; ".join(f"{k}: zoom {v['zoom']} %, {v['status']}" for k, v in ev.items()), **ev)


@case("Stall after a click on a PDF page")
def stall():
    """Mac chat, 16 Nov: after a real mouse click on a PDF page the app stops answering and will not quit."""
    reset_state({"theme": "light"})
    launch(settle=4)
    open_doc(f"{FX}/five-pages.pdf", settle=4)
    cx, cy, win = main_centre()
    ev = {}
    for n in (1, 2, 3):
        drive("click", cx - 60 + 30 * n, cy - 40 + 20 * n)
        time.sleep(2)
    # is the Ui still answering? ⌘K must open the bar, Esc close it; a page key (→) must turn the page
    n0 = len(axdump("stall-before-cmdk").splitlines())
    drive("key", "cmd+k")
    time.sleep(1.5)
    ev["cmdk_opens"] = len(axdump("stall-cmdk").splitlines()) != n0
    drive("key", "escape")
    time.sleep(1)
    rc, o = press("Next page", role="AXButton", click=True)
    time.sleep(1.5)
    t = axdump("stall-after-next")
    ev["next_page_works"] = bool(re.search(r"page 2 of 5", t))
    ev["shot"] = shot("stall-after-clicks")
    _, ps = sh(f"ps -o %cpu=,state= -p {(pids() or [''])[0]}")
    ev["ps"] = ps.strip()
    t0 = time.time()
    drive("quit", NAME, timeout=20)
    gone = False
    for _ in range(100):
        if not pids():
            gone = True
            break
        time.sleep(0.1)
    ev["quit_seconds"] = round(time.time() - t0, 1)
    ev["quit_clean"] = gone
    if not gone:
        os.makedirs(f"{OUT}/logs", exist_ok=True)
        sh(f"sample {pids()[0]} 3 -file {OUT}/logs/stall-sample.txt", timeout=60)
        quit_app(force=True)
    ok = ev["cmdk_opens"] and ev["next_page_works"] and gone
    record("Stall after a click on a PDF page", "pass" if ok else "fail",
           f"after three clicks on the page: ⌘K opens={ev['cmdk_opens']}, Next page works={ev['next_page_works']}, quits by itself={gone} ({ev['quit_seconds']} s)", **ev)


@case("P29 marks kept with the tab, ask before closing, Excel resize, sheet pager")
def p29():
    ev, bad = {}, []
    a = f"{FX}/p29-a.pdf"
    shutil.copy(f"{FX}/five-pages.pdf", a)
    size0 = os.path.getsize(a)

    def status(tag):
        return [re.sub(r"\s*@.*$", "", l.strip())[:110] for l in axdump(tag).splitlines() if re.search(r"\d shapes?\b", l)][:2]

    def card(tag):
        t = axdump(tag)
        up = "Save the marks on" in t
        txt = [re.sub(r"\s*@.*$", "", l.strip())[:160] for l in t.splitlines() if re.search(r"Save the marks on|not saved|File \d+ of", l)][:3]
        return up, txt, t

    def answer(name):
        press(name, role="AXButton", index=-1)
        time.sleep(1.5)

    def draw_mark():
        press("Mark 2")
        time.sleep(1.2)
        rail_press("Rectangle")
        time.sleep(0.8)
        _, _, win = main_centre()
        drive("drag", win[0] + 470, win[1] + 260, win[0] + 590, win[1] + 360)
        time.sleep(1.2)

    reset_state({"theme": "light"})
    launch(settle=4)
    open_doc(a, settle=3)
    open_doc(f"{FX}/many-pages.pdf", settle=3)
    drive("key", "cmd+1")
    time.sleep(1.5)
    draw_mark()
    ev["marked"] = status("p29-marked")
    # marks kept with the tab
    drive("key", "cmd+2")
    time.sleep(1.5)
    ev["other_tab"] = status("p29-other-tab")
    drive("key", "cmd+1")
    time.sleep(1.5)
    ev["back"] = status("p29-back")
    ev["back_shot"] = shot("p29-back")
    ev["marks_kept"] = any("1 shape" in x for x in ev["back"])
    if not ev["marks_kept"]:
        bad.append("marks not kept with the tab")

    asks = {}
    # close this tab
    press("Close tab", role="AXButton", index=0)
    time.sleep(1.5)
    up, txt, _ = card("p29-ask-close-tab")
    asks["close tab"] = {"asked": up, "text": txt, "shot": shot("p29-ask-close-tab")}
    if up: answer("Cancel")
    # from the other tab: close inactive tabs, close all tabs
    drive("key", "cmd+2")
    time.sleep(1.2)
    for label in ("Close inactive tabs", "Close all tabs"):
        press("Tab actions", role="AXButton")
        time.sleep(1)
        press(label, contains=True, role="AXButton")
        time.sleep(1.5)
        up, txt, _ = card("p29-ask-" + label.replace(" ", "-"))
        asks[label] = {"asked": up, "text": txt}
        if up: answer("Cancel")
        else: drive("key", "escape")
        time.sleep(0.8)
    t = axdump("p29-after-cancels")
    ev["both_tabs_still_open"] = "p29-a.pdf" in t and "many-pages.pdf" in t
    # the window's close button
    press("Close", role="AXButton")
    time.sleep(2)
    up, txt, _ = card("p29-ask-window-close")
    asks["window close"] = {"asked": up, "text": txt, "alive": bool(pids()), "shot": shot("p29-ask-window-close")}
    if up: answer("Cancel")
    # Quit
    drive("activate", NAME)
    drive("key", "cmd+q")
    time.sleep(2)
    up, txt, _ = card("p29-ask-quit")
    asks["quit"] = {"asked": up, "text": txt, "alive": bool(pids()), "shot": shot("p29-ask-quit")}
    if up: answer("Cancel")
    time.sleep(1)
    asks["quit"]["alive_after_cancel"] = bool(pids())
    ev["marks_after_all_cancels"] = (drive("key", "cmd+1"), time.sleep(1.5), status("p29-after-cancels-a"))[2]
    # Quit → Discard: the app goes, the file is untouched
    drive("key", "cmd+q")
    time.sleep(2)
    up, _, _ = card("p29-ask-quit-2")
    if up: answer("Discard")
    gone = False
    for _ in range(100):
        if not pids():
            gone = True
            break
        time.sleep(0.1)
    ev["discard_quits"] = gone
    ev["file_untouched_after_discard"] = os.path.getsize(a) == size0
    if not gone:
        quit_app(force=True)
    ev["asks"] = asks
    for k, v in asks.items():
        if not v["asked"]:
            bad.append(f"no question on {k}")
    if not ev["both_tabs_still_open"]:
        bad.append("Cancel did not keep both tabs")
    if not (ev["discard_quits"] and ev["file_untouched_after_discard"]):
        bad.append(f"Discard on Quit (quits={ev['discard_quits']}, file untouched={ev['file_untouched_after_discard']})")

    # Quit → Save: the mark is in the file
    reset_state({"theme": "light"})
    launch(settle=4)
    open_doc(a, settle=3)
    draw_mark()
    drive("activate", NAME)
    drive("key", "cmd+q")
    time.sleep(2)
    up, txt, t = card("p29-ask-quit-save")
    sv = {"asked": up, "buttons": [re.sub(r"\s*@.*$", "", l.strip())[:60] for l in t.splitlines() if re.search(r'AXButton desc="(Save|Save as…|Discard|Cancel)"', l)][-4:]}
    if up:
        press("Save", role="AXButton", index=-1)
    gone = False
    for _ in range(150):
        if not pids():
            gone = True
            break
        time.sleep(0.1)
    sv["quits_after_save"] = gone
    sv["file_changed"] = os.path.getsize(a) != size0
    if not gone:
        sv["shot"] = shot("p29-quit-save-still-open")
        quit_app(force=True)
    ev["quit_save"] = sv
    if not (up and gone and sv["file_changed"]):
        bad.append(f"Save on Quit (asked={up}, quits={gone}, file changed={sv['file_changed']})")

    # ── Excel: resize a column by dragging, put the file's sizes back; sheet pager ────────────
    reset_state({"theme": "light"})
    launch(settle=4)
    open_doc(f"{FX}/formats.xlsx", settle=5)

    def col_x(tag, letter):
        m = re.search(r'AXStaticText desc="%s" @(-?\d+),(-?\d+) (\d+)x(\d+)' % letter, axdump(tag))
        return (int(m.group(1)), int(m.group(2))) if m else None

    xa, xb = col_x("p29-xlsx-0", "A"), col_x("p29-xlsx-0", "B")
    x = {"A": xa, "B_before": xb}
    if xa and xb:
        edge = (xa[0] + xb[0]) // 2 + 4   # letters are centred, so the edge between A and B is halfway
        x["attempts"] = []
        for attempt, pause in (("straight", 0), ("hover first, 5 s later", 5)):
            if pause:
                time.sleep(pause)
                drive("move", edge, xa[1] + 8)
                time.sleep(0.8)
            drive("drag", edge, xa[1] + 8, edge + 60, xa[1] + 8)
            time.sleep(1.5)
            x["B_after_drag"] = col_x("p29-xlsx-1", "B")
            moved = (x["B_after_drag"][0] - xb[0]) if x["B_after_drag"] else None
            x["attempts"].append({"how": attempt, "moved_px": moved})
            if moved:
                break
        x["resized_shot"] = shot("p29-xlsx-resized")
        x["moved_px"] = (x["B_after_drag"][0] - xb[0]) if x["B_after_drag"] else None
        rc, o = press("File's own sizes", role="AXButton")
        x["reset_button"] = rc == 0
        time.sleep(1.5)
        x["B_after_reset"] = col_x("p29-xlsx-2", "B")
    x["resize_ok"] = bool(x.get("moved_px") and 45 <= x["moved_px"] <= 75 and x.get("reset_button") and x.get("B_after_reset") == xb)
    if not x["resize_ok"]:
        bad.append(f"Excel column resize (moved {x.get('moved_px')} px, reset button={x.get('reset_button')}, back={x.get('B_after_reset')} vs {xb})")
    # pager: Next sheet shows the second sheet, not only the number
    t0 = axdump("p29-pager-0")
    press("Next sheet", role="AXButton")
    time.sleep(2)
    t1 = axdump("p29-pager-1")
    num = re.search(r'AXTextField desc="sheet number" value="(\d+)"', t1)
    x["pager_number"] = num.group(1) if num else None
    x["pager_sheet2_content"] = "marker-xlsx" in t1 and "marker-xlsx" not in t0
    x["pager_sheet1_gone"] = "Merged title" not in t1 and "Merged title" in t0
    x["pager_shot"] = shot("p29-pager")
    if not (x["pager_number"] == "2" and (x["pager_sheet2_content"] or x["pager_sheet1_gone"])):
        bad.append(f"sheet pager (number {x['pager_number']}, sheet 2 shown={x['pager_sheet2_content']}, sheet 1 gone={x['pager_sheet1_gone']})")
    quit_app()
    ev["xlsx"] = x
    record("P29 marks kept with the tab, ask before closing, Excel resize, sheet pager", "fail" if bad else "pass",
           (f"failed: {bad}" if bad else "marks kept; asked on close tab, close inactive, close all, window close, Quit; Cancel keeps all; Discard quits, file untouched; Save quits, file changed; "
            f"column resize {x.get('moved_px')} px and back; pager shows sheet 2"), **ev)


# ───────────────────────────── Patch 36 (Reader main 666d28f) ─────────────────────────────

def extra_windows():
    """How many app windows besides the main one are up (an Open or Save panel is a second window)."""
    _, w = drive("windows")
    return max(0, sum(1 for l in w.splitlines() if l.startswith(NAME + "\t")) - 1)


def type_keys(text):
    for ch in text:  # real key codes, one key at a time (as T4.6)
        drive("key", ch)
        time.sleep(0.08)


def ax_lines(t, pattern, n=6, width=200):
    return [re.sub(r"\s*@-?\d+,-?\d+ \d+x\d+", "", l.strip())[:width] for l in t.splitlines() if re.search(pattern, l)][:n]


def panel_path(path):
    """Answers an Open panel that is up: ⇧⌘G, the path, Return, Return."""
    drive("activate", NAME)
    drive("key", "cmd+shift+g")
    time.sleep(2.5)
    rc, o = drive("focusset", NAME, path)
    if "set: ok" not in o:
        drive("type", path)
    time.sleep(1.5)
    drive("key", "return")
    time.sleep(2)
    drive("key", "return")
    time.sleep(2.5)


@case("P36 patch 36: B-38, B-39, B-40, D-225 holds, WT-32")
def p36():
    ev, bad = {}, []
    LOCKED_FIRST = "is locked with a password. Open and unlock it first"
    HF_BACK = "Headers and footers come back with the next update"
    ASSEMBLE = "don't allow taking its pages into a new file"

    # ── B-38: Mark on a file whose permissions forbid changes; the password field takes typing ──
    b = {}
    src = f"{FX}/p36-owner-only.pdf"
    shutil.copy(f"{FX}/owner-only.pdf", src)
    reset_state({"theme": "light"})
    launch(settle=4)
    ok, _ = open_doc(src, settle=4)
    b["opened"] = ok
    press("Mark ", contains=True)
    time.sleep(2.5)
    t = axdump("p36-b38-ask")
    b["asked"] = "permissions don't allow changes" in t or 'desc="Permissions password"' in t
    b["ask_text"] = ax_lines(t, r"permissions|Permissions password", 4)
    b["ask_shot"] = shot("p36-b38-ask")
    b["focused"] = focus_field("Password")
    type_keys("own1")
    time.sleep(1.2)
    t = axdump("p36-b38-typed")
    vals = [re.search(r'value="([^"]*)"', l) for l in t.splitlines() if "AXSecureTextField" in l]
    b["field_values"] = [m.group(1) for m in vals if m][:3]
    b["typed_kept"] = any(len(v) == 4 for v in b["field_values"])
    b["typed_shot"] = shot("p36-b38-typed")
    rc, _ = press("Continue", role="AXButton")
    time.sleep(2.5)
    t = axdump("p36-b38-after")
    b["card_gone"] = "permissions don't allow changes" not in t
    b["mark_on"] = 'AXButton desc="Rectangle"' in t
    b["errors"] = ax_lines(t, r"isn't this file's|password", 3)
    b["after_shot"] = shot("p36-b38-after")
    b["ui_error"] = ui_error()
    quit_app()
    ev["B-38"] = b
    if not (b["asked"] and b["typed_kept"] and b["card_gone"] and b["mark_on"] and not b["ui_error"]):
        bad.append(f"B-38 (asked={b['asked']}, typed kept={b['typed_kept']} {b['field_values']}, card gone={b['card_gone']}, Mark on={b['mark_on']})")

    # ── B-39: Save as from a locked file whose permissions password wasn't given: the note is seen, on its own line ──
    n = {}
    src = f"{FX}/p36-allowed-locked.pdf"
    shutil.copy(f"{FX}/allowed-locked.pdf", src)
    out = f"{FX}/p36-b39-copy.pdf"
    if os.path.exists(out):
        os.remove(out)
    NOTE = "its permissions password is new, and no one holds it"
    reset_state({"theme": "light"})
    launch(settle=4)
    ok, _ = open_doc(src, settle=4)
    n["opened"] = ok
    press("Mark ", contains=True)
    time.sleep(2)
    t = axdump("p36-b39-mark")
    n["asked_password"] = "Permissions password" in t and "AXSecureTextField" in t
    n["mark_on"] = 'AXButton desc="Rectangle"' in t
    rail_press("Rectangle")
    time.sleep(0.8)
    _, _, win = main_centre()
    drive("drag", win[0] + 470, win[1] + 260, win[0] + 590, win[1] + 360)
    time.sleep(1)
    drive("click", win[0] + 530, win[1] + 262)   # leave the mark selected, as a person does (the bug hid the note behind its card)
    time.sleep(1)
    n["selected_shot"] = shot("p36-b39-selected")
    rc, o = press("Save as", contains=True, role="AXButton")
    n["save_as_button"] = o[:120]
    if rc != 0:
        run_cmd("Save as new PDF", settle=3)
    time.sleep(3)
    n["panel"] = extra_windows() > 0
    if n["panel"]:
        # the folder through ⇧⌘G, then the name alone (a whole path typed as the name was saved as ":tmp:fixtures:…")
        drive("activate", NAME)
        drive("key", "cmd+shift+g")
        time.sleep(2)
        rc, o = drive("focusset", NAME, os.path.dirname(out))
        if "set: ok" not in o:
            drive("type", os.path.dirname(out))
        time.sleep(1)
        drive("key", "return")
        time.sleep(2)
        drive("key", "cmd+a")
        rc, o = drive("focusset", NAME, os.path.basename(out))
        if "set: ok" not in o:
            drive("type", os.path.basename(out))
        time.sleep(1.2)
        drive("key", "return")
        time.sleep(4)
        if extra_windows() > 0:      # a "replace?" or a Go-to sheet: one more Return
            drive("key", "return")
            time.sleep(3)
    n["copy_written"] = os.path.exists(out)
    if n["copy_written"]:
        _, n["copy_encryption"] = sh(f"qpdf --show-encryption '{out}' | head -4", timeout=30)
    t = axdump("p36-b39-saved")
    n["saved_status"] = ax_lines(t, r"Saved", 3)
    n["note_seen"] = NOTE in t
    n["note_lines"] = ax_lines(t, re.escape(NOTE), 2, 260)
    n["saved_shot"] = shot("p36-b39-saved")
    n["ui_error"] = ui_error()
    quit_app()
    ev["B-39"] = n
    if not (n["mark_on"] and not n["asked_password"] and n["copy_written"] and n["note_seen"] and not n["ui_error"]):
        bad.append(f"B-39 (Mark on={n['mark_on']}, asked password={n['asked_password']}, save panel={n['panel']}, "
                   f"copy written={n['copy_written']}, note seen={n['note_seen']})")

    # ── B-40: the sheet pager and the number box skip the hidden sheet (formats.xlsx: 2 shown, 3rd hidden) ──
    x = {}
    reset_state({"theme": "light"})
    launch(settle=4)
    open_doc(f"{FX}/formats.xlsx", settle=5)

    def sheet(tag):
        t = axdump(tag)
        m = re.search(r'AXTextField desc="sheet number" value="([^"]*)"', t)
        return {"number": m.group(1) if m else None, "s1": "Merged title" in t, "s2": "marker-xlsx" in t,
                "hidden": "marker-hidden" in t, "counter": ax_lines(t, r"[Ss]heet \d+ of|of \d+ sheets?|Second sheet|Charges", 3, 120)}

    x["start"] = sheet("p36-b40-0")
    press("Next sheet", role="AXButton")
    time.sleep(2)
    x["next1"] = sheet("p36-b40-1")
    press("Next sheet", role="AXButton")
    time.sleep(2)
    x["next2"] = sheet("p36-b40-2")
    x["next2_shot"] = shot("p36-b40-next2")
    # the number box: a sheet the view can't go to is replaced by the one in view
    rc, out = find("sheet number", timeout=3)
    m = re.search(r"@(-?\d+),(-?\d+) (\d+)x(\d+)", out)
    if m:
        fx, fy, fw, fh = map(int, m.groups())
        drive("click", fx + fw // 2, fy + fh // 2)
        time.sleep(0.4)
        drive("key", "cmd+a")
        type_keys("3")
        drive("key", "return")
        time.sleep(2)
    x["typed3"] = sheet("p36-b40-3")
    x["typed3_shot"] = shot("p36-b40-typed3")
    x["outline"] = ax_lines(axdump("p36-b40-outline"), r"Hidden notes", 3)
    quit_app()
    ev["B-40"] = x
    pager_ok = x["next1"]["s2"] and not x["next1"]["hidden"] and x["next2"]["s2"] and not x["next2"]["hidden"] and x["next2"]["number"] == "2"
    box_ok = not x["typed3"]["hidden"] and x["typed3"]["number"] == "2"
    if not (pager_ok and box_ok):
        bad.append(f"B-40 (Next×2 stays on sheet 2 without the hidden one={pager_ok}: {x['next2']['number']}, "
                   f"hidden={x['next2']['hidden']}; box 3 → {x['typed3']['number']}, hidden={x['typed3']['hidden']})")

    # ── D-225 (1): headers and footers held — Arrange's Footer greyed with the reason, Protect's stamp card says so ──
    h = {}
    reset_state({"theme": "light"})
    launch(settle=4)
    open_doc(f"{FX}/five-pages.pdf", settle=4)
    press("Arrange ", contains=True)
    time.sleep(2.5)
    t = axdump("p36-d225-arrange")
    h["footer_button"] = ax_lines(t, r'AXButton desc="Footer"', 2)
    h["footer_greyed"] = any("disabled" in l for l in h["footer_button"])
    h["watermark_button"] = ax_lines(t, r'AXButton desc="Watermark"', 1)
    rc, _ = press("Footer", role="AXButton", click=True)
    time.sleep(1.5)
    t2 = axdump("p36-d225-footer-press")
    h["footer_press_reason"] = HF_BACK in t2
    h["footer_editor_opened"] = 'desc="Set header / footer"' in t2
    h["footer_press_texts"] = ax_lines(t2, r"Headers and footers|header / footer|Header / footer", 4)
    h["arrange_shot"] = shot("p36-d225-footer-press")
    drive("key", "escape")
    time.sleep(0.8)
    press("Protect ", contains=True)
    time.sleep(2.5)
    press("Stamp", role="AXButton")
    time.sleep(2)
    t3 = axdump("p36-d225-stamp")
    h["stamp_card_says"] = HF_BACK in t3
    h["stamp_texts"] = ax_lines(t3, r"Headers and footers|Header|Footer", 4)
    h["stamp_shot"] = shot("p36-d225-stamp")
    h["ui_error"] = ui_error()
    quit_app()
    ev["D-225 (1)"] = h
    if not (h["footer_greyed"] and h["footer_press_reason"] and not h["footer_editor_opened"] and h["stamp_card_says"]):
        bad.append(f"D-225 (1) (Footer greyed={h['footer_greyed']}, press gives reason={h['footer_press_reason']}, "
                   f"editor opened={h['footer_editor_opened']}, stamp card says={h['stamp_card_says']})")

    # ── D-225 (2): Split › Extract range on a file that forbids assembling asks for the permissions password first ──
    d = {}
    src = f"{FX}/p36-noassemble.pdf"
    shutil.copy(f"{FX}/noassemble.pdf", src)
    reset_state({"theme": "light"})
    launch(settle=4)
    ok, _ = open_doc(src, settle=4)
    d["opened"] = ok
    d["menu"] = menu("Document", "Split pages…")[1][:120]   # the native menu (⌘K's fuzzy match picked Document properties)
    time.sleep(2.5)
    press("Use current", contains=True, role="AXButton")
    time.sleep(2)
    press("Extract a page range", contains=True, click=True)
    time.sleep(1)

    def extract(tag):
        press("Extract range", role="AXButton")
        time.sleep(2.5)
        t = axdump(f"p36-d225b-{tag}")
        return t, {"asked": ASSEMBLE in t, "panel": extra_windows() > 0,
                   "texts": ax_lines(t, r"permissions|isn't|Permissions password|will not have everything", 4), "shot": shot(f"p36-d225b-{tag}")}

    t, d["first"] = extract("ask")
    if d["first"]["asked"]:
        focus_field("Password")
        type_keys("nope")
        press("Continue", role="AXButton")
        time.sleep(2.5)
        t = axdump("p36-d225b-wrong")
        d["wrong"] = {"asked_again": ASSEMBLE in t, "panel": extra_windows() > 0,
                      "error": ax_lines(t, r"isn't|wrong|not the", 3), "shot": shot("p36-d225b-wrong")}
        press("Cancel", role="AXButton", index=-1)
        time.sleep(2)
        t = axdump("p36-d225b-cancel")
        d["cancel"] = {"gone": ASSEMBLE not in t, "panel": extra_windows() > 0}
        _, d["second"] = extract("ask2")
        if d["second"]["asked"]:
            focus_field("Password")
            type_keys("own1")
            press("Continue", role="AXButton")
            time.sleep(3)
            t = axdump("p36-d225b-right")
            d["right"] = {"asked_again": ASSEMBLE in t, "panel": extra_windows() > 0,
                          "next": ax_lines(t, r"will not have everything|left out|leave out|Which lock|layers", 3), "shot": shot("p36-d225b-right")}
    for _ in range(3):
        drive("key", "escape")
        time.sleep(0.6)
    d["ui_error"] = ui_error()
    quit_app()
    ev["D-225 (2)"] = d
    w, c, r = d.get("wrong", {}), d.get("cancel", {}), d.get("right", {})
    if not (d["first"]["asked"] and not d["first"]["panel"] and w.get("asked_again") and not w.get("panel")
            and c.get("gone") and not c.get("panel") and r and not r.get("asked_again")
            and (r.get("panel") or r.get("next"))):
        bad.append(f"D-225 (2) (asked first={d['first']['asked']}, no panel first={not d['first']['panel']}, "
                   f"wrong asks again={w.get('asked_again')}, Cancel stops={c.get('gone') and not c.get('panel')}, "
                   f"right goes on={bool(r) and not r.get('asked_again') and bool(r.get('panel') or r.get('next'))})")

    # ── WT-32: Merge with a file still locked by its open password stops at once, before D-198's question ──
    m = {}
    reset_state({"theme": "light"})
    launch(settle=4)
    open_doc(f"{FX}/five-pages.pdf", settle=4)   # the Document menu is there with a document open
    m["menu"] = menu("Document", "Merge files…")[1][:120]
    time.sleep(2.5)
    for f in ("aes256.pdf", "five-pages.pdf"):
        press("Add files", role="AXButton")
        time.sleep(2)
        m[f"panel_{f}"] = extra_windows() > 0
        panel_path(f"{FX}/{f}")
    t = axdump("p36-wt32-list")
    m["listed"] = ["aes256.pdf" in t, "five-pages.pdf" in t]
    press("Merge & Save", role="AXButton")
    time.sleep(3)
    t = axdump("p36-wt32-merge")
    m["said"] = LOCKED_FIRST in t
    m["texts"] = ax_lines(t, r"locked|unlock|will not have everything|permissions", 4)
    m["d198_asked"] = "will not have everything" in t
    m["panel"] = extra_windows() > 0
    m["shot"] = shot("p36-wt32-merge")
    m["ui_error"] = ui_error()
    if m["panel"]:
        drive("key", "escape")
    quit_app()
    ev["WT-32"] = m
    if not (all(m["listed"]) and m["said"] and not m["d198_asked"] and not m["panel"]):
        bad.append(f"WT-32 (both listed={m['listed']}, said locked first={m['said']}, D-198 asked={m['d198_asked']}, save panel={m['panel']})")

    record("P36 patch 36: B-38, B-39, B-40, D-225 holds, WT-32", "fail" if bad else "pass",
           f"failed: {bad}" if bad else "B-38 field keeps typing, Mark on; B-39 Save as note seen; B-40 pager and box skip the hidden sheet; "
           "D-225 (1) Footer greyed with reason, stamp card says; D-225 (2) asks first, wrong asks again, Cancel stops, right goes on; "
           "WT-32 locked file stops Merge at once", **ev)



@case("M-14 .NET message in Details")
def m14():
    src = f"{FX}/noaccess.pdf"
    shutil.copy(f"{FX}/five-pages.pdf", src)
    os.chmod(src, 0)
    reset_state({"theme": "light"})
    launch(settle=4)
    ok, _ = open_doc(src, settle=4)
    t = axdump("m14-after-open")
    ev = {"opened_tab": ok, "shot": shot("m14-after-open"),
          "messages": [l.strip()[:220] for l in t.splitlines() if re.search(r"denied|permission|access|couldn|could not|read", l, re.I)][:6]}
    rc, o = press("Details", contains=True)
    ev["details_press"] = o[:120]
    time.sleep(1.5)
    d = axdump("m14-details")
    ev["details_shot"] = shot("m14-details")
    lines = [l.strip()[:300] for l in d.splitlines() if "AXStaticText" in l or "AXTextArea" in l]
    new = [l for l in lines if l not in t]
    ev["details_text"] = new[:12]
    keys = [l for l in new if re.search(r'desc="[^"]*\b[A-Z][A-Za-z]+_[A-Za-z_]+\b', l)]
    ev["resource_keys"] = keys
    ev["real_message"] = any(re.search(r"denied|permission", l, re.I) for l in new)
    os.chmod(src, 0o644)
    record("M-14 .NET message in Details", "pass" if rc == 0 and ev["real_message"] and not keys else "fail",
           f"Details pressed={rc == 0}; real .NET text={ev['real_message']}; resource keys={len(keys)}", **ev)
    quit_app()



def m29_lines(tag):
    t = axdump(tag)
    out = []
    for l in t.splitlines():
        m = re.search(r'"(M29 \d+ [^"]*)"', l)
        if m and m.group(1) not in out:
            out.append(m.group(1))
    return out


@case("M-29 evidence: which mouse events reach the Excel sheet (test-side logging patch)")
def m29_probe():
    """Option 2 (coordinator, 18 Nov): needs the app built with tests/mac/patches/m29-pointer-log.patch."""
    for it in range(1, A.runs + 1):
        reset_state({"theme": "light"})
        launch(settle=4)
        open_doc(f"{FX}/formats.xlsx", settle=6)
        t0 = axdump(f"m29-{it}-0")
        def cx(t, letter):
            m = re.search(r'AXStaticText desc="%s" @(-?\d+),(-?\d+) (\d+)x(\d+)' % letter, t)
            return (int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None
        a, b = cx(t0, "A"), cx(t0, "B")
        ev = {"A": a, "B": b, "tries": []}
        if not (a and b):
            record(f"M-29 evidence run {it}", "fail", "column letters not found", **ev)
            quit_app(); continue
        mid = (a[0] + a[2] / 2 + b[0] + b[2] / 2) / 2   # halfway between the letters' centres
        y = a[1] + 8
        seen = set()
        def attempt(label, x, before=None):
            # the first try goes straight after the first look, as P29 does (no extra pause)
            before = before or cx(axdump(f"m29-{it}-{label}-pre"), "B")
            drive("drag", round(x), y, round(x) + 60, y)
            time.sleep(1.5)
            tt = axdump(f"m29-{it}-{label}-post")
            after = cx(tt, "B")
            lines = [l for l in m29_lines(f"m29-{it}-{label}-log") if l not in seen]
            seen.update(lines)
            moved = (after[0] - before[0]) if (after and before) else None
            r = {"label": label, "x": round(x), "y": y, "moved_px": moved, "log": lines[-14:]}
            ev["tries"].append(r)
            if moved:
                press("File's own sizes", role="AXButton"); time.sleep(1.5)
            return r
        r0 = attempt("p29-aim(+4), at once", mid + 4, before=b)
        ev["attached"] = [l for t in ev["tries"] for l in t["log"] if "attached" in l][:2]
        for off in (0, -3, 3):
            attempt(f"mid{off:+d}", mid + off)
        # exact edge from the app's own numbers: screen x of the edge = drag x - (clientX - edge)
        exact = None
        for r in ev["tries"]:
            for l in r["log"]:
                m = re.search(r'pointerdown .*hdr=(\d+) .*dFar=(-?[\d.]+) dNear=(-?[\d.]+)', l)
                if m and exact is None:
                    exact = r["x"] - float(m.group(2)) if m.group(1) == "1" else r["x"] - float(m.group(3))
        ev["exact_edge_screen_x"] = exact
        if exact is not None:
            attempt("exact", exact)
        ev["shot"] = shot(f"m29-{it}-end")
        moved_any = [r["label"] for r in ev["tries"] if r["moved_px"]]
        got_down = any("pointerdown" in l for r in ev["tries"] for l in r["log"])
        record(f"M-29 evidence run {it}", "pass" if r0["moved_px"] else "fail",
               f"P29 aim moved={r0['moved_px']}; resized on: {moved_any or 'none'}; pointerdown logged={got_down}; exact edge x={exact}", **ev)
        quit_app()


# ── D-236 (M-30 fix check): every rail item, a real mouse click, one click must act ──────────────────────────
RAIL_SKIP = {"Fetch file", "Upload file", "Redact another file…"}   # open a system file panel; nothing to judge in the app


def rail_state(tag):
    """The app's state as AX text with positions stripped, the clock dropped, plus the clipboard and extra windows,
    taken with the pointer parked away from the rails (so the rail's hover slide never shows as a change)."""
    t = axdump(tag)
    lines = []
    for l in t.splitlines():
        if re.search(r'desc="\d\d:\d\d(:\d\d)?"', l):
            continue
        lines.append(re.sub(r"@-?\d+,-?\d+ ", "@ ", l.rstrip()))
    _, pb = drive("pasteboard", f"{OUT}/pb")
    lines.append("rails-pixels " + rail_pixels(tag))
    return t, lines, pb.strip(), extra_windows()


def rail_pixels(tag):
    """A hash of the two rails' pixels (right 140 pt of the window, below the title bar, above the status line):
    a tool switched on (Hand, Loupe, Mark's shapes) shows there even where WebKit's AX tree doesn't say so."""
    f = f"{OUT}/shots/railpx-{tag}.png"
    rc, _ = drive("capture", NAME, f)
    if rc != 0:
        return "no-capture"
    _, o = sh(["sips", "-g", "pixelWidth", "-g", "pixelHeight", f])
    m = re.search(r"pixelWidth: (\d+).*pixelHeight: (\d+)", o, re.S)
    if not m:
        return "no-size"
    w, h = int(m.group(1)), int(m.group(2))
    k = 2 if w > 1600 else 1
    sh(["sips", "-c", str(h - 70 * k), str(140 * k), "--cropOffset", str(40 * k), str(w - 140 * k), f, "--out", f])
    import hashlib
    return hashlib.md5(open(f, "rb").read()).hexdigest()[:12]


def rail_groups(t):
    """{rail name: [(kind, label, x, y, w, h, disabled, on)]} from an AX dump, in screen order."""
    out, cur, ind = {}, None, None
    for l in t.splitlines():
        m = re.match(r'(\s*)AXGroup desc="([^"]+), complementary" @', l)
        if m:
            cur, ind = m.group(2), len(m.group(1))
            out[cur] = []
            continue
        if cur is None:
            continue
        if len(l) - len(l.lstrip()) <= ind:
            cur = None
            continue
        m = re.search(r'(AXButton|AXCheckBox\[AXSwitch\]) desc="([^"]*)"(?: value="(\d)")? @(-?\d+),(-?\d+) (\d+)x(\d+)(.*)$', l)
        if m:
            out[cur].append((m.group(1), m.group(2), int(m.group(4)), int(m.group(5)), int(m.group(6)), int(m.group(7)),
                             "disabled" in m.group(8), m.group(3) == "1"))
    return out


def rail_press(label):
    """A real mouse click on a rail button's icon, as a person does (M-34, 14 Dec): on macOS 26 an Accessibility
    press on a collapsed rail button is turned by Apple into a synthesized click at the centre of the button's
    expanded frame, which lands on the neighbouring View rail; WebKit then ignores the next real drag."""
    t = axdump("rail-press-" + re.sub(r"[^A-Za-z0-9]+", "-", label))
    for rail, its in rail_groups(t).items():
        for k, lab, bx, by, bw, bh, dis, on in its:
            if lab == label and not dis:
                px, py = bx + 18, by + bh // 2
                drive("move", px, py)
                time.sleep(0.5)
                drive("click", px, py)
                time.sleep(0.4)
                park()
                return 0, f"click: {k} desc=\"{label}\" in {rail} @{px},{py}"
    return press(label, role="AXButton")


def park():
    w = window_up(3)
    m = re.search(r"\t(\d+),(\d+) (\d+)x(\d+)", w or "")
    if m:
        x, y, wd, ht = map(int, m.groups())
        drive("move", x + 160, y + ht - 12)   # the status line, far from both rails
    time.sleep(1.2)


def drag_in_earlier_launch():
    reset_state({"theme": "light"})
    launch(settle=4)
    open_doc(f"{FX}/five-pages.pdf", settle=4)
    _, _, win = main_centre()
    drive("drag", win[0] + 450, win[1] + 200, win[0] + 570, win[1] + 300)
    time.sleep(1)
    quit_app()


RAIL_REOPENS = []


def rail_scene(scene, predrag=False):
    if predrag:
        drag_in_earlier_launch()
    reset_state({"theme": "light"})
    launch(settle=4)
    kind, f, mode = scene
    ok, _ = open_doc(f"{FX}/{f}", settle=4)
    if not ok:
        # the Open panel can still be up with the file selected (seen once on macOS 15, 51898221809, pass d xlsx):
        # close it and open again once, so the scene's rails are there to be clicked
        RAIL_REOPENS.append(f)
        for _ in range(2):
            if extra_windows():
                drive("key", "escape")
                time.sleep(1)
        open_doc(f"{FX}/{f}", settle=4)
    if mode:
        press(f"{mode} ", contains=True)
        time.sleep(2.5)
    if not predrag:
        park()   # pass e leaves the pointer where the earlier launch's drag ended, as the bisect's v7 did (no move before the first click's own move)


@case("D-236 every rail item acts on one real click (M-30)")
def rails(only_passes=None):
    scenes = [("pdf", "five-pages.pdf", None), ("pdf", "five-pages.pdf", "Mark"), ("pdf", "five-pages.pdf", "Arrange"),
              ("pdf", "five-pages.pdf", "Protect"), ("view", "formats.xlsx", None), ("view", "notes.txt", None),
              ("view", "notes.md", None)]
    items = []
    # pass a: the pointer moves onto the icon and clicks after 0.5 s; pass b: it rests 1.5 s first (as P26 does,
    # which is where M-30 showed on 15-Intel). Each pass starts every scene afresh, so the states match.
    # c and d look for what P26 does that the rails case did not (P26 shows M-30 on 15-Intel 3 of 3, a and b 0 of 100):
    # c presses a key (Escape) just before the pointer moves in, as P26 comes after typing in Find;
    # d reads the AX tree (finds the item) between the move and the click, as P26 does.
    # e: M-30's trigger on 15-Intel (bisect round 2, run 47008403198): a drag on a PDF page in an earlier launch;
    # each scene of pass e is preceded by one, so the final check covers it. With a rest and an AX read only (railse
    # 47013640276) it did not miss; the bisect's v7 also read the AX tree between move and click, as P26 does, so e does too.
    for pas, rest, key_first, ax_between in (("a", 0.5, False, False), ("b", 1.5, False, False),
                                            ("c", 1.5, True, False), ("d", 1.5, False, True), ("e", 1.5, False, True)):
      if only_passes and pas not in only_passes:
          continue
      done = set()
      for si0, scene in enumerate(scenes):
        si = f"{pas}{si0}"
        sname = f"{scene[1]}{'/' + scene[2] if scene[2] else ''}"
        rail_scene(scene, predrag=(pas == "e"))
        t, before, pb, ew = rail_state(f"rails-{si}-start")
        # noise: a second look with nothing done; lines that differ between the two are ignored for this scene
        time.sleep(2)
        _, b2, _, _ = rail_state(f"rails-{si}-start2")
        noise = set(before) ^ set(b2)
        before = b2
        groups = rail_groups(t)
        todo = []
        for rail, its in groups.items():
            for (k, label, *_r, dis, on) in its:
                key = (rail, label)
                if dis or label in RAIL_SKIP or key in done:
                    continue
                if scene[0] == "pdf" and scene[2] and rail == "VIEW":
                    continue   # the PDF View rail is the same in every mode; Read covers it
                todo.append(key)
                done.add(key)
        deferred, tries = [], {}
        queue = list(todo)
        while queue:
            rail, label = queue.pop(0)
            t = axdump(f"rails-{si}-look")
            g = rail_groups(t)
            hit = [it for it in g.get(rail, []) if it[1] == label]
            if not g.get(rail):
                rail_scene(scene, predrag=(pas == "e"))   # the last item took the rail away (Immersive, another page): start the scene again
                t, before, pb, ew = rail_state(f"rails-{si}-restart")
                g = rail_groups(t)
                hit = [it for it in g.get(rail, []) if it[1] == label]
            r = {"pass": pas, "scene": sname, "rail": rail, "item": label}
            if not hit:
                r["status"] = "not found"
                items.append(r)
                continue
            k, _, bx, by, bw, bh, dis, on = hit[0]
            if dis:
                r["status"] = "disabled now"
                items.append(r)
                continue
            if on and tries.get(label, 0) == 0:
                tries[label] = 1
                queue.append((rail, label))   # already on: try it after the others have moved the state
                continue
            if on and label not in ("Show hidden rows, columns and sheets", "Wrap lines", "Measure", "Immersive", "Hand", "Loupe", "Shelf"):
                r["status"] = "still on (a choice already made; a click would change nothing)"
                items.append(r)
                continue
            r["was_on"] = on
            px, py = bx + 18, by + bh // 2     # the icon, which stays in the rail whether it is open or not
            r["at"] = [px, py]
            if key_first:
                drive("key", "escape")
                time.sleep(0.3)
                _, before, pb, ew = rail_state(f"rails-{si}-afterkey")   # what Escape itself changed is not the click's
            pid0 = pids()
            drive("move", px, py)
            time.sleep(rest)
            if ax_between:
                find(label, timeout=3)
            drive("click", px, py)
            time.sleep(1.5)
            if not pid0 or pids() != pid0:
                r["app_ended"] = True   # the app died (M-33): the AX diff below would otherwise read as "it acted"
            if extra_windows():
                r["opened_window"] = True
            park()
            safe = re.sub(r"[^A-Za-z0-9]+", "-", label)[:30]
            t2, after, pb2, ew2 = rail_state(f"rails-{si}-{safe}-1")
            diff = [l.strip()[:160] for l in (set(after) ^ set(before)) - noise]
            r["acts_first_click"] = (bool(diff) or pb2 != pb or ew2 != ew or r.get("opened_window", False)) and not r.get("app_ended")
            r["change"] = sorted(diff)[:4] + (["(clipboard changed)"] if pb2 != pb else [])
            if not r["acts_first_click"]:
                r["shot_first"] = shot(f"rails-{si}-{safe}-first")
                drive("move", px, py)
                time.sleep(0.5)
                drive("click", px, py)
                time.sleep(1.5)
                park()
                t2, after, pb2, ew2 = rail_state(f"rails-{si}-{safe}-2")
                diff = [l.strip()[:160] for l in (set(after) ^ set(before)) - noise]
                r["acts_second_click"] = bool(diff) or pb2 != pb or ew2 != ew
                r["change_second"] = sorted(diff)[:4]
            for _ in range(2):
                if extra_windows():
                    drive("key", "escape")
                    time.sleep(1)
            if r.get("opened_window") or r["acts_first_click"] and label in ("Print", "Find", "Immersive", "Signature", "Image"):
                drive("key", "escape")
                time.sleep(1)
                park()
            t3, before, pb, ew = rail_state(f"rails-{si}-{safe}-settled")
            items.append(r)
        quit_app()
    clicked = [i for i in items if "acts_first_click" in i]
    missed = [i for i in clicked if not i["acts_first_click"]]
    record("D-236 every rail item acts on one real click (M-30)", "fail" if missed else ("pass" if clicked else "error"),
           f"{len(clicked)} rail items clicked, {len(clicked) - len(missed)} acted on the first click; "
           f"missed: {[(i['pass'], i['scene'], i['rail'], i['item'], 'second click acts' if i.get('acts_second_click') else 'second click no') for i in missed]}; "
           f"not tried: {[(i['pass'], i['scene'], i['item'], i['status']) for i in items if 'status' in i]}"
           + (f"; scene reopened (Open panel still up): {RAIL_REOPENS}" if RAIL_REOPENS else ""),
           items=items)


# ── M-30 bisect: what before the eye-button click makes the first click only open the rail on 15-Intel ───────
def eye_click_p26(tag, smooth=False):
    """P26's own way of pressing "Show hidden rows, columns and sheets": move onto the icon, rest 1.5 s, read the AX
    tree, click the icon. Returns whether the first click listed the hidden sheet, and whether a second one did."""
    res = {}
    rc, o = find("Show hidden rows, columns and sheets", timeout=3)
    m0 = re.search(r"@(-?\d+),(-?\d+) (\d+)x(\d+)", o)
    if not m0:
        return {"found": False}
    ix, iy = int(m0.group(1)) + 18, int(m0.group(2)) + int(m0.group(4)) // 2
    if smooth:
        # a person's hand: many small moves from where the pointer is to the icon
        w = window_up(3)
        mw = re.search(r"\t(\d+),(\d+) (\d+)x(\d+)", w or "")
        sx, sy = (int(mw.group(1)) + 600, int(mw.group(2)) + 400) if mw else (ix - 400, iy)
        for k in range(1, 21):
            drive("move", sx + (ix - sx) * k // 20, sy + (iy - sy) * k // 20)
            time.sleep(0.03)
    else:
        drive("move", ix, iy)
    time.sleep(1.5)
    find("Show hidden rows, columns and sheets", timeout=3)
    drive("click", ix, iy)
    time.sleep(3)
    st = axdump(f"m30-{tag}-1")
    res["first_click_acts"] = "Hidden notes" in st
    if not res["first_click_acts"]:
        res["first_shot"] = shot(f"m30-{tag}-first")
        drive("click", ix, iy)
        time.sleep(3)
        res["second_click_acts"] = "Hidden notes" in axdump(f"m30-{tag}-2")
        res["second_shot"] = shot(f"m30-{tag}-second")
    else:
        res["first_shot"] = shot(f"m30-{tag}-acted")   # with the M-31 event log patch: what a working click looks like
    return res


def find_and_type(needle, ret=True):
    press("Find ⌘F", role="AXButton", click=True)
    time.sleep(1.5)
    ft0 = axdump("m30-find-open")
    m = re.search(r'AXTextField value="Find in Excel…" @(-?\d+),(-?\d+) (\d+)x(\d+)', ft0)
    if m:
        fx, fy, fw, fh = map(int, m.groups())
        drive("click", fx + fw // 2, fy + fh // 2)
        time.sleep(0.5)
    drive("key", "cmd+a")
    for ch in needle:
        drive("key", ch)
        time.sleep(0.08)
    time.sleep(0.5)
    if ret:
        drive("key", "return")
        time.sleep(2)
    drive("key", "escape")
    time.sleep(0.8)


def drag_on_sheet():
    _, _, win = main_centre()
    drive("drag", win[0] + 300, win[1] + 160, win[0] + 420, win[1] + 260)
    time.sleep(1)


def p26_before_eye():
    """P26's launches before the sheet: a rotated page with a mark drawn by a drag and saved, then a control mark on an
    unrotated page drawn and saved (copies, so the fixtures stay as they are)."""
    for src, dst in (("rotated.pdf", "m30-rot.pdf"), ("five-pages.pdf", "m30-ctl.pdf")):
        if not os.path.exists(f"{FX}/{src}"):
            continue
        shutil.copy(f"{FX}/{src}", f"{FX}/{dst}")
        reset_state({"theme": "light"})
        launch(settle=4)
        open_doc(f"{FX}/{dst}", settle=4)
        press("Mark 2")
        time.sleep(1.5)
        rail_press("Rectangle")
        time.sleep(1)
        _, _, win = main_centre()
        drive("drag", win[0] + 450, win[1] + 200, win[0] + 570, win[1] + 300)
        time.sleep(1.5)
        rail_press("Save")
        time.sleep(4)
        quit_app()


@case("M-30 bisect: what before the click makes it only open the rail")
def m30_bisect():
    variants = [
        ("v0-nothing", lambda: None, False),
        ("v1-cmdf-escape", lambda: (drive("key", "cmd+f"), time.sleep(1.5), drive("key", "escape"), time.sleep(0.8)), False),
        ("v2-find-typed", lambda: find_and_type("1234"), False),
        ("v3-find-typed-no-return", lambda: find_and_type("1234", ret=False), False),
        ("v4-find-typed-then-page-click", lambda: (find_and_type("1234"), drive("click", *main_centre()[:2]), time.sleep(1)), False),
        ("v5-find-typed-smooth-move", lambda: find_and_type("1234"), True),
        ("v6-p26-three-finds", lambda: [find_and_type(n) for n in ("1234", "50", "7777")], False),
        ("v0-nothing-again", lambda: None, False),
        ("v7-drag-in-an-earlier-launch", None, False),
        ("v8-drag-on-the-sheet-first", lambda: drag_on_sheet(), False),
        ("v9-p26-whole-flow-before", None, False),
        ("v0-nothing-last", lambda: None, False),
    ]
    out = {}
    for name, before, smooth in variants:
        if name.startswith("v7"):
            # P26 drags on a PDF page in earlier launches before it opens the sheet (M-29: the 15-Intel VM turns a
            # drag into mouse + touch pointers). Is it the earlier drag?
            reset_state({"theme": "light"})
            launch(settle=4)
            open_doc(f"{FX}/five-pages.pdf", settle=4)
            _, _, win = main_centre()
            drive("drag", win[0] + 450, win[1] + 200, win[0] + 570, win[1] + 300)
            time.sleep(1)
            quit_app()
            before = lambda: None
        if name.startswith("v9"):
            # everything P26 does before the eye button, then its own click: the rotated page, the control mark, the
            # sheet's Finds — run p26's first parts by running P26 itself is not possible here, so repeat its steps
            p26_before_eye()
            before = lambda: [drive("key", "cmd+f"), time.sleep(1.5), drive("key", "escape"), time.sleep(0.8)] + [find_and_type(n) for n in ("1234", "50", "7777")]
        reset_state({"theme": "light"})
        launch(settle=4)
        open_doc(f"{FX}/formats.xlsx", settle=5)
        before()
        out[name] = eye_click_p26(name, smooth=smooth)
        quit_app()
    missed = [n for n, r in out.items() if r.get("first_click_acts") is False]
    record("M-30 bisect: what before the click makes it only open the rail", "info",
           f"first click acts: {[(n, r.get('first_click_acts'), r.get('second_click_acts')) for n, r in out.items()]}; missed: {missed}",
           variants=out)


# ── Right-click (Mac chat's decision item 0, 3 Dec): what a real secondary click shows, and that the app answers ───
def menu_items(t):
    """Context-menu items in an AX dump (menus outside the menu bar)."""
    out, ind = [], None
    for l in t.splitlines():
        m = re.match(r"(\s*)AXMenu\b", l)
        if m and "AXMenuBar" not in l:
            ind = len(m.group(1))
            continue
        if ind is not None:
            if len(l) - len(l.lstrip()) <= ind:
                ind = None
                continue
            if "AXMenuItem" in l:
                out.append(re.sub(r"\s*@-?\d+,-?\d+ \d+x\d+", "", l.strip())[:90])
    return out


def answers_after(tag):
    """Esc, then ⌘K must open the command bar (the app is not held by a menu loop)."""
    drive("key", "escape")
    time.sleep(1)
    n0 = axdump(f"rc-{tag}-before-cmdk")
    drive("key", "cmd+k")
    time.sleep(1.5)
    t = axdump(f"rc-{tag}-cmdk")
    ok = "Find or do anything" in t and "Find or do anything" not in n0
    drive("key", "escape")
    time.sleep(0.8)
    return ok and bool(pids())


@case("Right-click: what each surface shows, nothing that can lose work, app answers")
def right_click():
    spots = {}
    reset_state({"theme": "light"})
    launch(settle=4)
    open_doc(f"{FX}/five-pages.pdf", settle=4)
    _, _, win = main_centre()
    x, y, wd, ht = win
    targets = [("pdf-page", x + wd // 2 - 120, y + ht // 2), ("left-bar", x + 100, y + 330), ("tab-strip", x + 260, y + 18),
               ("tools-rail", x + wd - 95, y + 300), ("status-line", x + 160, y + ht - 12)]
    for name, px, py in targets:
        drive("move", px, py)
        time.sleep(0.4)
        drive("rclick", px, py)
        time.sleep(1.8)
        t = axdump(f"rc-{name}")
        r = {"at": [px, py], "items": menu_items(t), "screen": screen(f"rc-{name}")}
        r["answers_after_esc"] = answers_after(name)
        spots[name] = r
    quit_app()
    # a text field (Find in an Excel sheet) and a selected word on the PDF page
    reset_state({"theme": "light"})
    launch(settle=4)
    open_doc(f"{FX}/formats.xlsx", settle=5)
    press("Find ⌘F", role="AXButton", click=True)
    time.sleep(1.5)
    ft = axdump("rc-xlsx-find")
    m = re.search(r'AXTextField value="Find in Excel…" @(-?\d+),(-?\d+) (\d+)x(\d+)', ft)
    if m:
        fx, fy, fw, fh = map(int, m.groups())
        drive("click", fx + fw // 2, fy + fh // 2)
        time.sleep(0.4)
        type_keys("1234")
        drive("rclick", fx + fw // 2, fy + fh // 2)
        time.sleep(1.8)
        t = axdump("rc-find-field")
        spots["find-field"] = {"items": menu_items(t), "screen": screen("rc-find-field"), "answers_after_esc": answers_after("find-field")}
    _, _, win = main_centre()
    x, y, wd, ht = win
    drive("rclick", x + 300, y + 140)    # a cell
    time.sleep(1.8)
    t = axdump("rc-xlsx-cell")
    spots["xlsx-cell"] = {"items": menu_items(t), "screen": screen("rc-xlsx-cell"), "answers_after_esc": answers_after("xlsx-cell")}
    quit_app()
    risky = [(k, i) for k, r in spots.items() for i in r.get("items", []) if re.search(r"Reload|Back|Forward|Inspect|Open Link|Download", i)]
    stuck = [k for k, r in spots.items() if not r.get("answers_after_esc")]
    record("Right-click: what each surface shows, nothing that can lose work, app answers", "fail" if risky or stuck else "pass",
           f"menus: {[(k, r.get('items', [])[:6]) for k, r in spots.items()]}; items that could lose work: {risky}; app held after Esc: {stuck}",
           spots=spots)


# ── Patches 39–42 (D-241..D-244) on Mac: NEW-4 — ⌘O and ⌘P reach the app while a text box has focus ─────────────
@case("NEW-4 ⌘O and ⌘P work from a text box (Find field)")
def new4():
    def open_panel_up(wait=2.5):
        time.sleep(wait)
        _, wins = drive("windows")
        return any(l.startswith(NAME + "\t") and "Open a document" in l for l in wins.splitlines())
    ev = {}
    for key in ("cmd+o", "cmd+p"):
        reset_state({"theme": "light"})
        launch(settle=4)
        open_doc(f"{FX}/five-pages.pdf", settle=4)
        drive("key", "cmd+f")
        time.sleep(1.5)
        type_keys("page")
        time.sleep(0.5)
        t0 = axdump(f"new4-{key}-typing")
        ev[f"{key}-field_focused"] = 'value="page"' in t0
        drive("key", key)
        if key == "cmd+o":
            ev["cmd+o-panel"] = open_panel_up()
            ev["cmd+o-shot"] = screen("new4-cmdo")
            for _ in range(2):
                drive("key", "escape"); time.sleep(1)
        else:
            time.sleep(2.5)
            t = axdump("new4-cmdp")
            ev["cmd+p-card"] = bool(re.search(r'AXButton desc="Print \d+ page', t))
            ev["cmd+p-shot"] = shot("new4-cmdp")
            drive("key", "escape"); time.sleep(1)
        ev[f"{key}-alive"] = bool(pids())
        quit_app()
    ok = ev.get("cmd+o-panel") and ev.get("cmd+p-card")
    record("NEW-4 ⌘O and ⌘P work from a text box (Find field)", "pass" if ok else "fail",
           f"⌘O in the Find field opens the Open panel: {ev.get('cmd+o-panel')}; ⌘P opens the print card: {ev.get('cmd+p-card')}; "
           f"field had the typing: {ev.get('cmd+o-field_focused')}/{ev.get('cmd+p-field_focused')}", **ev)


def webcontent_reports():
    d = os.path.expanduser("~/Library/Logs/DiagnosticReports")
    try:
        return sorted(f for f in os.listdir(d) if f.startswith("com.apple.WebKit.WebContent"))
    except OSError:
        return []


@case("D-252 ten files at once: the tab on screen draws its page (patch 45 piece 12)")
def ten_files():
    """Mac build log 16/18 Nov: ten files handed over at once, the tab on screen (the tenth) kept its 'page 1'
    stand-in and its zoom at 100 % (the fit was never applied) for 20 s. Patch 45 piece 12 asks again for a page
    left as its stand-in. Six rounds: cold launch with ten files, and ten files handed to a running app, alternating."""
    names = [f"many{i:02d}.pdf" for i in range(1, 11)]
    for n in names:
        shutil.copy(f"{FX}/five-pages.pdf", f"{FX}/{n}")
    rounds, bad = [], []
    for r in range(6):
        reset_state({"theme": "light"})
        quit_app()
        cold = r % 2 == 0
        if cold:
            launch(*[f"{FX}/{n}" for n in names], settle=1)
        else:
            launch(settle=4)
            sh(["open", "-a", APP, *[f"{FX}/{n}" for n in names]], timeout=30)
        t0 = time.time()
        z, t, drawn, tabs, drawn_at, tabs_at = None, "", False, [], None, None
        while time.time() - t0 < 40:
            time.sleep(2)
            t = axdump(f"ten-{r}")
            z = zoom_percent(f"ten-{r}-z")
            drawn = z is not None and z != 100 and bool(re.search(r"of 5\b", t))
            tabs = [n for n in names if n in t]
            if drawn and drawn_at is None:
                drawn_at = round(time.time() - t0, 1)
            if len(tabs) == 10 and tabs_at is None:
                tabs_at = round(time.time() - t0, 1)
            if drawn and len(tabs) == 10:
                break
        rd = {"round": r, "how": "cold launch" if cold else "handed to running app", "tabs": len(tabs), "zoom": z,
              "drawn": drawn, "seconds": round(time.time() - t0, 1), "drawn_at": drawn_at, "ten_tabs_at": tabs_at,
              "missing": [n for n in names if n not in tabs], "error": ui_error(), "shot": shot(f"ten-{r}")}
        rounds.append(rd)
        if not drawn or len(tabs) != 10 or rd["error"]:
            bad.append(f"round {r} ({rd['how']}): drawn={drawn} zoom={z} tabs={len(tabs)}")
        quit_app()
    record("D-252 ten files at once: the tab on screen draws its page (patch 45 piece 12)", "fail" if bad else "pass",
           f"failed: {bad}" if bad else "6 of 6 rounds: ten tabs, the tab on screen drawn and fitted (" +
           ", ".join(f"{x['zoom']}% in {x['seconds']} s" for x in rounds) + ")", rounds=rounds)


@case("M-34 an Accessibility press on a collapsed rail button lands on it (patch 45 piece 1)")
def m34_probe():
    """What VoiceOver's VO-Space does: AXPress on the collapsed Mark rail's Rectangle button, then a real drag on
    the page. Before patch 45 (macOS 26): the press became a touch on the View rail, the drag drew nothing, and
    WebKit's content process sometimes crashed in _synthesizeMouseClick. Three fresh launches."""
    tries, bad = [], []
    before = webcontent_reports()
    for k in range(3):
        work = f"{FX}/m34-{k}.pdf"
        shutil.copy(f"{FX}/five-pages.pdf", work)
        reset_state({"theme": "light"})
        launch(settle=4)
        open_doc(work, settle=4)
        press("Mark 2")
        time.sleep(1.5)
        park()
        t = axdump(f"m34-{k}-before")
        frame = None
        for rail, its in rail_groups(t).items():
            for kind, lab, bx, by, bw, bh, dis, on in its:
                if lab == "Rectangle":
                    frame = [bx, by, bw, bh]
        rc, o = press("Rectangle", role="AXButton")
        time.sleep(1.2)
        park()
        _, _, win = main_centre()
        drive("drag", win[0] + 450, win[1] + 200, win[0] + 570, win[1] + 300)
        time.sleep(1.5)
        st = [re.sub(r"\s*@.*$", "", l.strip())[:90] for l in axdump(f"m34-{k}-after").splitlines() if "shape" in l][:2]
        d = {"try": k, "frame": frame, "press": o[:90], "status": st, "drew": any("1 shape" in x for x in st),
             "frame_is_icon": bool(frame and frame[2] <= 60), "shot": shot(f"m34-{k}")}
        tries.append(d)
        if not d["drew"]:
            bad.append(f"try {k}: no rectangle after the Accessibility press ({st})")
        if not d["frame_is_icon"]:
            bad.append(f"try {k}: collapsed Rectangle button's frame is {frame}, wider than its icon")
        quit_app()
    new = [f for f in webcontent_reports() if f not in before]
    if new:
        bad.append(f"WebKit content process crash reports: {new}")
    record("M-34 an Accessibility press on a collapsed rail button lands on it (patch 45 piece 1)", "fail" if bad else "pass",
           f"failed: {bad}" if bad else "3 of 3: the press selects Rectangle, the next drag draws it, the button's frame is its icon, no WebKit crash",
           tries=tries, new_webcontent_reports=new)


@case("M-36 typing straight after ⌘F lands in the Find field")
def m36_find_typing():
    """15-Intel lost the first letters typed 1.5 s after ⌘F (NEW-4, run 49264851389: 'page' became 'ge').
    Waits of 0.3, 0.8 and 1.5 s after ⌘F, two tries each, on a PDF; each try must leave the whole word in the field."""
    tries, bad = [], []
    for wait in (0.3, 0.8, 1.5):
        for k in range(2):
            reset_state({"theme": "light"})
            launch(settle=4)
            open_doc(f"{FX}/five-pages.pdf", settle=4)
            drive("key", "cmd+f")
            time.sleep(wait)
            type_keys("page")
            time.sleep(1.0)
            t = axdump(f"m36-{wait}-{k}")
            vals = re.findall(r'AXTextField value="([^"]*)" @\d+,\d+ 2\d\dx', t)
            d = {"wait": wait, "try": k, "field": vals[:1], "whole": "page" in vals}
            if not d["whole"]:
                d["shot"] = shot(f"m36-{wait}-{k}")
                bad.append(f"{wait} s, try {k}: field {vals[:1]}")
            tries.append(d)
            quit_app()
    record("M-36 typing straight after ⌘F lands in the Find field", "fail" if bad else "pass",
           f"failed: {bad}" if bad else "6 of 6: the whole word in the Find field after 0.3, 0.8 and 1.5 s", tries=tries)


# ── Patch 48 (Reader main a14b137, D-259) + engine on by default: WT-40 (a) and the engine itself ───────────────
@case("WT-40 (a) Find opened again shows the last words highlighted; typing replaces them")
def wt40_find_reopen():
    """Patch 48 piece 3: when Find opens again, the last search's words are highlighted (as words filled from a
    selection are, D-254), so typing replaces them. ⌘F, 'page', Return, Escape, ⌘F, 'five' → the field holds 'five'."""
    tries, bad = [], []
    for k in range(2):
        reset_state({"theme": "light"})
        launch(settle=4)
        open_doc(f"{FX}/five-pages.pdf", settle=4)
        drive("key", "cmd+f"); time.sleep(1.0)
        type_keys("page"); time.sleep(0.5)
        drive("key", "return"); time.sleep(1.5)
        drive("key", "escape"); time.sleep(1.0)
        t = axdump(f"wt40-{k}-closed")
        closed = not re.search(r'AXTextField value="page"', t)
        drive("key", "cmd+f"); time.sleep(1.5)
        t = axdump(f"wt40-{k}-reopened")
        reopened = re.findall(r'AXTextField value="([^"]*)" @\d+,\d+ 2\d\dx', t)[:1]
        type_keys("five"); time.sleep(1.0)
        t = axdump(f"wt40-{k}-typed")
        vals = re.findall(r'AXTextField value="([^"]*)" @\d+,\d+ 2\d\dx', t)[:1]
        d = {"try": k, "closed_by_escape": closed, "field_on_reopen": reopened, "field_after_typing": vals,
             "replaced": vals == ["five"]}
        if not d["replaced"]:
            d["shot"] = shot(f"wt40-{k}")
            bad.append(f"try {k}: reopened {reopened}, after typing {vals}")
        tries.append(d)
        quit_app()
    record("WT-40 (a) Find opened again shows the last words highlighted; typing replaces them",
           "fail" if bad else "pass", f"failed: {bad}" if bad else "2 of 2: 'page' shown on reopen, typing gave 'five'",
           tries=tries)


@case("Engine on by default: PDFs read in the engine, engines end with the app")
def engine_on():
    """D-259 (Arun's (b)): from patch 48 the Mac reads PDFs in an engine process by default. A plain launch and a
    PDF opened through the Open panel must start an engine (the same program with --chvd-engine), draw the page,
    and leave no engine running after Quit."""
    ev = {}
    reset_state({"theme": "light"})
    launch(settle=4)
    ev["engines_at_home"] = len(engine_pids())
    ok = open_doc(f"{FX}/five-pages.pdf", settle=5)[0]
    t = axdump("engine-on-open")
    z = zoom_percent("engine-on-z")
    ev.update({"opened": ok, "zoom": z, "page": bool(re.search(r"of 5\b", t)), "app_procs": len(pids()),
               "engines_with_pdf": len(engine_pids()),
               "engine_args": [a[:200] for p, a in _procs() if "--chvd-engine" in a][:3]})
    ev["shot"] = shot("engine-on-open")
    left_before = len(ENGINE_LEFT)
    quit_app()
    time.sleep(2)
    ev["engines_after_quit"] = len(engine_pids())
    ev["engine_outlived_app"] = len(ENGINE_LEFT) > left_before
    ok_all = (ok and ev["page"] and ev["app_procs"] == 1 and ev["engines_with_pdf"] >= 1
              and ev["engines_after_quit"] == 0 and not ev["engine_outlived_app"])
    record("Engine on by default: PDFs read in the engine, engines end with the app", "pass" if ok_all else "fail",
           f"engines with the PDF open: {ev['engines_with_pdf']}, app processes: {ev['app_procs']}, page drawn: "
           f"{ev['page']} (zoom {z}), engines after Quit: {ev['engines_after_quit']}, outlived app: "
           f"{ev['engine_outlived_app']}", **ev)


# ── Patch 49 (Reader main b3edb68, D-261): N-9 (b) text formats selectable; AT-55 reading place kept by page ──────
@case("N-9 (b) words of a text or Markdown file can be selected and fill Find")
def n9b_text_select():
    """Patch 49: the words of a Word, Markdown or text file are selectable (user-select: text on the document's own
    text). A double-click on a word selects it; ⌘F then opens Find with that word (selected words fill Find, D-254)."""
    res, bad = [], []
    for name, word in (("notes.txt", "Plain"), ("notes.md", "Notes")):
        reset_state({"theme": "light"})
        launch(settle=4)
        open_doc(f"{FX}/{name}", settle=4)
        t = axdump(f"n9b-{name}-open")
        m = None
        for l in t.splitlines():
            if (f'desc="{word}"' in l or f'value="{word}' in l or word in l) and ("AXStaticText" in l or "AXHeading" in l):
                m = re.search(r"@(-?\d+),(-?\d+) (\d+)x(\d+)", l)
                if m:
                    break
        d = {"file": name, "word": word, "found_text": bool(m)}
        if m:
            x, y, w, h = map(int, m.groups())
            drive("click", x + min(12, max(4, w // 8)), y + h // 2, "--double")
            time.sleep(0.8)
            d["shot_selected"] = shot(f"n9b-{name}-selected")
            drive("key", "cmd+f"); time.sleep(1.5)
            t2 = axdump(f"n9b-{name}-find")
            vals = re.findall(r'AXTextField value="([^"]*)" @\d+,\d+ 2\d\dx', t2)[:1]
            d["find_field"] = vals
            d["filled"] = vals == [word]
            drive("key", "escape"); time.sleep(0.5)
        if not d.get("filled"):
            d["shot"] = shot(f"n9b-{name}-fail")
            bad.append(f"{name}: find field {d.get('find_field')}")
        res.append(d)
        quit_app()
    record("N-9 (b) words of a text or Markdown file can be selected and fill Find", "fail" if bad else "pass",
           f"failed: {bad}" if bad else "notes.txt 'Plain' and notes.md 'Notes' fill Find after a double-click", tries=res)


@case("AT-55 reading place kept when going Home and back")
def at55_place():
    """Patch 49 piece 2 (AT-55) changes how the reading place is stored and restored (by page and the way down it).
    On the Mac the layout doesn't switch, so this is the regression check: move well into a 500-page PDF, go Home,
    come back with ⌘1, and the page must be the same."""
    # the Reader's status says "page N of 500"; Home's recent-file card says "Page N of 500" — read only the Reader's
    pg = lambda tx: [int(a) for a in re.findall(r"(?<![A-Za-z])page (\d+) of 500", tx)][:1]
    reset_state({"theme": "light"})
    launch(settle=4)
    open_doc(f"{FX}/many-pages.pdf", settle=5)
    w = window_up(3)
    m = re.search(r"\t(\d+),(\d+) (\d+)x(\d+)", w or "")
    if m:
        x, y, wd, ht = map(int, m.groups())
        drive("click", x + wd // 2, y + ht // 2); time.sleep(0.8)
    for _ in range(3):
        drive("key", "pagedown"); time.sleep(0.4)
    drive("key", "end"); time.sleep(2.5)
    t = axdump("at55-before")
    before = pg(t)
    ev = {"before": before, "shot_before": shot("at55-before")}
    press("Home"); time.sleep(2.5)
    th = axdump("at55-home")
    ev["home_showing"] = bool(re.search(r'AXButton desc="many-pages\.pdf Page \d+ of 500', th))
    ev["home_card"] = re.findall(r'many-pages\.pdf Page \d+ of 500', th)[:1]
    # back to the document through its tab (⌘1 does nothing on Home)
    rc, o = press("many-pages.pdf", role="AXStaticText", click=True)
    ev["back_by"] = f"tab click ({o[:60]})"
    time.sleep(3)
    after = pg(axdump("at55-after"))
    ev.update({"after": after, "shot_after": shot("at55-after")})
    quit_app()
    if not before or before[0] <= 1:
        record("AT-55 reading place kept when going Home and back", "info", f"could not move off page 1 (status {before})", **ev)
    else:
        ok = after == before
        record("AT-55 reading place kept when going Home and back", "pass" if ok else "fail",
               f"page {before[0]} before Home, {after} after ⌘1", **ev)


def main():
    if A.suite == "pw":
        t4_6()
        m18()
        return
    if A.suite == "mark":
        m27()
        return
    if A.suite == "p29":
        p29()
        return
    if A.suite == "m29":
        m29_probe()
        return
    if A.suite == "p36":
        p36()
        return
    if A.suite == "m30":
        m30_bisect()
        return
    if A.suite == "m31":
        m30_bisect()
        p26()
        return
    if A.suite == "railse":
        rails(only_passes="e")
        return
    if A.suite == "p47":
        ten_files()
        m36_find_typing()
        m34_probe()
        rails()
        p29()
        p26()
        return
    if A.suite == "p49":
        engine_on()
        n9b_text_select()
        at55_place()
        ten_files()
        m36_find_typing()
        wt40_find_reopen()
        m34_probe()
        rails()
        p29()
        p26()
        return
    if A.suite == "p48":
        engine_on()
        ten_files()
        m36_find_typing()
        wt40_find_reopen()
        m34_probe()
        rails()
        p29()
        p26()
        return
    if A.suite == "m36":
        m36_find_typing()
        return
    if A.suite == "p42":
        m36_find_typing()
        new4()
        p36()
        right_click()
        return
    if A.suite == "p45":
        ten_files()
        m34_probe()
        p26()
        return
    if A.suite == "rclick":
        right_click()
        return
    if A.suite == "rails":
        rails()
        p29()   # before P26: P26 leaves the pointer resting on the View rail, which then covers the Mark rail
        p26()
        return
    if A.suite == "shared":
        m27()
        p29()
        stall()
        p26()
        p25()
        t4_0()
        t4_0d()
        m_shared()
        m14()
        t3_5()
        return
    if A.suite == "print":
        t4_7()
        reset_state({"theme": "light"})
        launch(settle=3)
        ok, _ = open_doc(f"{FX}/five-pages.pdf")
        record("print: five-pages opened for the landscape check", "info", f"opened={ok}; panel waits {PANEL_WAITS}; retries {PANEL_RETRIES}")
        quit_app()
        return
    if A.suite == "diag":
        t4_0b()
        t4_0()
        reset_state({"theme": "light"})
        launch(settle=4)
        ok, _ = open_doc(f"{FX}/five-pages.pdf")
        record("diag open panel", "pass" if ok else "fail", f"opened={ok}", exceptions=exceptions_in(app_log()), shot=shot("diag-after-open"))
        quit_app()
        t4_0c()
        t5_10()
        return
    _, trust = drive("trust")
    record("env", "info", trust.replace("\n", "; "), sw=sh("sw_vers")[1], arch=sh("uname -m")[1],
           cpu=sh("sysctl -n machdep.cpu.brand_string")[1], displays=drive("displays")[1])
    t1_6()
    t4_0b()
    t4_0()
    t5_10()
    t3_7()
    t4_14()
    t4_12()
    t4_7()
    t4_8()
    t3_5()
    t4_6()
    m18()
    if A.runs > 0:
        t2(A.runs)
    if A.suite == "full":
        t4_0c()
        t3_1()
        t3_2()
        t3_3()
        t4_9()
        t4_15()
        t5_1()
        t5_3()
        t5_4()
        t5_7()
        t5_8()
        t5_9()
        t5_5()
    quit_app()
    log("done")


main()
