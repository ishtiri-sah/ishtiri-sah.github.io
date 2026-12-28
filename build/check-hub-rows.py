#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""No row on a price index may show a price with nowhere to go.

A row that carries a price and no link — no product page of ours and no shop link — leaves the
reader with a number they cannot act on. This fails the build if one appears, and also fails when
a row has no Latin search key, because a row nobody can find is a row that does not work either.
"""
import os
import re
import sys

ROOT = '.'
PAGES = [l.strip() for l in open('build/data/hub-pages.txt', encoding='utf-8') if l.strip()]
bad = []
rows = 0
for p in PAGES:
    if not os.path.exists(p):
        continue
    s = open(p, encoding='utf-8').read()
    tb = re.search(r'<table class="cmp">.*?<tbody>(.*?)</tbody>', s, re.S)
    if not tb:
        continue
    for row in re.findall(r'<tr[^>]*>.*?</tr>', tb.group(1), re.S):
        rows += 1
        hrefs = re.findall(r'href="([^"]+)"', row)
        if not hrefs:
            name = re.sub('<[^>]+>', ' ', row)[:50]
            bad.append('%s: row with a price and no link — %s' % (p, name.strip()))
        if 'data-nl=""' in row:
            name = re.sub('<[^>]+>', ' ', row)[:50]
            bad.append('%s: row with no search key — %s' % (p, name.strip()))
if bad:
    print('\n'.join(bad[:20]))
    sys.exit(1)
print('hub rows: %d, every row has a link and a search key' % rows)
