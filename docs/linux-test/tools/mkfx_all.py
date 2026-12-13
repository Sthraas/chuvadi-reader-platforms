# Re-makes every Linux Test fixture at the paths the tools expect (test-only; never shipped). Run with the system
# python3 (pikepdf, reportlab) after a workspace reset:  python3 mkfx_all.py <lx worktree, e.g. /home/claude/lx32>
#   /home/claude/lt/{five-pages.pdf, second.pdf, sample.docx, sample.xlsx}
#   /home/claude/rx/{notzip.xlsx, missing-part.docx, badxref.pdf, both-pw-noprint.pdf (u-pass), both-pw-noprint-2.pdf (o-pass)}
#   /home/claude/exact/{exact.docx, exact.xlsx}, /home/claude/crop/{rot4.pdf, crop.pdf}
#   /home/claude/mk/{mark-rot.pdf, find-top.pdf, three-sheets.xlsx, three-sheets-b.xlsx}
#   /home/claude/mk/{p33 (fixtures/patch33), p35 (mkfx35.py), p38 (plain.pdf, big.pdf), crash (mkcrash.py)}
#   /home/claude/mk/bl67w/link-out.{md,docx,html}; /tmp/chvd-stall (slow.pdf, slow.xlsx, slow.docx pipes)
import os, sys, io, shutil, subprocess, zipfile
import pikepdf
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

LX = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__)); FXD = os.path.join(HERE, "..", "fixtures")
OFFICE = os.path.join(LX, "tests/ChuvadiReader.Tests/Fixtures/Office")
def mkd(*p):
    d = os.path.join(*p); os.makedirs(d, exist_ok=True); return d
def text_pdf(path, pages, label):
    b = io.BytesIO(); c = canvas.Canvas(b, pagesize=A4)
    for n in range(1, pages + 1):
        c.setFont("Helvetica", 28); c.drawString(72, 760, f"{label} page {n}")
        c.setFont("Helvetica", 12); c.drawString(72, 730, f"Linux Test fixture text on page {n} of {pages}.")
        c.showPage()
    c.save(); open(path, "wb").write(b.getvalue())
def cp(src, dst): shutil.copyfile(src, dst)

lt, rx, ex, crop, mk = mkd("/home/claude/lt"), mkd("/home/claude/rx"), mkd("/home/claude/exact"), mkd("/home/claude/crop"), mkd("/home/claude/mk")
text_pdf(f"{lt}/five-pages.pdf", 5, "Five"); text_pdf(f"{lt}/second.pdf", 2, "Second")
cp(f"{OFFICE}/landscape.docx", f"{lt}/sample.docx"); cp(f"{OFFICE}/values.xlsx", f"{lt}/sample.xlsx")

# damaged and locked files
open(f"{rx}/notzip.xlsx", "wb").write(b"This is not a zip file, so it can't be an Excel workbook.\n" * 10)
with zipfile.ZipFile(f"{lt}/sample.docx") as zi, zipfile.ZipFile(f"{rx}/missing-part.docx", "w", zipfile.ZIP_DEFLATED) as zo:
    for i in zi.infolist():
        if i.filename != "word/document.xml": zo.writestr(i, zi.read(i))
raw = open(f"{lt}/five-pages.pdf", "rb").read(); x = raw.rfind(b"startxref")
open(f"{rx}/badxref.pdf", "wb").write(raw[:x] + b"startxref\n999999\n%%EOF\n")
noprint = pikepdf.Permissions(print_lowres=False, print_highres=False)
for name in ("both-pw-noprint.pdf", "both-pw-noprint-2.pdf"):
    with pikepdf.open(f"{lt}/five-pages.pdf") as p:
        p.save(f"{rx}/{name}", encryption=pikepdf.Encryption(owner="o-pass", user="u-pass", R=6, allow=noprint))

for f in ("exact.docx", "exact.xlsx"): cp(f"{FXD}/{f}", f"{ex}/{f}")
cp(f"{FXD}/rot4.pdf", f"{crop}/rot4.pdf"); cp(f"{FXD}/crop.pdf", f"{crop}/crop.pdf")
for f in ("mark-rot.pdf", "find-top.pdf", "three-sheets.xlsx", "three-sheets-b.xlsx"): cp(f"{FXD}/{f}", f"{mk}/{f}")

# fixture dirs
if os.path.isdir(f"{mk}/p33"): shutil.rmtree(f"{mk}/p33")
shutil.copytree(f"{FXD}/patch33", f"{mk}/p33")
subprocess.run(["python3", f"{HERE}/mkfx35.py", f"{mk}/p35"], check=True, stdout=subprocess.DEVNULL)
p38 = mkd(mk, "p38"); cp(f"{FXD}/rot4.pdf", f"{p38}/plain.pdf")
subprocess.run(["qpdf", "--empty", "--pages", *([f"{FXD}/rot4.pdf"] * 100), "--", f"{p38}/big.pdf"], check=True)
for f in ("sample.docx", "sample.xlsx"): cp(f"{lt}/{f}", f"{p38}/{f}")
subprocess.run(["/usr/bin/python3.12", f"{HERE}/mkcrash.py", mkd(mk, "crash")], check=True, stdout=subprocess.DEVNULL)

# links (B-43): Markdown, Word and HTML each with one web link
bl = mkd(mk, "bl67w")
open(f"{bl}/link-out.md", "w").write("# Links\n\nSee [the test page](https://example.org/chvd-link-test) for more.\n")
open(f"{bl}/link-out.html", "w").write('<!doctype html><html><body><p>See <a href="https://example.org/chvd-html-link">the html test page</a> for more.</p></body></html>\n')
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
docx = {
 "[Content_Types].xml": '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>',
 "_rels/.rels": '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
 "word/_rels/document.xml.rels": '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rIdL" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" Target="https://example.org/chvd-docx-link" TargetMode="External"/></Relationships>',
 "word/document.xml": f'<?xml version="1.0" encoding="UTF-8"?><w:document {W}><w:body><w:p><w:r><w:t xml:space="preserve">See </w:t></w:r><w:hyperlink r:id="rIdL"><w:r><w:rPr><w:color w:val="0563C1"/><w:u w:val="single"/></w:rPr><w:t>the docx test page</w:t></w:r></w:hyperlink><w:r><w:t xml:space="preserve"> for more.</w:t></w:r></w:p></w:body></w:document>',
}
with zipfile.ZipFile(f"{bl}/link-out.docx", "w", zipfile.ZIP_DEFLATED) as z:
    for k, v in docx.items(): z.writestr(k, v)

# stalled sources (never delete /tmp/chvd-stall while a test runs)
st = mkd("/tmp/chvd-stall")
for f in ("slow.pdf", "slow.xlsx", "slow.docx"):
    if not os.path.exists(f"{st}/{f}"): os.mkfifo(f"{st}/{f}")
cp(f"{HERE}/dragsrc.py", os.path.join(mkd("/home/claude/lt2"), "dragsrc.py"))
print("fixtures made")
