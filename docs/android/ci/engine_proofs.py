#!/usr/bin/env python3
"""D-202 step 4 proofs on the booted emulator, with the test-only build (-p:ChuvadiEngineProbe=true).

EngineProofActivity drives the real Android engine host and the kit's own EngineConnection with the engine's testing
requests (Platform/EngineProbe/EngineProofs.cs): first start (E2), 8 MB of recursion on a pool thread, a runaway heap,
memory outside the heap past the whole-process stop, an endless loop, a stack overflow and a fast-fail, a writing job's
own engine, and the processes ending. Each case must end or refuse in the engine while the app lives, and the next
request must be served. Every line "PROOF <name> PASS|FAIL <detail>" becomes a check.

    engine_proofs.py <apk> <results-dir>
"""
import json
import os
import re
import subprocess
import sys
import time

APK, OUT = sys.argv[1:3]
PKG = "in.chuvadi.reader"
os.makedirs(OUT, exist_ok=True)


def adb(*args, timeout=180):
    return subprocess.run(["adb", *args], capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL).stdout


adb("uninstall", PKG)
print(adb("install", "-r", APK, timeout=600).strip()[-200:])
adb("logcat", "-c")
adb("shell", "am", "start", "-n", f"{PKG}/in.chuvadi.reader.EngineProofActivity")

# Run 105: Android froze an engine (a sync Binder call to it then got "frozen apps", error -32, and Android ended it).
# Sample the engine processes' state every second while the proofs run, to see when and why.
import threading
states, sampling = [], True


def sample():
    while sampling:
        text = adb("shell", "dumpsys", "activity", "processes", timeout=30)
        stamp = time.strftime("%H:%M:%S")
        for block in re.split(r"\n(?=\s*\*?\s*(?:APP|PERS|SVC)?\s*\*?\s*ProcessRecord|\s*Proc #)", text):
            if ":engine" in block or ":tool" in block:
                keep = [ln.strip() for ln in block.splitlines()
                        if re.search(r"ProcessRecord|Proc #|oom:|curProcState|setAdj|frozen|Frozen|freez", ln)]
                states.append(stamp + "  " + " | ".join(keep)[:600])
        time.sleep(1)


threading.Thread(target=sample, daemon=True).start()
lines, done = [], None
end = time.time() + 600
while time.time() < end and not done:
    time.sleep(2)
    lines = [ln.split("ChuvadiProof: ", 1)[1].strip() for ln in adb("logcat", "-d", "-s", "ChuvadiProof:I").splitlines()
             if "ChuvadiProof: " in ln]
    done = next((ln for ln in lines if ln.startswith(("PROOFS DONE", "PROOFS ERROR"))), None)

sampling = False
with open(os.path.join(OUT, "engine-process-states.txt"), "w") as f:
    f.write("\n".join(states))
with open(os.path.join(OUT, "engine-proofs-log.txt"), "w") as f:
    f.write(adb("logcat", "-d", "-v", "time", "Chuvadi:V", "ChuvadiProof:V", "DEBUG:V", "libc:V", "ActivityManager:I", "lowmemorykiller:V", "lmkd:V", "AndroidRuntime:V", "monodroid:V", "mono-rt:V", "DOTNET:V", "*:S"))
results = []
for ln in lines:
    m = re.match(r"PROOF (.+) (PASS|FAIL) ?(.*)$", ln)
    if m:
        results.append({"check": m.group(1), "pass": m.group(2) == "PASS", "detail": m.group(3)})
    print(ln)
app_alive = bool(adb("shell", "pidof", PKG).strip())
results.append({"check": "the app's own process lived through every case", "pass": app_alive, "detail": ""})
if not done or not done.startswith("PROOFS DONE"):
    results.append({"check": "the proofs ran to the end", "pass": False, "detail": done or "timed out"})
with open(os.path.join(OUT, "engine-proofs.json"), "w") as f:
    json.dump(results, f, indent=2)
failed = [r for r in results if not r["pass"]]
for r in failed:
    print(f"::error::engine proof failed: {r['check']} — {r['detail']}")
print(f"{len(results) - len(failed)}/{len(results)} engine proofs passed")
sys.exit(1 if failed else 0)
