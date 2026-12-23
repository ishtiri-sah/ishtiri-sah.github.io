#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: the seller in the structured data is the seller the page names.

Main, 23 Dec: a page that shows `cairotrading` in its read line must not offer the product in
Google's eyes as «رنين». Exit 1 on any disagreement.
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
LINE = re.compile(r'([A-Za-z][A-Za-z0-9._-]{2,})\s*·\s*(?:متوفر|غير متوفر|مش متوفر)')
BLOCK = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
faults = 0
pages = 0
for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
    text = open(path, encoding='utf-8').read()
    m = LINE.search(text)
    if not m:
        continue
    pages += 1
    seller = m.group(1)
    for body in BLOCK.findall(text):
        try:
            data = json.loads(body)
        except Exception:
            continue
        for node in ([data] if isinstance(data, dict) else data):
            if not isinstance(node, dict) or node.get('@type') != 'Product':
                continue
            offers = node.get('offers')
            offers = offers if isinstance(offers, list) else [offers] if isinstance(offers, dict) else []
            for offer in offers:
                s = offer.get('seller')
                name = s.get('name') if isinstance(s, dict) else s
                if name != seller:
                    faults += 1
                    print('%s: schema seller %r, page seller %r' % (os.path.relpath(path), name, seller))
if faults:
    print('schema seller: %d disagreement(s) over %d pages' % (faults, pages))
    sys.exit(1)
print('schema seller: %d page(s) name one seller in both places' % pages)
