# Patch 45 on Linux (D-252), Linux Test's own checks:
#   deep     item A (DeepWork, 16 MB stacks): with the engine off (CHVD_NO_ENGINE=1) the app itself opens every
#            mkcrash.py file; each opens or is refused and the app stays up (before patch 45 a deep file could
#            overflow a pool thread in the app)
#   findbox  AT-49: the Find boxes don't capitalise, correct or spell-check (autocapitalize/autocorrect/spellcheck)
#   wt33     WT-33: keys typed while the command bar opens keep their order
#   wt29     WT-29: the page-operation card's list says "nothing is left out" for a plain file
# Usage: t_patch45.py <p38 fixture dir: big.pdf, plain.pdf> <crash dir> <part>
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
exec(compile(open(os.path.join(HERE, "t_patch38.py")).read().split('\nif PART == "engine":')[0], "t_patch38-helpers", "exec"))

if PART == "deep":
    a = mk(1, env={"CHVD_NO_ENGINE": "1"})
    try:
        a.launch(); P("engine (should be none):", engine_pid(a))
        open_tab(a, copy(PLAIN, "d-a.pdf"))
        for f in sorted(os.listdir(CR)):
            if not f.endswith(".pdf") or f.startswith("k7"): continue   # k7 is the memory bomb (the engine's job)
            send_open(a, os.path.join(CR, f))
            dt, _ = wait_for(lambda: not a.alive() or (active(a) == f and (pages_drawn(a) or err_ui(a) or stopped(a))), 40, 0.25)
            P(f"{f}: {dt and round(dt, 1)} s | pages {pages_drawn(a) if a.alive() else '-'} | error {err_ui(a) if a.alive() else '-'} | app alive {a.alive()} rc {a.proc.poll()} | RSS {rss(a.proc.pid)} MB")
            if not a.alive(): break
        if a.alive(): switch(a, "d-a.pdf"); P("first tab still works: pages", wait_for(lambda: pages_drawn(a), 8, 0.3)[1])
    finally: fin(a)

elif PART == "findbox":
    a = mk(1)
    try:
        a.launch(); open_tab(a, copy(PLAIN, "f-a.pdf")); a.key("ctrl+f"); time.sleep(1)
        P("Find boxes:", a.js("return [...document.querySelectorAll('input')].filter(i=>i.offsetParent && /find|search/i.test((i.placeholder||'')+(i.getAttribute('aria-label')||'')+i.className)).map(i=>({ph:i.placeholder, autocapitalize:i.getAttribute('autocapitalize'), autocorrect:i.getAttribute('autocorrect'), spellcheck:i.getAttribute('spellcheck'), autocomplete:i.getAttribute('autocomplete')}))"))
    finally: fin(a)

elif PART == "wt33":
    a = mk(1)
    try:
        a.launch(); open_tab(a, copy(PLAIN, "w-a.pdf")); h.focus_main()
        a.key("ctrl+k"); a.xdo("type", "--delay", "15", "zoom in"); time.sleep(1.5)
        P("command bar text after typing straight away:", a.js("var i=[...document.querySelectorAll('input')].find(i=>i.offsetParent && document.activeElement===i); return i ? i.value : null"))
        a.key("Escape")
    finally: fin(a)

elif PART == "wt29":
    a = mk(1)
    try:
        a.launch(); open_tab(a, copy(PLAIN, "p-a.pdf")); a.invoke("doc.split"); time.sleep(1.5)
        P("Split card:", a.js("var d=[...document.querySelectorAll('.rdlg, .card')].filter(e=>e.offsetParent).pop(); return d ? d.innerText.replace(/\\s+/g,' ').slice(0,300) : null"))
    finally: fin(a)
else:
    P("unknown part", PART)
