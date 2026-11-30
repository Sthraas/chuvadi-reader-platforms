# TESTING ONLY. BUG-25: makes three made-up PDFs (500 text pages, 40 text pages, 12 picture pages). Run from the folder to write into.
# Made-up test files only (no real documents).
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from PIL import Image
import random, io
random.seed(7)
def text_file(name, pages):
    c = canvas.Canvas(name, pagesize=A4)
    for i in range(pages):
        c.setFont("Helvetica-Bold", 18); c.drawString(60, 790, f"Test document - page {i+1} of {pages}")
        c.setFont("Helvetica", 10)
        for l in range(55):
            c.drawString(60, 760 - l*12, " ".join(random.choice(["alpha","beta","gamma","delta","shelf","desk","page","memory","layout","sample"]) for _ in range(12)))
        for k in range(20):
            c.rect(random.randint(40,500), random.randint(40,700), random.randint(10,80), random.randint(10,80))
        c.showPage()
    c.save()
def image_file(name, pages):
    c = canvas.Canvas(name, pagesize=A4)
    for i in range(pages):
        im = Image.new("RGB", (1600, 2200))
        px = im.load()
        for y in range(0, 2200, 4):
            for x in range(0, 1600, 4):
                v = ((x*3 + y*2 + i*40) % 256, (x + y*5) % 256, (x*7 - y + i*9) % 256)
                for dy in range(4):
                    for dx in range(4): px[x+dx, y+dy] = v
        b = io.BytesIO(); im.save(b, "JPEG", quality=85); b.seek(0)
        c.drawImage(ImageReader(b), 30, 30, 535, 780); c.drawString(40, 815, f"Image page {i+1}")
        c.showPage()
    c.save()
text_file("F02-made-up-500p.pdf", 500)
text_file("made-up-text-40p.pdf", 40)
image_file("made-up-images-12p.pdf", 12)
