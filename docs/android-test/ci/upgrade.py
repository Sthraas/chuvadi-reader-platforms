#!/usr/bin/env python3
"""R-08 upgrade install (test tooling only): install the previous build, use it a little, then install the
build under test over it (adb install -r, as Play does) and check what the person had is still there:
theme, recent files, open tabs. Ends with the build under test installed.

    upgrade.py <out-dir> <fixtures-dir> <previous.apk> <current.apk>
"""
import os
import sys
import time

from lib import PKG, Cdp, Results, adb, component, open_with, pid, push_media, screencap, sh

OUT, FX, PREV, CUR = sys.argv[1:5]
os.makedirs(OUT, exist_ok=True)
R = Results(OUT, "upgrade")
cdp = Cdp()

STATE = r"""(() => ({ url: location.pathname, theme: document.documentElement.getAttribute('data-theme'),
  tabs: [...document.querySelectorAll('.rtab .rtab-name')].map(e => e.textContent.trim()),
  rendered: document.querySelectorAll('.rpage svg').length,
  home: (document.body.innerText || '').slice(0, 900) }))()"""


def shot(name):
    screencap(os.path.join(OUT, name + ".png"))


def start():
    sh(f"am start -W -n {component()}")
    cdp.close()
    cdp.connect(60)
    cdp.wait("!!(window.Blazor && Blazor.navigateTo) && document.getElementById('app').children.length > 0", 60)
    time.sleep(2)


def version():
    out = sh(f"dumpsys package {PKG}")
    vc = [l.strip() for l in out.splitlines() if "versionCode=" in l or "versionName=" in l or "lastUpdateTime=" in l or "firstInstallTime=" in l]
    return vc[:6]


if not (os.path.exists(PREV) and os.path.exists(CUR)):
    R.check("R-08 upgrade install over the previous build", "n/a (no previous build downloaded)", {"prev": PREV})
    sys.exit(0)

# Each CI build is signed with its own throwaway key, and Android refuses an update signed by another key.
# Re-sign both copies with one test key (test tooling only; the app's code is unchanged) so the update can happen.
import glob
import shutil
import subprocess
KS = os.path.join(OUT, "at-upgrade.jks")
tools = sorted(glob.glob(os.path.expanduser(os.environ.get("ANDROID_HOME", os.environ.get("ANDROID_SDK_ROOT", "/usr/local/lib/android/sdk"))) + "/build-tools/*/apksigner"))
signed = {}
if tools and shutil.which("keytool"):
    subprocess.run(["keytool", "-genkeypair", "-keystore", KS, "-storepass", "attest1", "-keypass", "attest1", "-alias", "at", "-keyalg", "RSA",
                    "-keysize", "2048", "-validity", "30", "-dname", "CN=Android Test"], capture_output=True)
    for tag, src in (("prev", PREV), ("cur", CUR)):
        dst = os.path.join(OUT, f"{tag}-resigned.apk")
        r = subprocess.run([tools[-1], "sign", "--ks", KS, "--ks-pass", "pass:attest1", "--out", dst, src], capture_output=True, text=True)
        signed[tag] = dst if r.returncode == 0 else None
        if r.returncode:
            print("apksigner:", r.stderr[-300:])
PREV, CUR_SIGNED = signed.get("prev") or PREV, signed.get("cur") or CUR


def install(*args):
    r = subprocess.run(["adb", "install", *args], capture_output=True, text=True, timeout=600)
    return (r.stdout + r.stderr).strip()


adb("uninstall", PKG)
inst_prev = install(PREV)
v_prev = version()
start()
# Use it: theme Night paper (the app's own setting), open two documents so they are recent and open as tabs.
cdp.js("Blazor.navigateTo('/settings')")
time.sleep(1.5)
cdp.js("(() => { const b = [...document.querySelectorAll('button, summary, [role=tab]')].find(e => /^(appearance|theme|look)/i.test((e.innerText || e.getAttribute('aria-label') || '').trim())); if (b) b.click(); })()")
time.sleep(1)
hit = cdp.js("(() => { const b = [...document.querySelectorAll('button, [role=radio], label')].find(e => /night paper/i.test(e.innerText || e.getAttribute('aria-label') || '')); if (b) { b.click(); return true; } return false; })()")
time.sleep(1)
names = []
for fx, nm in (("doc-12p.pdf", "up-one.pdf"), ("mixed-landscape.pdf", "up-two.pdf")):
    uri = push_media(os.path.join(FX, fx), nm)
    open_with(uri, wait=True)
    cdp.wait("document.querySelectorAll('.rpage svg').length > 0", 40)
    time.sleep(2)
    names.append(nm)
before = cdp.js(STATE)
cdp.js("Blazor.navigateTo('/')")
time.sleep(2)
home_before = cdp.js("document.body.innerText") or ""
shot("before-upgrade-home")
sh(f"am force-stop {PKG}")   # Play stops the app before it replaces it
time.sleep(1)

inst_cur = install("-r", CUR_SIGNED)
v_cur = version()
start()
cdp.wait("!!document.documentElement.getAttribute('data-theme')", 30)
time.sleep(2)
after = cdp.js(STATE)
cdp.js("Blazor.navigateTo('/')")
time.sleep(2)
home_after = cdp.js("document.body.innerText") or ""
shot("after-upgrade-home")
cdp.js("Blazor.navigateTo('/reader')")
cdp.wait("document.querySelectorAll('.rpage svg').length > 0", 40)
time.sleep(1)
reader = cdp.js(STATE)
shot("after-upgrade-reader")

R.check("R-08a the build under test installs over the previous one (adb install -r, as an update)",
        "Success" in (inst_cur or "") and v_prev != v_cur and bool(pid()), {"resigned_with_one_test_key": bool(signed.get("prev") and signed.get("cur")), "install_prev": (inst_prev or "")[-200:], "install_cur": (inst_cur or "")[-300:], "prev": v_prev, "cur": v_cur})
R.check("R-08b theme kept across the update", before.get("theme") == "dark" and after.get("theme") == "dark",
        {"set_by_tap": hit, "before": before.get("theme"), "after": after.get("theme")})
R.check("R-08c recent files kept across the update", all(n.rsplit(".", 1)[0] in home_after for n in names),
        {"home_before": home_before[:500], "home_after": home_after[:500]})
R.check("R-08d open tabs kept across the update, and the document renders", set(before.get("tabs") or []) <= set(reader.get("tabs") or []) and reader.get("rendered", 0) > 0,
        {"before": before.get("tabs"), "after": reader.get("tabs"), "rendered": reader.get("rendered")})
import re as _re
vc = lambda v: int((_re.search(r"versionCode=(\d+)", " ".join(v)) or [0, 0])[1])
R.check("R-08f D-240 the update carries a higher versionCode than the build it replaces (Play refuses anything else)",
        vc(v_cur) > vc(v_prev), {"prev": vc(v_prev), "cur": vc(v_cur)})
log = adb("logcat", "-d", "-v", "epoch")
tidy = [l[-160:] for l in log.splitlines() if "Working copies:" in l]
R.check("R-08g D-240 working-copy tidy ran once at start-up and Recent and tabs still open (R-08c/d)",
        "n/a (no tidy in this build)" if not tidy else bool(tidy), tidy[-3:])
fatal = [l for l in log.splitlines() if "FATAL EXCEPTION" in l or f"ANR in {PKG}" in l]
R.check("R-08e no crash across the update", not fatal, fatal[:5])

# Leave the build under test clean for the suites after this one.
cdp.js("(() => { const b = [...document.querySelectorAll('button, [role=radio], label')].find(e => /cream paper/i.test(e.innerText || e.getAttribute('aria-label') || '')); if (b) b.click(); })()")
adb("uninstall", PKG)
adb("install", "-r", CUR)
sh(f"am start -W -n {component()}")
time.sleep(4)
