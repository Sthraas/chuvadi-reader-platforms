#!/usr/bin/env python3
"""D-07 window size changes (test tooling only): split-screen-like narrow and wide windows, and a freeform
window resized live. The layout must switch phone <-> tablet at the right width, keep the open document
on the same page, never overflow sideways, and not crash.

    window.py <out-dir> <fixtures-dir>
"""
import os
import re
import sys
import time

from lib import PKG, Cdp, Results, adb, component, open_with, pid, push_media, screencap, sh

OUT, FX = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
R = Results(OUT, "window")
cdp = Cdp()
COMP = component()

STATE = r"""(() => { const pg = [...document.querySelectorAll('.rpage')].map(p => p.getBoundingClientRect()).findIndex(r => r.bottom > innerHeight * 0.35);
  return { url: location.pathname, shell: document.documentElement.getAttribute('data-shell'), inner: [innerWidth, innerHeight],
    overflow: document.documentElement.scrollWidth - innerWidth, rendered: document.querySelectorAll('.rpage svg').length, page: pg + 1,
    tab: ((document.querySelector('.rtab.active .rtab-name') || document.querySelector('.ph-t')) || {}).textContent || null }; })()"""


def shot(name):
    screencap(os.path.join(OUT, name + ".png"))


def state(wait_s=12):
    end = time.time() + wait_s
    st = None
    while time.time() < end:
        try:
            st = cdp.js(STATE)
            if st and st.get("rendered", 0) > 0:
                return st
        except Exception as e:
            st = {"error": str(e)[:160]}
            cdp.close()
        time.sleep(1)
    return st


def phys():
    m = re.search(r"Physical size: (\d+)x(\d+)", sh("wm size"))
    d = re.search(r"Physical density: (\d+)", sh("wm density"))
    return int(m.group(1)), int(m.group(2)), int(d.group(1))


W, H, DPI = phys()
DP = lambda px: round(px * 160 / DPI)
tablet = DP(min(W, H)) >= 600
sh(f"am start -W -n {COMP}")
cdp.connect(60)
cdp.wait("!!(window.Blazor && Blazor.navigateTo) && document.getElementById('app').children.length > 0", 60)
uri = push_media(os.path.join(FX, "doc-12p.pdf"), "win-doc.pdf")
open_with(uri, wait=True)
cdp.wait("document.querySelectorAll('.rpage svg').length > 0", 40)
time.sleep(2)
# go to page 5 so "same page" means something
# R32b: rounds before 32 started this check on page 1 (my scrollIntoView didn't move the page), so "same page" was
# never really tested. Scroll the element that scrolls the pages, check the page box says 4-6, and say so if not.
for _ in range(3):
    cdp.js("(() => { const pg = document.querySelectorAll('.rpage')[4]; if (!pg) return; let e = pg.parentElement;"
           " while (e && !(e.scrollHeight > e.clientHeight + 2 && /auto|scroll/.test(getComputedStyle(e).overflowY))) e = e.parentElement;"
           " if (e) e.scrollTop += pg.getBoundingClientRect().top - e.getBoundingClientRect().top + 4; else pg.scrollIntoView(); })()")
    time.sleep(2)
    if 4 <= (state().get("page") or 0) <= 6:
        break
s0 = state()
R.check("D-07 setup: the document is on page 5 (±1) before the window changes", 4 <= (s0.get("page") or 0) <= 6, {"start_page": s0.get("page")})
shot("start")

# 1. Display size changes: the same configuration change a split-screen half or a third produces for the app.
steps = []
sizes = ([("half", W // 2, H), ("third", W // 3, H), ("full", W, H)] if tablet else
         [("wide (like a tablet half)", int(H * 0.9), H), ("full", W, H)])
START_PID = pid()
for name, w, h in sizes:
    if name == "full":
        sh("wm size reset")
    else:
        sh(f"wm size {w}x{h}")
    time.sleep(4)
    st = state()
    st["step"] = name
    st["dp_width"] = DP(w)
    st["alive"] = bool(pid())
    st["pid"] = pid()            # AT-55: was the app restarted at this step?
    time.sleep(6)                # AT-55 (R32c): page 1 at 4 s, back on 5 later? Read it again at 10 s.
    st["page_at_10s"] = state().get("page")
    st["system_dialog"] = "isn't responding" in sh("uiautomator dump /sdcard/w.xml >/dev/null 2>&1; cat /sdcard/w.xml")
    steps.append(st)
    shot("size-" + name.split()[0])
sh("wm size reset")
time.sleep(2)

want = lambda st: "phone" if st["dp_width"] < 600 else "tablet"
wrong_shell = [s for s in steps if s.get("shell") and s.get("shell") != want(s)]
moved = [s for s in steps if s.get("page") and s0.get("page") and abs(s["page"] - s0["page"]) > 1]
over = [s for s in steps if (s.get("overflow") or 0) > 0]
dead = [s for s in steps if not s["alive"] or not s.get("rendered")]
R.check("D-07a window narrower/wider: layout switches phone <-> tablet at 600 dp", not wrong_shell and not dead, {"start": s0, "steps": steps})
R.check("D-07b window size changes keep the document open on the same page (±1)", not moved and not dead, {"start_page": s0.get("page"), "start_pid": START_PID, "pages": [(s["step"], s.get("page"), s.get("page_at_10s"), s.get("tab"), s.get("pid"), s.get("system_dialog")) for s in steps]})
R.check("D-07c no sideways overflow at any size", not over, [(s["step"], s.get("overflow")) for s in steps])

# 2. A real freeform window, resized live (developer option; recorded if the image doesn't allow it).
sh("settings put global enable_freeform_support 1")
sh("settings put global force_resizable_activities 1")
sh(f"am force-stop {PKG}")
time.sleep(1)
started = sh(f"am start -W --windowingMode 5 -n {COMP}")
time.sleep(4)
acts = sh("dumpsys activity activities")
m = re.search(r"Task\{[0-9a-f]+ #(\d+)[^\n]*A=\d+:" + re.escape(PKG), acts)
task = m.group(1) if m else None
mode = re.findall(r"mode=(\w+)", acts[acts.find(PKG):acts.find(PKG) + 3000]) if PKG in acts else []
free = []
if task:
    cdp.close()
    cdp.connect(60)
    cdp.wait("!!(window.Blazor && Blazor.navigateTo) && document.getElementById('app').children.length > 0", 60)
    open_with(uri, wait=True)      # the freeform start is a fresh start: open the document again
    cdp.wait("document.querySelectorAll('.rpage svg').length > 0", 40)
    time.sleep(2)
    for name, (l, t, r, b) in (("small", (60, 120, 60 + int(W * 0.45), 120 + int(H * 0.5))),
                               ("large", (40, 80, 40 + int(W * 0.9), 80 + int(H * 0.8)))):
        res = sh(f"am task resize {task} {l} {t} {r} {b}")
        time.sleep(4)
        st = state(20) or {}
        st.update({"step": name, "resize": res.strip()[:80], "alive": bool(pid())})
        free.append(st)
        shot("freeform-" + name)
R.check("D-07d freeform window resized live: app alive, document still there, no sideways overflow",
        "n/a (no freeform task on this image)" if not task else all(s["alive"] and s.get("rendered") and (s.get("overflow") or 0) <= 0 for s in free),
        {"start": started.strip()[-200:], "task": task, "mode": mode[:3], "steps": free})
sh("settings put global enable_freeform_support 0")
sh("settings put global force_resizable_activities 0")
sh(f"am force-stop {PKG}")
sh(f"am start -W -n {COMP}")
time.sleep(3)

log = adb("logcat", "-d", "-v", "epoch")
fatal = [l for l in log.splitlines() if ("FATAL EXCEPTION" in l) or (f"ANR in {PKG}" in l)]
R.check("R-10 no crash / ANR during the window checks", not fatal, fatal[:5])
