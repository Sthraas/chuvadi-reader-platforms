#!/usr/bin/env python3
"""Test-side stand-ins for poppler's pdffonts, pdfimages -list, pdftotext, pdfinfo and pdftoppm, built on pypdf.

Used only on a runner where Homebrew can't install poppler (macOS 15 Intel: Homebrew dropped Intel bottles in
Sept 2026 and the source build fails). The output keeps poppler's layout where the harness reads it: two header lines
then one line per font or image; 'Pages:', 'Page size: W x H pts', 'Page rot:'. pdftoppm renders nothing (a note
goes to stderr): its pictures are evidence only. Never part of the product."""
import os
import sys

from pypdf import PdfReader


def fonts(path):
    r = PdfReader(path)
    seen = []
    for p in r.pages:
        res = p.get("/Resources") or {}
        res = res.get_object() if hasattr(res, "get_object") else res
        f = res.get("/Font") if res else None
        if not f:
            continue
        f = f.get_object()
        for k in f:
            o = f[k].get_object()
            name = str(o.get("/BaseFont", "[none]")).lstrip("/")
            sub = str(o.get("/Subtype", "")).lstrip("/")
            fd = o.get("/FontDescriptor")
            fd = fd.get_object() if fd is not None else {}
            emb = "yes" if any(x in fd for x in ("/FontFile", "/FontFile2", "/FontFile3")) else "no"
            row = (name, sub, emb)
            if row not in seen:
                seen.append(row)
    print("name                                 type              encoding         emb sub uni object ID")
    print("------------------------------------ ----------------- ---------------- --- --- --- ---------")
    for name, sub, emb in seen:
        print(f"{name:36} {sub:17} {'?':16} {emb:3} no  no       0  0")


def images(path):
    r = PdfReader(path)
    print("page   num  type   width height color comp bpc  enc interp  object ID x-ppi y-ppi size ratio")
    print("--------------------------------------------------------------------------------------------")
    n = 0
    for i, p in enumerate(r.pages, 1):
        try:
            for im in p.images:
                print(f"{i:4} {n:5} image  {getattr(im.image, 'width', 0):5} {getattr(im.image, 'height', 0):5}  rgb  3 8 image no 0 0 72 72 0B 0%")
                n += 1
        except Exception:
            pass


def text(path, out):
    r = PdfReader(path)
    s = "\n\f".join((p.extract_text() or "") for p in r.pages)
    if out == "-":
        sys.stdout.write(s)
    else:
        open(out, "w").write(s)


def info(path):
    r = PdfReader(path)
    print(f"Pages:           {len(r.pages)}")
    if r.pages:
        p = r.pages[0]
        w, h = float(p.mediabox.width), float(p.mediabox.height)
        print(f"Page size:       {w:g} x {h:g} pts{' (letter)' if (round(w), round(h)) in ((612, 792), (792, 612)) else ''}")
        print(f"Page rot:        {int(p.get('/Rotate', 0) or 0)}")
    print(f"Encrypted:       {'yes' if r.is_encrypted else 'no'}")


def main():
    tool, args = os.path.basename(sys.argv[0]), sys.argv[1:]
    if args and args[0] in ("pdffonts", "pdfimages", "pdftotext", "pdfinfo", "pdftoppm"):
        tool, args = args[0], args[1:]
    if args[:1] == ["-v"]:
        print(f"{tool} (pdfshim on pypdf, test-side stand-in)", file=sys.stderr)
        return
    if tool == "pdffonts":
        fonts(args[-1])
    elif tool == "pdfimages":
        images([a for a in args if not a.startswith("-")][0])
    elif tool == "pdftotext":
        pos = [a for a in args if not a.startswith("-") or a == "-"]
        text(pos[0], pos[1] if len(pos) > 1 else os.path.splitext(pos[0])[0] + ".txt")
    elif tool == "pdfinfo":
        info(args[-1])
    elif tool == "pdftoppm":
        print("pdftoppm (pdfshim): no rendering on this runner", file=sys.stderr)
    else:
        sys.exit(f"pdfshim: unknown tool {tool}")


if __name__ == "__main__":
    main()
