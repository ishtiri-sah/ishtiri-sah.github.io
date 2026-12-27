#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a Product node whose page shows a photo carries that photo in its structured data.

Main, 23 Dec: Google wants `image` on a Product, and a generic picture or a logo is worse than
none. So the rule is the page's own photo, and a page that has one must say so in the schema.
Pages with no photo are counted and reported, not failed: they need the shop's own picture.
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
IMG = re.compile(r'<img\b[^>]*\bsrc="([^"]+)"')
BLOCK = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
faults = []
with_photo = without = 0
for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
    rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
    if rel.startswith(('build/', '.git/')):
        continue
    text = open(path, encoding='utf-8').read()
    photos = [s for s in IMG.findall(text) if not s.startswith(('http', 'data:', '//'))]
    for body in BLOCK.findall(text):
        try:
            data = json.loads(body)
        except Exception:
            continue
        for node in ([data] if isinstance(data, dict) else data):
            if not isinstance(node, dict) or node.get('@type') != 'Product':
                continue
            if node.get('image'):
                with_photo += 1
            elif photos:
                faults.append('%s: the page shows a photo, the Product node has no image' % rel)
            else:
                without += 1
if faults:
    print('schema image: %d fault(s)' % len(faults))
    for f in faults[:15]:
        print('  ' + f)
    sys.exit(1)
print('schema image: %d Product node(s) carry an image, %d still need the shop photo'
      % (with_photo, without))
