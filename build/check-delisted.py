#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page whose product the merchant delisted must not read as a live offer.

Three things have to hold on every slug that carries a `headline` in unavailable-now.json:
the headline notice is on the page, the Product offer says Discontinued, and no offer URL points
at the shop page that now answers 404. Also checks that no other page offers a delisted product
as an alternative, because a dead product is not a substitute for anything.
Exit 1 on a breach.
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'build', 'data', 'unavailable-now.json')
bad = []
data = json.load(open(DATA, encoding='utf-8'))
delisted = {k: v for k, v in data.items() if v.get('headline')}
for slug, meta in delisted.items():
    path = os.path.join(ROOT, 'prices', slug + '.html')
    if not os.path.exists(path):
        bad.append('%s: page missing' % slug)
        continue
    s = open(path, encoding='utf-8').read()
    if meta['headline'] not in s:
        bad.append('%s: headline «%s» not on the page' % (slug, meta['headline']))
    if 'schema.org/Discontinued' not in s:
        bad.append('%s: offer is not Discontinued' % slug)
    for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
        if '"Offer"' in m and 'raneen.com' in m:
            bad.append('%s: offer still carries a shop URL' % slug)
# a delisted slug must not sit in another product's comparison/alternative list
comp = [p for p in glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)
        if '/comps/' in p.replace(os.sep, '/') or os.path.basename(p).startswith('c-')]
for p in comp:
    s = open(p, encoding='utf-8').read()
    for slug in delisted:
        if slug + '.html' in s:
            bad.append('%s: offers delisted product %s' % (os.path.relpath(p, ROOT), slug))
if bad:
    print('\n'.join(bad))
    sys.exit(1)
print('delisted pages: %d, all say it plainly and none is offered as an alternative' % len(delisted))
