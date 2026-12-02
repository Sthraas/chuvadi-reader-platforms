# UI31 with an action message: the "Open … in your browser?" question from a Word link fades at 15 s; Open runs xdg-open;
# a failing xdg-open. Usage: t_linkfade.py
import sys, os, time, json
sys.path.insert(0, "/home/claude/chuvadi-reader-platforms/docs/linux-test/tools")
import helpers as h
from lt_base import *
W="/home/claude/mk/bl67w"; bindir=W+"/bin"; rec=W+"/opened4.txt"
if os.path.exists(rec): os.remove(rec)
for n in ("xdg-open","gio"):
    p=os.path.join(bindir,n); open(p,"w").write(f"#!/bin/sh\necho \"{n} $@\" >> {rec}\n"); os.chmod(p,0o755)
a = App(APP, EV + "/fade", display=":84", env={"PATH": bindir+":"+os.environ["PATH"]}); h.bind(a); a.start_display()
msgs = lambda: a.js("return [...document.querySelectorAll('.msgs .msg')].map(m=>(m.classList.contains('err')?'ERR ':'OK ')+m.innerText.replace(/\\s+/g,' ').trim())")
try:
    a.launch(); time.sleep(2); a.send("open "+W+"/link-out.docx"); time.sleep(4)
    r = a.js("var e=[...document.querySelectorAll('a')].find(a=>a.textContent.includes('the docx test page')); var q=e.getBoundingClientRect(); return [q.left+q.width/2,q.top+q.height/2]")
    a.xdo("mousemove", str(int(r[0])), str(int(r[1]))); time.sleep(0.3); a.xdo("click","1"); t0=time.time(); time.sleep(0.5)
    print("asked:", msgs(), "| opened:", open(rec).read().strip() if os.path.exists(rec) else "none")
    at9=None
    while time.time()-t0 < 25:
        time.sleep(0.1)
        if at9 is None and time.time()-t0 > 9: at9 = msgs()
        if not msgs(): break
    print(f"still there at 9 s: {at9}; gone after {round(time.time()-t0,1)} s (15 s expected); opened: {open(rec).read().strip() if os.path.exists(rec) else 'none'}")
    a.xdo("mousemove", str(int(r[0])), str(int(r[1]))); time.sleep(0.3); a.xdo("click","1"); time.sleep(1)
    b = a.js("var b=document.querySelector('.msgs .msg-a'); var q=b.getBoundingClientRect(); return [q.left+q.width/2,q.top+q.height/2]")
    a.xdo("mousemove", str(int(b[0])), str(int(b[1]))); time.sleep(0.2); a.xdo("click","1"); time.sleep(2)
    print("pressed Open:", open(rec).read().strip() if os.path.exists(rec) else "none", "| messages:", msgs())
    # An error message: point xdg-open at a failing command and press Open again.
    open(os.path.join(bindir,"xdg-open"),"w").write("#!/bin/sh\nexit 1\n")
    a.xdo("mousemove", str(int(r[0])), str(int(r[1]))); time.sleep(0.3); a.xdo("click","1"); time.sleep(1)
    b = a.js("var b=document.querySelector('.msgs .msg-a'); var q=b.getBoundingClientRect(); return [q.left+q.width/2,q.top+q.height/2]")
    a.xdo("mousemove", str(int(b[0])), str(int(b[1]))); time.sleep(0.2); a.xdo("click","1"); t1=time.time(); time.sleep(1.5)
    print("Open with a failing xdg-open:", msgs())
finally: a.stop()
