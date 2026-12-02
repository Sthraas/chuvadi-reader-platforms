"""W-2 and WT-28: a person's worker dies, and they reload the page at once, before the gateway has heard of the
death. Before W-2 that reload landed on "Your session stopped. Please reload the page to start again." and needed a
second reload. Now it must land on the gateway's page that says what happened, with Start again, and Start again must
give a working portal on a fresh worker. Repeated, because the race is a matter of milliseconds. Development sign-in.

Usage: python3 worker_lost.py <portal base> <data root> <gateway log> [--browser …] [--runs N]
"""
import os
import re
import signal
import sys
import time

from playwright.sync_api import sync_playwright

from pdfs import sign_in_as, sign_out

base, root, log = sys.argv[1].rstrip("/"), sys.argv[2], sys.argv[3]
engine = sys.argv[sys.argv.index("--browser") + 1] if "--browser" in sys.argv else "chromium"
runs = int(sys.argv[sys.argv.index("--runs") + 1]) if "--runs" in sys.argv else 4
results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS" if ok else "FAIL") + ": " + name + (" — " + str(detail).replace("\n", " ") if detail != "" else ""))


def workers():
    w = os.path.join(root, "workers")
    return set(os.listdir(w)) if os.path.isdir(w) else set()


def pid_of(key):
    found = re.findall(r"Worker %s started \(pid (\d+)\)" % re.escape(key[:8]), open(log, errors="replace").read())
    return int(found[-1]) if found else None


def launch(p):
    if engine == "chrome":
        return p.chromium.launch(channel="chrome", args=["--no-sandbox"])
    return getattr(p, "chromium" if engine == "chromium" else engine).launch()


def text(page):
    return " | ".join(t.strip() for t in page.locator("body").inner_text().split("\n") if t.strip())


start = os.path.getsize(log)
with sync_playwright() as p:
    for run in range(1, runs + 1):
        # A browser per run, closed outright: Chrome once hung closing a context here (3 Dec), not the portal.
        b = launch(p)
        ctx = b.new_context()
        who = sign_in_as(ctx, base, "lost")
        page = ctx.new_page()
        before = workers()
        page.goto(base + "/library")
        page.wait_for_selector("nav.leftbar", timeout=60000)
        key = next(iter(workers() - before), None)
        pid = pid_of(key) if key else None
        if pid is None:
            check("run %d: the person's worker is found" % run, False)
            b.close()
            continue
        os.kill(pid, signal.SIGKILL)
        try:
            page.reload(wait_until="commit", timeout=30000)
        except Exception:  # noqa: BLE001  the page's own reload (Blazor) may overtake ours; either lands below
            pass
        try:
            page.wait_for_selector("text=Your documents were closed", timeout=20000)
            seen = text(page)
            check("run %d: a reload right after the death says what happened (never 'Your session stopped')" % run,
                  "Your session stopped" not in seen and "Start again" in seen, seen[:160])
        except Exception as ex:  # noqa: BLE001
            check("run %d: a reload right after the death says what happened (never 'Your session stopped')" % run, False,
                  str(ex)[:60] + " | " + text(page)[:160])
            b.close()
            continue
        try:
            page.click("a:has-text('Start again')")
            page.wait_for_selector("nav.leftbar >> text=Upload", timeout=45000)
            new_pid = pid_of(key)
            check("run %d: Start again gives a working portal on a fresh worker, back where they were" % run,
                  new_pid not in (None, pid) and page.url.startswith(base + "/library"), "%s, pid %s" % (page.url.replace(base, ""), new_pid))
        except Exception as ex:  # noqa: BLE001
            check("run %d: Start again gives a working portal on a fresh worker, back where they were" % run, False, str(ex)[:160])
        sign_out(ctx, base)
        b.close()

with open(log, errors="replace") as f:
    f.seek(start)
    fresh = f.read()
check("WT-28: the new workers log no antiforgery token they could not decrypt", "antiforgery token could not be decrypted" not in fresh,
      fresh.count("antiforgery token could not be decrypted"))
sys.exit(0 if all(results) else 1)
