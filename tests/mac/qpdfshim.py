#!/usr/bin/env python3
"""Test-side stand-in for the qpdf commands the Mac harness uses, built on pikepdf (which bundles libqpdf).

Used only on macOS x86_64 runners, where Homebrew has no Intel bottles since Sept 2026 and builds qpdf from source
(~40 min per job). Covers: --version; [--allow-weak-crypto] --encrypt U O 40|128|256 [--use-aes=y] [--modify=none]
[--assemble=n] [--print=none] -- in out; --rotate=+N in out; --json file (qpdf JSON v2 shape: {"qpdf": [header,
{"obj:N G R": {"value": ...}}]}); --qdf --object-streams=disable in - (uncompressed PDF to stdout);
--show-encryption file. Never part of the product."""
import sys

import pikepdf


def js(o, depth=0):
    if depth > 40:
        return None
    if isinstance(o, pikepdf.Object) and o.is_indirect and depth > 0:
        return f"{o.objgen[0]} {o.objgen[1]} R"
    if isinstance(o, pikepdf.Name):
        return str(o)
    if isinstance(o, pikepdf.String):
        try:
            return "u:" + str(o)
        except Exception:
            return "b:" + bytes(o).hex()
    if isinstance(o, pikepdf.Array):
        return [js(x, depth + 1) for x in o]
    if isinstance(o, pikepdf.Stream):
        return {"stream": {"dict": {str(k): js(v, depth + 1) for k, v in o.items()}}}
    if isinstance(o, pikepdf.Dictionary):
        return {str(k): js(v, depth + 1) for k, v in o.items()}
    if isinstance(o, bool):
        return o
    if isinstance(o, (int, float)):
        return o
    try:
        return float(o) if "." in str(o) else int(o)
    except Exception:
        return str(o)


def to_json(path):
    import json
    with pikepdf.open(path) as pdf:
        objs = {}
        for o in pdf.objects:
            if o is None:
                continue
            try:
                n, g = o.objgen
            except Exception:
                continue
            if n == 0:
                continue
            objs[f"obj:{n} {g} R"] = {"value": js(o, 0)}
        print(json.dumps({"version": 2, "qpdf": [{"jsonversion": 2, "pdfversion": str(pdf.pdf_version)}, objs]}))


def encrypt(args, weak):
    i = args.index("--encrypt")
    user, owner, bits = args[i + 1], args[i + 2], int(args[i + 3])
    opts = args[i + 4:args.index("--")]
    src, dst = args[args.index("--") + 1:args.index("--") + 3]
    allow = dict(accessibility=True, extract=True, modify_annotation=True, modify_assembly=True, modify_form=True,
                 modify_other=True, print_lowres=True, print_highres=True)
    for o in opts:
        if o == "--modify=none":
            allow.update(modify_annotation=False, modify_assembly=False, modify_form=False, modify_other=False)
        elif o == "--assemble=n":
            allow.update(modify_assembly=False)
        elif o == "--print=none":
            allow.update(print_lowres=False, print_highres=False)
    R = {256: 6, 128: 4, 40: 2}[bits]
    aes = bits == 256 or "--use-aes=y" in opts
    enc = pikepdf.Encryption(user=user, owner=owner, R=R, aes=aes, metadata=R >= 4, allow=pikepdf.Permissions(**allow))
    with pikepdf.open(src) as pdf:
        pdf.save(dst, encryption=enc)


def main():
    a = sys.argv[1:]
    if not a or a[0] == "--version":
        print("qpdf version 11 (qpdfshim on pikepdf %s, test-side stand-in)" % pikepdf.__version__)
        return
    weak = "--allow-weak-crypto" in a
    a = [x for x in a if x != "--allow-weak-crypto"]
    if "--encrypt" in a:
        return encrypt(a, weak)
    if any(x.startswith("--rotate=") for x in a):
        deg = int([x for x in a if x.startswith("--rotate=")][0].split("=")[1].split(":")[0])
        src, dst = [x for x in a if not x.startswith("--")][:2]
        with pikepdf.open(src) as pdf:
            for p in pdf.pages:
                p.rotate(deg, relative=True)
            pdf.save(dst)
        return
    if a[0] == "--json":
        return to_json(a[1])
    if a[0] == "--show-encryption":
        with pikepdf.open(a[1]) as pdf:
            e = pdf.encryption
            print(f"R = {e.R}\nP = {e.P}\nUser password = \nbits = {e.bits}" if pdf.is_encrypted else "File is not encrypted")
        return
    if "--qdf" in a:
        src = [x for x in a if not x.startswith("--")][0]
        with pikepdf.open(src) as pdf:
            pdf.save(sys.stdout.buffer, qdf=True, object_stream_mode=pikepdf.ObjectStreamMode.disable, compress_streams=False)
        return
    sys.exit("qpdfshim: unsupported: " + " ".join(a))


if __name__ == "__main__":
    main()
