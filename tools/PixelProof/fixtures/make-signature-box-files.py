# TESTING ONLY. D-228 proofs: makes made-up files (no real documents) in the current folder:
#   made-up-letter.pdf (2 pages, a "Signed:" line on page 2), made-up-turned.pdf (/Rotate 90),
#   made-up-scribble.png (a scribble standing in for a handwritten signature).
# The test certificate: openssl req -x509 -newkey rsa:2048 -keyout k.pem -out c.pem -days 365 -nodes -subj "/CN=A. Shiva/O=Chuvadi Test"
#                       openssl pkcs12 -export -inkey k.pem -in c.pem -out made-up-test.pfx -passout pass:pw
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from PIL import Image, ImageDraw

c = canvas.Canvas("made-up-letter.pdf", pagesize=A4)
for i in (1, 2):
    c.setFont("Helvetica-Bold", 16); c.drawString(60, 780, "Made-up letter for the signature box proofs")
    c.setFont("Helvetica", 11)
    for l in range(30): c.drawString(60, 740 - l * 16, f"Line {l + 1} of page {i}: sample text that stands in for a real letter.")
    if i == 2: c.drawString(60, 180, "Signed:"); c.line(110, 178, 300, 178)
    c.showPage()
c.save()

c = canvas.Canvas("made-up-turned.pdf", pagesize=A4)
c.setPageRotation(90)
c.setFont("Helvetica-Bold", 16); c.drawString(60, 780, "Made-up page with /Rotate 90 (shown landscape)")
c.showPage(); c.save()

im = Image.new("RGBA", (360, 140), (255, 255, 255, 0)); d = ImageDraw.Draw(im)
pts = [(10, 100), (40, 40), (60, 110), (90, 30), (120, 100), (150, 50), (170, 95), (210, 40), (240, 90), (280, 60), (340, 80)]
d.line(pts, fill=(20, 30, 120, 255), width=6, joint="curve"); im.save("made-up-scribble.png")
