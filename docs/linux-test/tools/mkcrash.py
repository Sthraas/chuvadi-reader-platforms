#!/usr/bin/env python3
"""Synthetic hostile PDFs for the engine (patch 38) crash checks.

Each file targets one failure mode the parse engine must contain:
  k1-nest-array   content stream with a very deep nested array operand (parser recursion)
  k2-nest-dict    object body with a very deep nested dictionary (parser recursion)
  k3-form-chain   a chain of 20,000 Form XObjects, each drawing the next (drawing recursion)
  k4-form-self    a Form XObject that draws itself (cycle)
  k5-kids-loop    page tree whose Kids point back to the root (cycle)
  k6-huge-image   a 60000 x 60000 RGB image from a tiny stream (allocation, ~10.8 GB)
  k7-flate-bomb   a content stream that inflates to about 1.2 GB of drawing ops (memory / time)
  k8-outline-deep  outline (bookmarks) 150,000 levels deep
  k9-pagetree-deep page tree 100,000 levels deep
  k10-func-deep   shading function nested 100,000 deep
  k11-field-deep  form field tree 100,000 levels deep
  ok-plain        a plain one-page file, for "other tabs keep working"

Usage: mkcrash.py OUTDIR
"""
import os, sys, zlib


def build(objs, root=1):
    """objs: list of bytes bodies, object n = objs[n-1]."""
    out = bytearray(b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n")
    offs = []
    for i, body in enumerate(objs, 1):
        offs.append(len(out))
        out += b"%d 0 obj\n" % i + body + b"\nendobj\n"
    x = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    for o in offs:
        out += b"%010d 00000 n \n" % o
    out += b"trailer\n<< /Size %d /Root %d 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, root, x)
    return bytes(out)


def stream(dict_extra, data, flate=False):
    if flate:
        data = zlib.compress(data, 9)
        dict_extra += b" /Filter /FlateDecode"
    return b"<< %s /Length %d >>\nstream\n" % (dict_extra, len(data)) + data + b"\nendstream"


def page_file(content, resources=b"<< >>", extra=()):
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources %s >>" % resources,
        content,
    ]
    objs += list(extra)
    return build(objs)


def ok_plain():
    return page_file(stream(b"", b"BT /F1 24 Tf 72 760 Td (Plain page for the other tab) Tj ET"),
                     b"<< /Font << /F1 5 0 R >> >>",
                     [b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"])


def k1():
    n = 400_000
    data = b"BT /F1 12 Tf 72 700 Td " + b"[" * n + b"(x)" + b"]" * n + b" TJ ET"
    return page_file(stream(b"", data, flate=True), b"<< /Font << /F1 5 0 R >> >>",
                     [b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"])


def k2():
    n = 400_000
    deep = b"<< /A " * n + b"1" + b" >>" * n
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R /Deep 5 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << >> >>",
        stream(b"", b"0 0 m 100 100 l S"),
        deep,
    ]
    return build(objs)


def k3():
    n = 20_000
    first = 5
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /XObject << /X %d 0 R >> >> >>" % first,
        stream(b"", b"/X Do"),
    ]
    for i in range(n):
        me = first + i
        nxt = me + 1
        if i < n - 1:
            objs.append(stream(b"/Type /XObject /Subtype /Form /BBox [0 0 595 842] /Resources << /XObject << /X %d 0 R >> >>" % nxt, b"/X Do"))
        else:
            objs.append(stream(b"/Type /XObject /Subtype /Form /BBox [0 0 595 842]", b"0 0 m 10 10 l S"))
    return build(objs)


def k4():
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /XObject << /X 5 0 R >> >> >>",
        stream(b"", b"/X Do"),
        stream(b"/Type /XObject /Subtype /Form /BBox [0 0 595 842] /Resources << /XObject << /X 5 0 R >> >>", b"/X Do"),
    ]
    return build(objs)


def k5():
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R 2 0 R] /Count 2 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << >> >>",
        stream(b"", b"0 0 m 100 100 l S"),
    ]
    return build(objs)


def k6():
    w = h = 60000
    # A tiny flate stream that claims a huge image; the decoder must refuse or cap it.
    data = zlib.compress(b"\x00" * 1024, 9)
    img = b"<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /FlateDecode /Length %d >>\nstream\n" % (w, h, len(data)) + data + b"\nendstream"
    return page_file(stream(b"", b"q 595 0 0 842 0 0 cm /I Do Q"),
                     b"<< /XObject << /I 5 0 R >> >>", [img])


def k7():
    unit = b"0 0 m 595 842 l S\n"  # 18 bytes
    target = 1_200_000_000
    co = zlib.compressobj(9)
    chunk = unit * (1 << 16)
    parts = []
    total = 0
    while total < target:
        parts.append(co.compress(chunk))
        total += len(chunk)
    parts.append(co.flush())
    data = b"".join(parts)
    content = b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(data) + data + b"\nendstream"
    return page_file(content)


def k8():
    # Outline tree 150,000 levels deep (each item's /First is the next level).
    n = 150_000
    base = 5
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R /Outlines 5 0 R /PageMode /UseOutlines >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << >> >>",
        stream(b"", b"0 0 m 100 100 l S"),
        b"<< /Type /Outlines /First 6 0 R /Last 6 0 R /Count 1 >>",
    ]
    for i in range(n):
        me = base + 1 + i
        parent = me - 1
        kid = b" /First %d 0 R /Last %d 0 R /Count 1" % (me + 1, me + 1) if i < n - 1 else b""
        objs.append(b"<< /Title (L%d) /Parent %d 0 R /Dest [3 0 R /Fit]%s >>" % (i, parent, kid))
    return build(objs)


def k9():
    # Page tree 100,000 levels deep, no loop.
    n = 100_000
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>"]
    # objects 2 .. n+1 are Pages nodes, n+2 the page, n+3 content
    for i in range(n):
        me = 2 + i
        kid = me + 1
        parent = b" /Parent %d 0 R" % (me - 1) if i else b""
        objs.append(b"<< /Type /Pages /Kids [%d 0 R] /Count 1%s >>" % (kid, parent))
    page = n + 2
    objs.append(b"<< /Type /Page /Parent %d 0 R /MediaBox [0 0 595 842] /Contents %d 0 R /Resources << >> >>" % (page - 1, page + 1))
    objs.append(stream(b"", b"0 0 m 100 100 l S"))
    return build(objs)


def k10():
    # Axial shading whose function is a stitching (Type 3) function nested 100,000 deep.
    n = 100_000
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Shading << /S 5 0 R >> >> >>",
        stream(b"", b"/S sh"),
        b"<< /ShadingType 2 /ColorSpace /DeviceRGB /Coords [0 0 595 0] /Function 6 0 R >>",
    ]
    for i in range(n):
        me = 6 + i
        if i < n - 1:
            objs.append(b"<< /FunctionType 3 /Domain [0 1] /Functions [%d 0 R] /Bounds [] /Encode [0 1] >>" % (me + 1))
        else:
            objs.append(b"<< /FunctionType 2 /Domain [0 1] /C0 [1 0 0] /C1 [0 0 1] /N 1 >>")
    return build(objs)


def k11():
    # AcroForm field tree 100,000 levels deep.
    n = 100_000
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R /AcroForm << /Fields [5 0 R] >> >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << >> /Annots [%d 0 R] >>" % (5 + n - 1),
        stream(b"", b"0 0 m 100 100 l S"),
    ]
    for i in range(n):
        me = 5 + i
        parent = b" /Parent %d 0 R" % (me - 1) if i else b""
        if i < n - 1:
            objs.append(b"<< /T (f%d) /Kids [%d 0 R]%s >>" % (i, me + 1, parent))
        else:
            objs.append(b"<< /T (leaf) /FT /Tx /V (x) /Type /Annot /Subtype /Widget /Rect [72 700 300 720] /P 3 0 R%s >>" % parent)
    return build(objs)


FILES = {
    "ok-plain.pdf": ok_plain,
    "k1-nest-array.pdf": k1,
    "k2-nest-dict.pdf": k2,
    "k3-form-chain.pdf": k3,
    "k4-form-self.pdf": k4,
    "k5-kids-loop.pdf": k5,
    "k6-huge-image.pdf": k6,
    "k7-flate-bomb.pdf": k7,
    "k8-outline-deep.pdf": k8,
    "k9-pagetree-deep.pdf": k9,
    "k10-func-deep.pdf": k10,
    "k11-field-deep.pdf": k11,
}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    for name, fn in FILES.items():
        b = fn()
        with open(os.path.join(out, name), "wb") as f:
            f.write(b)
        print(f"{name}\t{len(b):>10,} bytes")
