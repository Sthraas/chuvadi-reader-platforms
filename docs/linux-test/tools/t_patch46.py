#!/usr/bin/env python3
# Linux Test: patch 46 on the desktop (D-250 (1), D-251). The portal's wording and storage changed; the desktop
# must keep its own:
#   footer   Settings footer still reads "Changes save automatically" (the Web wording is the portal's only)
#   name     a preferred name typed in Settings survives a restart and shows in the greeting (desktop keeps it
#            in the app's own store, not a browser)
# Usage: LX=<worktree>/tools/linux APP=<build> python3.12 t_patch46.py <workdir> <part>
import os, sys, time, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
WORKDIR, PART = sys.argv[1], sys.argv[2]
sys.argv = [sys.argv[0], WORKDIR, WORKDIR, PART]
exec(compile(open(os.path.join(HERE, "t_patch38.py")).read().split('\nif PART == "engine":')[0], "t_patch38-helpers", "exec"))

def to_settings(a, section=None):
    a.js("var b=[...document.querySelectorAll('.leftbar .lb-btn')].find(e=>/Settings/i.test((e.getAttribute('aria-label')||'')+(e.title||'')+e.innerText)); if(b) b.click(); return !!b")
    time.sleep(1.5)
    if section:
        a.js(f"var b=[...document.querySelectorAll('.snav-item')].find(e=>e.innerText.includes({json.dumps(section)})); if(b) b.click(); return !!b")
        time.sleep(1)

def footer(a):
    return a.js("return document.body.innerText.split('\\n').map(l=>l.trim()).filter(l=>/save(d)? (automatically|in this browser)/i.test(l))")

def greeting(a):
    a.js("var b=[...document.querySelectorAll('button,a')].find(e=>e.offsetParent && /^\\s*Home\\s*$/.test(e.innerText)); if(b) b.click(); return 1")
    time.sleep(1.5)
    return a.js("var g=document.querySelector('.greet-line'); return g && g.innerText.replace(/\\s+/g,' ').trim()")

NAME = "Testname Linux"
a = mk(1)
try:
    a.launch(); time.sleep(2)
    if PART == "footer":
        to_settings(a); P("Settings footer:", footer(a))
    elif PART == "name":
        P("greeting before:", greeting(a))
        to_settings(a, 'Language')
        a.js("var i=document.querySelector('input.name-in'); i.scrollIntoView({block:'center'}); i.focus(); return 1"); time.sleep(0.5)
        a.type(NAME)
        time.sleep(1.5)
        P("field after typing:", a.js("return document.querySelector('input.name-in').value"))
        P("greeting after typing:", greeting(a))
        a.proc.terminate(); a.proc.wait(15); time.sleep(1)
        a.launch(); time.sleep(2)
        P("greeting after restart:", greeting(a))
        to_settings(a, 'Language'); P("field placeholder after restart:", a.js("var i=document.querySelector('input.name-in'); return i && [i.value, i.placeholder]"))
finally: fin(a)
