#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every <img> a page asks for has to be a file in the tree.

main, 23 Dec: a page may be left without a photo when the shop's gallery shows another
product, so the thing to guarantee is that no page points at a picture that is not there:
a broken image is worse than no image.

    python3 build/check-images.py
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = re.compile(r'<img\b[^>]*\bsrc="([^"]+)"')
missing = []
count = 0
for path in glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True):
    rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
    if rel.startswith(('.git/', 'build/')):
        continue
    try:
        t = open(path, encoding='utf-8', errors='replace').read()
    except OSError:
        continue
    for src in IMG.findall(t):
        if src.startswith(('http://', 'https://', 'data:', '//')):
            continue
        count += 1
        clean = src.split('?')[0].split('#')[0]
        target = os.path.normpath(os.path.join(os.path.dirname(path), clean.lstrip('/'))) \
            if not clean.startswith('/') else os.path.normpath(os.path.join(ROOT, clean.lstrip('/')))
        if not os.path.exists(target):
            missing.append('%s: img not on disk — %s' % (rel, src))
if missing:
    print('\n'.join(missing[:20]))
    print('images: %d local references, %d point at no file' % (count, len(missing)))
    sys.exit(1)
print('images: %d local references, every one is a file in the tree' % count)
