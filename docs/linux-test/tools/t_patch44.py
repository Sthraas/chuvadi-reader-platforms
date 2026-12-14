# Patch 44 on Linux (D-247), Linux Test's own checks; on builds before patch 44 each part shows the old behaviour.
#   b44   a Word file whose engine is killed while it opens: its card has Try again (and Close the file), says
#         "This file stopped Chuvadi's reader." without the PDF's line about marks; Try again opens the document
#   b45   one stuck read (/tmp/chvd-stall/slow.docx): a PDF and a damaged .docx opened 2 s later answer at once;
#         then with the stuck tab closed, the same; and a 25 MB text file is refused before it is read whole
#   b46   Press on big.pdf, its job engine killed mid-job, 7 times: the card always says the reader stopped, never
#         "Broken pipe" or "One or more errors occurred"
#   e1    the engine's own limits: Max data size (RLIMIT_DATA) about 1.5 GiB; the deflate bomb still refused and the
#         engine and app stay up
# Usage: t_patch44.py <p38 fixture dir: big.pdf, plain.pdf> <crash dir> <part>
# (Reuses t_patch38.py's helpers: everything above its first part.)
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
_src = open(os.path.join(HERE, "t_patch38.py")).read().split('\nif PART == "engine":')[0]
exec(compile(_src, "t_patch38-helpers", "exec"))

CARD = ("var e=[...document.querySelectorAll('.vm-err, .rempty, .rstopped')].filter(x=>x.offsetParent).pop();"
        " if(!e) return null; return [e.className, e.innerText.replace(/\\s+/g,' ').trim().slice(0,300),"
        " [...e.querySelectorAll('button')].map(b=>b.textContent.trim())]")
DOCX = "/home/claude/mk/bl67w/link-out.docx"   # one web link and the words "the docx test page"
BAD = "/home/claude/rx/missing-part.docx"
def tabs(a): return a.js("return [...document.querySelectorAll('.rtab .rtab-name')].map(x=>x.textContent.trim())")
def close_tab(a, name):
    return a.js(f"var t=[...document.querySelectorAll('.rtab')].find(t=>t.innerText.includes({json.dumps(name)}));"
                " if(!t) return null; var b=t.querySelector('.rtab-x, [aria-label=\"Close tab\"]'); b && b.click(); return !!b")

if PART == "b44":
    a = mk(1)
    try:
        a.launch(); wait_engine(a, 20); open_tab(a, copy(PLAIN, "b44-a.pdf"))
        e = engine_pid(a); sig(e, signal.SIGSTOP); D = copy(DOCX, "b44.docx"); send_open(a, D)
        time.sleep(1.5); sig(e, signal.SIGKILL)
        dt, card = wait_for(lambda: a.js(CARD), 3, 0.2)
        extra = 0   # CR21 blames only the file being read: hold each new engine with the file's request in it, then cut it
        while not card and extra < 3:
            e2 = wait_engine(a, 10, other_than=e)
            if not e2: break
            sig(e2, signal.SIGSTOP); time.sleep(1.5); sig(e2, signal.SIGKILL); e = e2; extra += 1
            dt, card = wait_for(lambda: a.js(CARD), 5, 0.2)
        shown = a.js("return document.body.innerText.includes('docx test page')")
        P(f"extra kills: {extra} | document shown without a card: {shown}")
        P(f"card after {dt and round(dt, 2)} s: {card}")
        if card:
            P("  Try again:", "Try again" in card[2], "| Close:", [b for b in card[2] if b.startswith("Close")],
              "| marks line:", "marks and changes" in card[1])
        if click_text(a, ".vm-err button, .rempty button, .rstopped button", "Try again"):
            dt, ok = wait_for(lambda: a.js("return document.body.innerText.includes('docx test page')"), 20, 0.3)
            P(f"  after Try again: document shown after {dt and round(dt, 1)} s: {ok} | card: {a.js(CARD)}")
        switch(a, "b44-a.pdf"); P("the PDF tab still works: pages", wait_for(lambda: pages_drawn(a), 8, 0.3)[1])
    finally: fin(a)

elif PART == "b45":
    a = mk(1)
    try:
        a.launch(); wait_engine(a, 20)
        for closed in (False, True):
            send_open(a, "/tmp/chvd-stall/slow.docx"); t0 = time.time(); time.sleep(2)
            if closed: P("  close the stuck tab:", close_tab(a, "slow.docx")); time.sleep(0.5)
            f = copy(PLAIN, f"b45-{int(closed)}.pdf"); send_open(a, f); t1 = time.time()
            dt, _ = wait_for(lambda: active(a) == os.path.basename(f) and pages_drawn(a), 40, 0.2)
            P(f"[stuck tab {'closed' if closed else 'open'}] PDF pages after {dt and round(dt, 1)} s")
            b = copy(BAD, f"b45-bad-{int(closed)}.docx"); send_open(a, b)
            dt, card = wait_for(lambda: active(a) == os.path.basename(b) and a.js(CARD), 40, 0.2)
            P(f"[stuck tab {'closed' if closed else 'open'}] damaged .docx answer after {dt and round(dt, 1)} s: {card and card[1][:90]}")
            P("  tabs:", tabs(a), f"| {round(time.time() - t0, 1)} s since the stuck open")
            if not closed: close_tab(a, "slow.docx"); time.sleep(31)   # let the first stuck read end before round 2
        big = os.path.join(WORK, "b45-big.txt")
        with open(big, "w") as fh:
            line = "Linux Test size-limit line. " * 3 + "\n"
            while fh.tell() < 25 * 1024 * 1024: fh.write(line)
        send_open(a, big); dt, card = wait_for(lambda: active(a) == "b45-big.txt" and a.js(CARD), 30, 0.2)
        P(f"25 MB text file: answer after {dt and round(dt, 1)} s: {card and card[1][:160]} | app RSS {rss(a.proc.pid)} MB")
    finally: fin(a)

elif PART == "b46":
    for run in range(1, 8):
        for i in range(50):   # the last run's display must be gone before :83 starts again
            if not os.path.exists("/tmp/.X83-lock") and not os.path.exists("/tmp/.X11-unix/X83"): break
            time.sleep(0.2)
        a = mk(run)
        try:
            a.launch(); wait_engine(a, 20); B = copy(BIG, f"b46-{run}.pdf"); open_tab(a, B); view = engine_pid(a)
            a.invoke("doc.press"); time.sleep(1.2)
            a.js("var b=[...document.querySelectorAll('.rdlg-go')].find(b=>b.textContent.includes('Press')); b && b.click(); return 1")
            dt, jobs = wait_for(lambda: [p for p, c in children(a.proc.pid) if p != view and "ChuvadiReader.E" in c], 15, 0.05)
            if jobs:
                sig(jobs[0], signal.SIGKILL); time.sleep(3)
                msg = a.js("var d=[...document.querySelectorAll('.rdlg')].pop(); return d ? d.innerText.replace(/\\s+/g,' ') : ''") or ""
                i = msg.find("Press failed"); m = msg[i:i + 90] if i >= 0 else msg[-90:]
                raw = "Broken pipe" in msg or "One or more errors" in msg
                P(f"run {run}: {'RAW ERROR' if raw else 'ok'} | {m} | viewing engine same: {engine_pid(a) == view}")
            else: P(f"run {run}: no job engine seen")
        finally: fin(a)

elif PART == "e1":
    a = mk(1)
    try:
        a.launch(); e = wait_engine(a, 20)
        lim = [l for l in open(f"/proc/{e}/limits") if l.startswith("Max data size")]
        P("engine limits:", lim[0].split()[3:5] if lim else None, "| env CHVD_ENGINE_HARD_LIMIT:", envof(e, "CHVD_ENGINE_HARD_LIMIT"))
        open_tab(a, copy(PLAIN, "e1-a.pdf")); send_open(a, os.path.join(CR, "k7-flate-bomb.pdf"))
        peak = {"a": 0, "e": 0}
        for i in range(120):
            time.sleep(0.25); peak["a"] = max(peak["a"], rss(a.proc.pid) or 0)
            peak["e"] = max(peak["e"], max([rss(p) or 0 for p, c in children(a.proc.pid) if "ChuvadiReader.E" in c] or [0]))
            if err_ui(a) or stopped(a): break
        P(f"bomb: {stopped(a) or err_ui(a)} | peak RSS engine {peak['e']} MB, app {peak['a']} MB | app alive {a.alive()}")
    finally: fin(a)
else:
    P("unknown part", PART)
