# Linux Test fixtures for t_patch35.py / t_patch36.py (test-only; never shipped). Made with the system python3
# (pikepdf, reportlab), so they can be re-made after a workspace reset:
#   plain.pdf               3 text pages, no lock
#   restricted-aes128.pdf   opens freely; permissions password o-35; copying allowed; print, change, assembly forbidden
#   restricted-aes256.pdf   the same with AES-256 (R6)
#   userpw-aes128.pdf       open password u-35, permissions password o-35; marking and forms allowed, print and
#                           assembly forbidden (so Mark works once unlocked and Save asks for o-35)
#   userpw-aes256.pdf       the same with AES-256 (R6)
# Usage: python3 mkfx35.py <out dir>
import os, sys, io
import pikepdf
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

out = sys.argv[1]; os.makedirs(out, exist_ok=True)
buf = io.BytesIO(); c = canvas.Canvas(buf, pagesize=A4)
for n in range(1, 4):
    c.setFont("Helvetica", 28); c.drawString(72, 760, f"Page {n}")
    c.setFont("Helvetica", 12); c.drawString(72, 730, f"Linux Test fixture, plain text on page {n}.")
    c.showPage()
c.save()
plain = os.path.join(out, "plain.pdf"); open(plain, "wb").write(buf.getvalue())

perms = pikepdf.Permissions(accessibility=True, extract=True, modify_annotation=False, modify_assembly=False,
                            modify_form=False, modify_other=False, print_lowres=False, print_highres=False)
open_only = pikepdf.Permissions(accessibility=True, extract=True, modify_annotation=True, modify_assembly=False,
                                modify_form=True, modify_other=True, print_lowres=False, print_highres=False)
for name, user, r, allow in (("restricted-aes128.pdf", "", 4, perms), ("restricted-aes256.pdf", "", 6, perms),
                             ("userpw-aes128.pdf", "u-35", 4, open_only), ("userpw-aes256.pdf", "u-35", 6, open_only)):
    with pikepdf.open(plain) as p:
        p.save(os.path.join(out, name), encryption=pikepdf.Encryption(owner="o-35", user=user, R=r, aes=True,
                                                                      allow=allow))
for f in sorted(os.listdir(out)):
    print(f, os.path.getsize(os.path.join(out, f)))
