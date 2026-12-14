#!/usr/bin/env python3
"""Page-box drift (test tooling only): the page box must show the page that is actually on screen,
and stay there — after a cold Open with, after reopening an open file, after Next page, after rotation.

    drift.py <out-dir> <fixtures-dir>
"""
import json
import os
import sys
import time

from lib import Cdp, PKG, Results, component, open_with, portrait_rotation, push_media, screencap, set_rotation, sh

OUT, FX = sys.argv[1], sys.argv[2]
R = Results(OUT, "drift")
cdp = Cdp()

# Page box value, and the page whose box covers the middle of the visible desk (what the person sees).
STATE = r"""(() => { const box = (document.querySelector('.ph-pager')?.textContent || document.querySelector('.tb-pg-box')?.value || '').trim();
  const desk = [...document.querySelectorAll('.rdesk')].find(e => e.getBoundingClientRect().width > 0);
  if (!desk) return {box, shown: null};
  const d = desk.getBoundingClientRect(); const mid = d.top + d.height / 2; let shown = null;
  [...document.querySelectorAll('.rpage-wrap')].forEach((w, i) => { const r = w.getBoundingClientRect(); if (r.top <= mid && r.bottom >= mid && r.width > 0) shown = i + 1; });
  return {box, boxPage: parseInt(box, 10) || null, shown, rendered: document.querySelectorAll('.rpage svg').length,
          tab: ((document.querySelector('.rtab.active .rtab-name') || document.querySelector('.ph-t')) || {}).textContent?.trim()}; })()"""


def watch(seconds=6, every=0.5):
    out = []
    end = time.time() + seconds
    while time.time() < end:
        try:
            out.append(cdp.js(STATE))
        except Exception:
            cdp.close()
        time.sleep(every)
    return out


def steady(samples, want=None):
    """The last two-thirds of the samples: box == page on screen (== want when given), no change."""
    tail = [s for s in samples[len(samples) // 3:] if s and s.get("shown")]
    if not tail:
        return False
    return all(s["boxPage"] == s["shown"] and (want is None or s["shown"] == want) for s in tail)


def brief(samples):
    return [(s.get("boxPage"), s.get("shown")) for s in samples if s]


def wait_doc(name):
    cdp.close()
    cdp.connect(60)
    return cdp.wait(f"(() => {{ const t = ((document.querySelector('.rtab.active .rtab-name') || document.querySelector('.ph-t')) || {{}}).textContent || '';"
                    f" return t.trim().startsWith('{name}') && document.querySelectorAll('.rpage svg').length > 0; }})()", 60)


set_rotation(portrait_rotation())
sh(f"pm clear {PKG}")
uri = push_media(os.path.join(FX, "doc-12p.pdf"), "drift-doc.pdf")
uri2 = push_media(os.path.join(FX, "mixed-landscape.pdf"), "drift-wide.pdf")

# 1. Cold Open with on a fresh install: page 1, and it stays 1.
open_with(uri)
wait_doc("drift-doc")
s = watch(8)
R.check("DR-1 cold Open with: page box says 1, page 1 is on screen, and it stays", steady(s, 1), {"(box, on screen)": brief(s)})

# 2. Go to page 5 the way a person does (tablet: Next page ×4; phone: four swipes); box follows and stays.
import re, subprocess
phone = cdp.js("document.documentElement.getAttribute('data-shell')") == "phone"
def wv():
    from lib import ui_dump
    m = re.search(r'class="android.webkit.WebView"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', ui_dump())
    return tuple(map(int, m.groups()))
b = wv(); dpr = cdp.js("devicePixelRatio")
for _ in range(4):
    if phone:
        d = cdp.js("(() => { const r = [...document.querySelectorAll('.rdesk')].find(e => e.getBoundingClientRect().width > 0).getBoundingClientRect(); return [r.left, r.top + r.height / 2, r.width]; })()")
        y = int(b[1] + d[1] * dpr); x1 = int(b[0] + (d[0] + d[2] * 0.85) * dpr); x2 = int(b[0] + (d[0] + d[2] * 0.15) * dpr)
        sh(f"input swipe {x1} {y} {x2} {y} 250")
    else:
        n = cdp.js("(() => { const e = document.querySelector('[aria-label^=\"Next page\"], [title^=\"Next page\"]'); if (!e) return null; const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
        sh(f"input tap {int(b[0] + n[0] * dpr)} {int(b[1] + n[1] * dpr)}")
    time.sleep(1.2)
s = watch(5)
R.check("DR-2 after moving on four pages: box says 5, page 5 is on screen, and it stays", steady(s, 5), {"(box, on screen)": brief(s)})

# 3. Open a second document: box 1 for the new one.
open_with(uri2)
wait_doc("drift-wide")
s = watch(6)
R.check("DR-3 second document opened: its page box says 1 and stays", steady(s, 1), {"(box, on screen)": brief(s)})

# 4. Reopen the first (already open): its tab comes back at page 5, box agrees.
open_with(uri)
wait_doc("drift-doc")
s = watch(6)
R.check("DR-4 back on the first document: box agrees with the page on screen and stays", steady(s), {"(box, on screen)": brief(s)})

# 4b. AT-16: jump by Find to the one match on page 3 — the box must say 3 with page 3 on screen.
def tap_el(js_expr):
    c = cdp.js("(() => { const e = " + js_expr + "; if (!e) return null; const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
    if c:
        bb = wv(); dp = cdp.js("devicePixelRatio")
        sh(f"input tap {int(bb[0] + c[0] * dp)} {int(bb[1] + c[1] * dp)}")
        time.sleep(1.2)
    return c
VISQ = "(sel, starts) => [...document.querySelectorAll(sel)].find(e => e.getBoundingClientRect().width > 0 && [e.getAttribute('aria-label'), e.getAttribute('title'), e.innerText].some(t => t && t.trim().toLowerCase().startsWith(starts)))"
if phone:
    tap_el("(" + VISQ + ")('.ph-ib', 'more')")
    f_ = tap_el("(" + VISQ + ")('.ph-sheet *', 'find')")
else:
    f_ = tap_el("(" + VISQ + ")('.rb[aria-label=\"Find\"], .lb-btn', 'find')")
time.sleep(1)
for ch in "zephyrine":
    sh(f"input text {ch}")
    time.sleep(0.25)
# AT-49: the Find box keeps exactly what was typed (Gboard on Android 15 capitalised the first letter).
typed = cdp.js("(() => { const i = [...document.querySelectorAll('input')].find(e => e.offsetParent && /zephyrine/i.test(e.value));"
               " return i ? {cls: i.className, placeholder: i.placeholder, all_visible_inputs: [...document.querySelectorAll('input')].filter(e => e.offsetParent).map(e => [e.className, e.getAttribute('autocapitalize')]), value: i.value, autocapitalize: i.getAttribute('autocapitalize'), autocorrect: i.getAttribute('autocorrect'), spellcheck: i.getAttribute('spellcheck')} : null; })()")
R.check("DR-9 (AT-49) the Find box keeps what was typed: 'zephyrine', not 'Zephyrine'", bool(typed and typed["value"] == "zephyrine"), {"find_box": typed})
sh("input keyevent KEYCODE_ENTER")
time.sleep(2)
s = watch(6)
screencap(os.path.join(OUT, "after-find.png"))
R.check("DR-7 (AT-16) after Find jumps to the match on page 3: box says 3, page 3 on screen, steady", steady(s, 3), {"find_control": f_, "(box, on screen)": brief(s)})

# AT-24: the same jump four more times, each from somewhere else in the document — n of 5 on the match's page.
landed = [brief(s)[-1] if brief(s) else None]
at37 = []
# The element that scrolls the pages, its scrollTop, and where the highlighted match is relative to the window.
SCROLLER = ("(() => { const pg = document.querySelector('.rpage'); let e = pg && pg.parentElement;"
            " while (e && !(e.scrollHeight > e.clientHeight + 2 && /auto|scroll/.test(getComputedStyle(e).overflowY))) e = e.parentElement;"
            " const m = document.querySelector('.rfind-hl.cur');"
            " const mr = m && m.getBoundingClientRect();"
            " return {scrollTop: e ? Math.round(e.scrollTop) : null, el: e ? (e.className || e.tagName).toString().slice(0, 30) : null,"
            " match_top: mr ? Math.round(mr.top) : null, match_on_screen: mr ? (mr.bottom > 0 && mr.top < innerHeight) : null}; })()")
w_, h_ = [int(v) for v in re.findall(r"(\d+)x(\d+)", sh("wm size"))[-1]]
for k in range(4):
    for _ in range(10):
        sh("input keyevent KEYCODE_DEL")
    time.sleep(0.6)
    for _ in range(2 + k):
        sh(f"input swipe {w_ // 2} {int(h_ * 0.40)} {w_ // 2} {int(h_ * 0.22)} 250")
        time.sleep(0.5)
    away = brief(watch(1))[-1:]
    # R30b: after the swipes the Find box had lost focus (keyboard down), so my DEL keys and typing went nowhere and the
    # "Find" was never made. A person taps the box first: do that, then clear and type.
    tapped = tap_el("[...document.querySelectorAll('.rfind-box, .cmd-in, .ph-find input')].find(e => e.offsetParent)")
    for _ in range(12):
        sh("input keyevent KEYCODE_DEL")
    for ch in "zephyrine":
        sh(f"input text {ch}")
        time.sleep(0.25)
    box_now = cdp.js("(() => { const a = document.activeElement; return a && a.tagName === 'INPUT' ? [a.className, a.value] : [a && a.tagName, null]; })()")
    # AT-37, for Mobile UI: the desk's scroll position before and 1 s after Enter, the match's place, the keyboard,
    # and screenshots 0.5 s and 3 s after Enter.
    kb = "mInputShown=true" in sh("dumpsys input_method | grep -m1 mInputShown")
    top0 = cdp.js(SCROLLER)
    sh("input keyevent KEYCODE_ENTER")
    time.sleep(0.5)
    screencap(os.path.join(OUT, f"after-find-{k + 2}-0.5s.png"))
    time.sleep(0.5)
    top1 = cdp.js(SCROLLER)
    time.sleep(1.0)
    w5 = brief(watch(3))
    landed.append(w5[-1] if w5 else None)
    screencap(os.path.join(OUT, f"after-find-{k + 2}.png"))
    at37.append({"round": k + 2, "box_tapped": bool(tapped), "focused_box_at_enter": box_now, "keyboard_up_at_enter": kb, "desk_before_enter": top0, "desk_1s_after": top1,
                 "desk_3s_after": cdp.js(SCROLLER), "box_on_screen": landed[-1]})
R.check("DR-7x5 (AT-24, AT-37) Find lands on page 3 every time, 5 of 5", all(x and list(x) == [3, 3] for x in landed),
        {"(box, on screen) after each Find": landed, "at37_capture": at37})
# D-234 (AT-44): Back with the Find bar open. Recorded: does it close Find first, or go Home?
FINDBAR = "(() => { const i = [...document.querySelectorAll('input')].find(e => e.offsetParent && /zephyrine/i.test(e.value)); return !!i; })()"
find_open = cdp.js(FINDBAR)
sh("input keyevent KEYCODE_BACK")
time.sleep(1.5)
after = {"path": cdp.js("location.pathname"), "find_still_open": cdp.js(FINDBAR)}
if after["find_still_open"] and (after["path"] or "").startswith("/reader"):
    # the first Back only put the keyboard away (phone): the second is the one that counts
    sh("input keyevent KEYCODE_BACK")
    time.sleep(1.5)
    after = {"path": cdp.js("location.pathname"), "find_still_open": cdp.js(FINDBAR), "second_back": True}
R.check("DR-8 (AT-44) Back with the Find bar open closes Find and keeps the document", bool(find_open) and (after["path"] or "").startswith("/reader") and not after["find_still_open"],
        {"find_open_before": find_open, "after_back": after})
if not (after["path"] or "").startswith("/reader"):
    cdp.js("Blazor.navigateTo('/reader')")     # back to the document so the rotation check measures rotation, not Home
    cdp.wait("document.querySelectorAll('.rpage svg').length > 0", 20)
    time.sleep(1.5)
cdp.js("document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true}))")
time.sleep(1)

# 5. Rotate: box still agrees.
set_rotation(1 - portrait_rotation())
s = watch(6)
screencap(os.path.join(OUT, "rotated.png"))
R.check("DR-5 after rotation: box agrees with the page on screen and stays", steady(s), {"(box, on screen)": brief(s)})
set_rotation(portrait_rotation())

# 6. Cold restart with the session restored: box agrees once the document is back.
sh(f"am force-stop {PKG}")
sh(f"am start -W -n {component()}")
cdp.close()
cdp.connect(60)
cdp.wait("!!(window.Blazor && Blazor.navigateTo)", 40)
# AT-51 (Android, run 118): my navigate went in before Blazor had rendered, so the router showed Home under '/reader'.
# Wait for Home to be drawn (as a person would see it) before going to the Reader.
home_drawn = cdp.wait("/Pick up where you left off|Good (morning|afternoon|evening)|Open a document/.test(document.body.innerText)", 40)
if not cdp.js("location.pathname.startsWith('/reader')"):
    cdp.js("Blazor.navigateTo('/reader')")   # a plain launch opens on Home; the tabs are kept
t0 = time.time()
painted = cdp.wait("document.querySelectorAll('.rpage svg').length > 0", 40)
t_paint = round(time.time() - t0, 1)
screencap(os.path.join(OUT, "cold-restart.png"))
s = watch(8)
# R29 tablet-36: nothing came back within the wait (box and page both empty for 8 s). Record what was on screen.
seen = cdp.js("({path: location.pathname, tabs: [...document.querySelectorAll('.rtab-name, .ph-t')].map(e => e.textContent.trim()),"
              " pages: document.querySelectorAll('.rpage').length, svgs: document.querySelectorAll('.rpage svg').length,"
              " text: document.body.innerText.slice(0, 200)})")
eng = sh("pidof in.chuvadi.reader:engine; pidof in.chuvadi.reader")
screencap(os.path.join(OUT, "cold-restart-after-watch.png"))
R.check("DR-6 cold restart (session restored): box agrees with the page on screen and stays", steady(s),
        {"(box, on screen)": brief(s), "home_drawn_first": bool(home_drawn), "page_painted": bool(painted), "seconds_to_paint": t_paint, "screen": seen, "engine_and_app_pids": eng})
