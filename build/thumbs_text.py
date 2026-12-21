#!/usr/bin/env python3
"""Composite thumbnail text onto the three base images -> deliverables/thumbnail_N.jpg"""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DELIV = os.path.join(ROOT, "deliverables")
FONTD = os.path.join(ROOT, "build", "fonts")
ANTON = os.path.join(FONTD, "Anton-Regular.ttf")
BEVAS = os.path.join(FONTD, "BebasNeue-Regular.ttf")
INK = (20, 17, 15); RED = (179, 32, 42); PAPER = (232, 220, 194)

JOBS = [
    ("thumb_base_1.png", "thumbnail_1.jpg",
     [("THE TOWN", PAPER, 150), ("THAT DANCED", RED, 150), ("ITSELF TO DEATH", PAPER, 110)],
     "WRONG"),
    ("thumb_base_2.png", "thumbnail_2.jpg",
     [("400 DANCERS.", RED, 165), ("NO STOPS.", PAPER, 165), ("STRAUSBURG 1518", PAPER, 80)],
     None),
    ("thumb_base_3.png", "thumbnail_3.jpg",
     [("CASE FILE 001", PAPER, 140), ("THE DANCING PLAGUE", RED, 110)],
     "UNSOLVED"),
]

def fit(img, size=(1280, 720)):
    return img.resize(size, Image.LANCZOS)

for base, out, lines, stamp in JOBS:
    p = os.path.join(DELIV, base)
    if not os.path.exists(p):
        print("skip (no base):", base); continue
    im = fit(Image.open(p).convert("RGB"))
    d = ImageDraw.Draw(im)
    # left panel for text
    panel = Image.new("RGBA", im.size, (0, 0, 0, 0))
    pd = ImageDraw.Draw(panel)
    pd.rectangle((0, 0, 640, 720), fill=(20, 17, 15, 210))
    im = Image.alpha_composite(im.convert("RGBA"), panel).convert("RGB")
    d = ImageDraw.Draw(im)
    y = 90
    for txt, col, sz in lines:
        # fix known typo in thumb2 base line
        if txt == "STRAUSBURG 1518":
            txt = "STRASBOURG 1518"
        f = ImageFont.truetype(ANTON if sz > 90 else BEVAS, sz)
        bb = d.textbbox((0, 0), txt, font=f, stroke_width=4)
        tw = bb[2] - bb[0]
        if tw > 600:
            f = ImageFont.truetype(ANTON if sz > 90 else BEVAS, int(sz * 600 / tw))
            bb = d.textbbox((0, 0), txt, font=f, stroke_width=4)
        d.text((30, y), txt, font=f, fill=col, stroke_width=4, stroke_fill=INK)
        y += (bb[3] - bb[1]) + 18
    if stamp:
        f = ImageFont.truetype(ANTON, 96)
        bb = d.textbbox((0, 0), stamp, font=f, stroke_width=5)
        sw, sh = bb[2]-bb[0] + 60, bb[3]-bb[1] + 40
        st = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
        sd = ImageDraw.Draw(st)
        sd.rectangle((4, 4, sw-5, sh-5), outline=RED, width=8)
        sd.text((30 - bb[0], 20 - bb[1]), stamp, font=f, fill=RED, stroke_width=3, stroke_fill=(120, 20, 26))
        st = st.rotate(-8, expand=True)
        im.paste(st, (im.width - sw - 60, 60), st)
    im.convert("RGB").save(os.path.join(DELIV, out), quality=92)
    print("wrote", out)
