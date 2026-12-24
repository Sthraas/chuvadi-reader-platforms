#!/usr/bin/env python3
"""Test documents for the Android Test suites (test tooling only; reportlab + pypdf, never shipped).

    fixtures.py <out-dir>
"""
import io
import re
import os
import random
import sys

from pypdf import PdfReader, PdfWriter
from pypdf.constants import UserAccessPermissions as P
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
WORDS = ("patient admitted with chest pain observed overnight troponin negative echo normal discharged "
         "on aspirin follow up in clinic after two weeks review medication and blood pressure").split()


def text_doc(path, pages, title="Discharge summary", size=A4, seed=1):
    rnd = random.Random(seed)
    c = canvas.Canvas(path, pagesize=size)
    c.setAuthor("Chuvadi Android Test")
    c.setTitle(title)
    w, h = size
    for n in range(1, pages + 1):
        c.setFillColorRGB(0.55, 0.23, 0.11)
        c.rect(0, h - 40, w, 40, fill=1, stroke=0)
        c.setFillColorRGB(0.1, 0.1, 0.1)
        c.setFont("Helvetica-Bold", 20)
        c.drawString(56, h - 90, f"{title} - page {n}")
        c.setFont("Helvetica", 11)
        y = h - 120
        while y > 80:
            c.drawString(56, y, " ".join(rnd.choice(WORDS) for _ in range(12)))
            y -= 16
        if n == 3:
            c.drawString(56, 60, "Unique marker: zephyrine")  # Find target, page 3 only
        c.setFont("Helvetica-Bold", 120)
        c.setFillColorRGB(0.8, 0.8, 0.8)
        c.drawCentredString(w / 2, h / 2 - 40, str(n))
        c.showPage()
    c.save()


def form_doc(path):
    c = canvas.Canvas(path, pagesize=A4)
    c.setFont("Helvetica", 12)
    c.drawString(56, 780, "Patient name:")
    c.acroForm.textfield(name="patient", x=160, y=770, width=250, height=22, borderStyle="inset")
    c.drawString(56, 740, "Consent given:")
    c.acroForm.checkbox(name="consent", x=160, y=735, size=18)
    c.drawString(56, 700, "Ward:")
    c.acroForm.choice(name="ward", x=160, y=690, width=150, height=22, options=["Cardiac", "Oncology", "ICU"],
                      value="Cardiac")
    c.showPage()
    c.save()


def form_filled_doc(path):
    c = canvas.Canvas(path, pagesize=A4)
    c.setFont("Helvetica", 12)
    c.drawString(56, 780, "Patient name:")
    c.acroForm.textfield(name="patient", value="Ravi", x=160, y=770, width=250, height=22, borderStyle="inset")
    c.drawString(56, 700, "Ward:")
    c.acroForm.choice(name="ward", x=160, y=690, width=150, height=22, options=["Cardiac", "Oncology", "ICU"], value="Cardiac")
    c.showPage()
    c.save()


def encrypt(src, dst, user="", owner="owner-secret", perms=None):
    r = PdfReader(src)
    w = PdfWriter(clone_from=r)
    kw = {"user_password": user, "owner_password": owner, "algorithm": "AES-256"}
    if perms is None:
        perms = P.all()
    kw["permissions_flag"] = perms
    w.encrypt(**kw)
    buf = io.BytesIO()
    w.write(buf)
    data = buf.getvalue()
    # pypdf writes /P unsigned (e.g. 4294967292), which chuvadi-pdf rejects (known library item LIB-1).
    # The main fixture uses the PDF spec's signed form (same byte length kept by padding with spaces);
    # the unsigned original is kept as <name>-unsignedP.pdf.
    m = re.search(rb"/P (\d{6,})", data)
    open(dst.replace(".pdf", "-unsignedP.pdf"), "wb").write(data)
    if m:
        signed = str(int(m.group(1)) - (1 << 32)).encode()
        data = data.replace(m.group(0), (b"/P " + signed).ljust(len(m.group(0))), 1)
    with open(dst, "wb") as f:
        f.write(data)


def image_doc(path, px=6000):
    from PIL import Image
    im = Image.effect_noise((px, px), 60).convert("RGB")
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=85)
    buf.seek(0)
    from reportlab.lib.utils import ImageReader
    c = canvas.Canvas(path, pagesize=A4)
    c.drawImage(ImageReader(buf), 0, 0, A4[0], A4[1])
    c.showPage()
    c.save()


p = lambda n: os.path.join(OUT, n)
text_doc(p("doc-12p.pdf"), 12)
text_doc(p("mixed-landscape.pdf"), 4, title="Wide report", size=landscape(A4), seed=2)
text_doc(p("big-600p.pdf"), 600, title="Large register", seed=3)
form_doc(p("form.pdf"))
form_filled_doc(p("form-filled.pdf"))
encrypt(p("doc-12p.pdf"), p("enc-user.pdf"), user="chuvadi")
no_print = P.all() & ~P.PRINT & ~P.PRINT_TO_REPRESENTATION
encrypt(p("doc-12p.pdf"), p("enc-noprint-owner.pdf"), user="", perms=no_print)
# B-38 / D-225 (2): opens without a password, but forbids changes and assembling pages; permissions password "owner1"
no_change = P.all() & ~P.MODIFY & ~P.ASSEMBLE_DOC
encrypt(p("doc-12p.pdf"), p("enc-nochange.pdf"), user="", owner="owner1", perms=no_change)
image_doc(p("heavy-image.pdf"))
# A 3-page document whose first page carries /Rotate 90 (a scanned-sideways page).
_r = PdfReader(p("doc-12p.pdf"))
_w = PdfWriter()
for _i in range(3):
    _w.add_page(_r.pages[_i])
_w.pages[0].rotate(90)
with open(p("rotated.pdf"), "wb") as _f:
    _w.write(_f)
import subprocess as _sp
_sp.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "make-test-office.py"), p("test.docx"), p("test.xlsx"), p("hidden-sheet.xlsx")], check=False)
data = open(p("doc-12p.pdf"), "rb").read()
open(p("damaged-truncated.pdf"), "wb").write(data[: len(data) // 2])
i = data.rfind(b"startxref")
open(p("damaged-xref.pdf"), "wb").write(data[:i] + b"startxref\n999999\n%%EOF\n")
open(p("not-a-pdf.pdf"), "wb").write(os.urandom(40_000))
open(p("empty.pdf"), "wb").write(b"")


def bad_page_pdf(path, page2):
    """3 pages; pages 1 and 3 draw text, page 2's content is broken in the given way (R-01x needs a page that fails to draw
    while the file opens, so the per-page recovery banner shows)."""
    objs = {1: b"<< /Type /Catalog /Pages 2 0 R >>", 2: b"<< /Type /Pages /Kids [3 0 R 4 0 R 5 0 R] /Count 3 >>",
            6: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"}
    res = b"/Resources << /Font << /F1 6 0 R >> >> /MediaBox [0 0 595 842]"
    good = lambda n: b"BT /F1 24 Tf 72 760 Td (Page %d of the bad-page test) Tj ET" % n
    def stream(data, extra=b""):
        return b"<< /Length %d %s>>\nstream\n" % (len(data), extra) + data + b"\nendstream"
    objs[7], objs[9] = stream(good(1)), stream(good(3))
    if page2 == "flate":
        objs[8] = stream(os.urandom(600), b"/Filter /FlateDecode ")
        c2 = b"8 0 R"
    elif page2 == "missing":
        c2 = b"99 0 R"
    else:  # "ops": operators the engine can't parse (an inline image with no end, a bad number)
        objs[8] = stream(b"q 1 0 0 1 0 0 cm BI /W 99999 /H 99999 /BPC 8 /CS /RGB ID " + os.urandom(300) + b" Q 1.2.3.4 Tf")
        c2 = b"8 0 R"
    objs[3] = b"<< /Type /Page /Parent 2 0 R " + res + b" /Contents 7 0 R >>"
    objs[4] = b"<< /Type /Page /Parent 2 0 R " + res + b" /Contents " + c2 + b" >>"
    objs[5] = b"<< /Type /Page /Parent 2 0 R " + res + b" /Contents 9 0 R >>"
    out, offs = bytearray(b"%PDF-1.7\n"), {}
    for k in sorted(objs):
        offs[k] = len(out)
        out += b"%d 0 obj\n" % k + objs[k] + b"\nendobj\n"
    size = max(objs) + 1
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % size
    for k in range(1, size):
        out += (b"%010d 00000 n \n" % offs[k]) if k in offs else b"0000000000 65535 f \n"
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (size, xref)
    open(path, "wb").write(bytes(out))


random.seed(7)
for _kind in ("flate", "missing", "ops"):
    bad_page_pdf(p(f"bad-page-{_kind}.pdf"), _kind)
for f in sorted(os.listdir(OUT)):
    print(f"{f}\t{os.path.getsize(p(f))}")
