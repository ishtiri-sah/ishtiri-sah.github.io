#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Make the 16:10 card image used at the top of a category-page card.

The product photos we hold are 1000x1000 squares (img/<subject>/*.jpg) plus a 4:3
104px thumbnail (img/thumb/*.jpg). A category card shows a wide image across the top
of the card, so a square would either be cropped through the product or stretched.
This pads each square onto a white 800x500 canvas instead: the whole product stays
visible, and the file is small enough for a phone.

Run from the repo root:  python3 build/make-card-thumbs.py
"""
import glob
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("SITE_ROOT") or os.path.dirname(HERE)
OUT = os.path.join(ROOT, "img", "card")
W, H = 800, 500

os.makedirs(OUT, exist_ok=True)

BLOCK = set()
_blockfile = os.path.join(HERE, "rejected-photos.txt")
if os.path.exists(_blockfile):
    BLOCK = {l.strip() for l in open(_blockfile, encoding="utf-8") if l.strip()}

made = 0
for src in sorted(glob.glob(os.path.join(ROOT, "img", "*", "*.jpg")) +
                  glob.glob(os.path.join(ROOT, "img", "*", "*.png"))):
    subject = os.path.basename(os.path.dirname(src))
    if subject in ("thumb", "card", "_rejected", "tile"):
        continue
    stem = subject + "-" + os.path.splitext(os.path.basename(src))[0]
    if stem in BLOCK:
        continue
    dst = os.path.join(OUT, stem + ".jpg")
    im = Image.open(src)
    if im.mode in ("RGBA", "LA", "P"):
        # a transparent PNG composited straight to RGB turns its background black, which
        # reads on the site as a broken image next to the white-background photos
        im = im.convert("RGBA")
        flat = Image.new("RGB", im.size, (255, 255, 255))
        flat.paste(im, mask=im.split()[-1])
        im = flat
    else:
        im = im.convert("RGB")
    scale = min((W - 96) / im.width, (H - 80) / im.height)
    im = im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.LANCZOS)
    canvas = Image.new("RGB", (W, H), (255, 255, 255))
    canvas.paste(im, ((W - im.width) // 2, (H - im.height) // 2))
    canvas.save(dst, "JPEG", quality=82, optimize=True, progressive=True)
    made += 1

print("card thumbs", made)
