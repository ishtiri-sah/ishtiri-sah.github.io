#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a page that shows a price must carry a Product node.

main, 29 Dec: 220 priced pages had no Product node and every schema gate stayed green, because
each of them inspected the Product nodes it found instead of asking whether a priced page has one.
Search Console is what surfaced it: the a17 page's merchant listing item was invalid for a reason
that had nothing to do with the Offer — there was no Product at all.

    python3 build/check-product-node.py
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
bad = []
checked = 0
for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
    if path.endswith('index.html'):
        continue
    text = open(path, encoding='utf-8').read()
    if 'class="pbx"' not in text:
        continue                      # not a page with a price box
    checked += 1
    found = False
    for b in LD.findall(text):
        try:
            o = json.loads(b)
        except Exception:
            continue
        if isinstance(o, dict) and o.get('@type') == 'Product':
            found = True
            break
    if not found:
        bad.append(os.path.relpath(path, ROOT))
if bad:
    print('\n'.join(' %s: shows a price and carries no Product node' % b for b in bad[:20]))
    print('product node: %d page(s) with a price box · %d without a Product node' % (checked, len(bad)))
    sys.exit(1)
if checked == 0:
    print('product node: 0 page(s) with a price box — the gate compared nothing')
    sys.exit(1)
print('product node: %d priced page(s), every one carries a Product node' % checked)
