#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Throw out card photos that are blank, a plain gradient, or the same picture as another.

Two defects this fixes, both seen on the live site:

  - a card showing a faint grey rectangle: a "product photo" that is really an empty
    frame, which reads to a visitor as a broken image, not as a product,
  - two cards on the same page showing the same picture under two file names.

A featureless image is one with almost no contrast left after removing the white
background. A duplicate is another file whose 64x40 grey signature is practically identical to
an earlier one (mean difference under half a grey level) - a straight pixel comparison of the whole picture, so two
different products on the same white background stay separate.

Rejected files are moved to img/_rejected/ (nothing is deleted) and the pickers only ever
look at img/card/, so a rejected photo cannot come back.

Run from the repo root:  python3 build/prune-photos.py
"""
import glob
import os
import shutil

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("SITE_ROOT") or os.path.dirname(HERE)
REJECT = os.path.join(ROOT, "img", "_rejected")

FLAT_STDDEV = 12.0      # below this there is no product in the frame, only a wash
DUP_MAD = 0.5           # mean absolute difference on a 64x40 grey signature: only a real copy scores this low


def grey(path, size=(64, 40)):
    im = Image.open(path).convert("L").resize(size, Image.LANCZOS)
    return list(im.getdata())  # noqa: Pillow deprecation is harmless here


def stddev(path):
    im = Image.open(path).convert("L")
    px = list(im.resize((64, 40), Image.LANCZOS).getdata())
    m = sum(px) / len(px)
    return (sum((p - m) ** 2 for p in px) / len(px)) ** 0.5


def mad(a, b):
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


def main():
    os.makedirs(REJECT, exist_ok=True)
    keepfile = os.path.join(HERE, "keep-photos.txt")
    KEEP = set()
    if os.path.exists(keepfile):
        KEEP = {l.strip() for l in open(keepfile, encoding="utf-8") if l.strip()}
    moved_flat, moved_dup = [], []
    for folder in ("img/card", "img/thumb"):
        files = sorted(glob.glob(os.path.join(ROOT, folder, "*.jpg")))
        kept = []
        for f in files:
            stem = os.path.splitext(os.path.basename(f))[0]
            try:
                if stem in KEEP:
                    kept.append((f, grey(f)))
                    continue
                if stddev(f) < FLAT_STDDEV:
                    moved_flat.append(f)
                    continue
                sig = grey(f)
            except Exception:
                moved_flat.append(f)
                continue
            twin = next((k for k, ksig in kept if mad(sig, ksig) < DUP_MAD), None)
            if twin:
                moved_dup.append((f, twin))
            else:
                kept.append((f, sig))
    blocked = set()
    for f in moved_flat + [x for x, _ in moved_dup]:
        if os.path.basename(os.path.dirname(f)) == "card":
            blocked.add(os.path.splitext(os.path.basename(f))[0])
        shutil.move(f, os.path.join(REJECT, os.path.basename(f)))
    # remember them, so the generator does not recreate a rejected photo from its source
    listfile = os.path.join(HERE, "rejected-photos.txt")
    old = set()
    if os.path.exists(listfile):
        old = {l.strip() for l in open(listfile, encoding="utf-8") if l.strip()}
    with open(listfile, "w", encoding="utf-8") as fh:
        for name in sorted(old | blocked):
            fh.write(name + "\n")
    print("blocked stems:", len(old | blocked))

    print("flat/blank moved:", len(moved_flat))
    for f in moved_flat:
        print("   ", os.path.basename(f))
    print("duplicate moved:", len(moved_dup))
    for f, twin in moved_dup:
        print("   ", os.path.basename(f), "==", os.path.basename(twin))


if __name__ == "__main__":
    main()
