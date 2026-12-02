# B-43: a web link in Markdown, Word and HTML viewers; the order md, docx, md from a fresh start. Fake xdg-open records opens.
# Usage: t_linkorder.py   (needs /home/claude/mk/bl67w/link-out.{md,docx,html}, made by t_bl67.py links and the docx/html maker in BUGS.md B-43)
import sys, os, time, json
sys.path.insert(0, "/home/claude/chuvadi-reader-platforms/docs/linux-test/tools")
import helpers as h
from lt_base import *
W="/home/claude/mk/bl67w"; bindir=W+"/bin"; rec=W+"/opened3.txt"
for n in ("xdg-open","gio"):
    p=os.path.join(bindir,n); open(p,"w").write(f"#!/bin/sh\necho \"{n} $@\" >> {rec}\n"); os.chmod(p,0o755)
a = App(APP, EV + "/link-debug3", display=":84", env={"PATH": bindir+":"+os.environ["PATH"]}); h.bind(a); a.start_display()
try:
    a.launch(); time.sleep(2)
    for f, txt in (("link-out.md","the test page"), ("link-out.docx","the docx test page"), ("link-out.md","the test page")):
        if os.path.exists(rec): os.remove(rec)
        a.send("open "+W+"/"+f); time.sleep(4)
        r = a.js(f"var e=[...document.querySelectorAll('a')].find(a=>a.textContent.includes({json.dumps(txt)})); if(e){{var q=e.getBoundingClientRect(); return [q.left+q.width/2,q.top+q.height/2,'main']}} var fr=document.querySelector('iframe'); if(!fr) return null; var d=fr.contentDocument; if(!d) return 'cross-origin frame'; e=[...d.querySelectorAll('a')].find(a=>a.textContent.includes({json.dumps(txt)})); if(!e) return 'not in frame'; var q=e.getBoundingClientRect(), o=fr.getBoundingClientRect(); return [o.left+q.left+q.width/2, o.top+q.top+q.height/2,'frame']")
        if isinstance(r, list):
            a.xdo("mousemove", str(int(r[0])), str(int(r[1]))); time.sleep(0.3); a.xdo("click","1"); time.sleep(1.5)
        print(f, "| link:", r, "| messages:", a.js("return [...document.querySelectorAll('.msgs .msg')].map(m=>m.innerText.replace(/\\s+/g,' '))"), "| opened:", open(rec).read().strip() if os.path.exists(rec) else "none", flush=True)
        a.js("[...document.querySelectorAll('.msgs .msg')].forEach(m=>m.remove()); return 1")
finally: a.stop()
