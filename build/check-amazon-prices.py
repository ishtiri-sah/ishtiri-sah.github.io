#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fail the build if any price on the site is attributed to Amazon.

Amazon is closed to us at platform level (18 December 2026), so a price read from it could not
be re-read, and the site's own rule is that a price ships with the day it was read. A page that
quotes an Amazon price would therefore be unverifiable the moment it published — and a table
that compares Amazon with another store would keep a column we cannot refresh.

The site publishes store prices from 2B, Raneen, B.TECH and Samsung Egypt only. methodology.html
is allowed to mention Amazon because it explains that we never publish an Amazon price.

    python3 build/check-amazon-prices.py     # exit 1 on a fault
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALLOWED = {'methodology.html'}
SRC = re.compile(r'class="psrc"[^>]*>(.{0,300}?)</p>', re.S)
PRICE_AMZ = re.compile(r'(سعر|السعر|بـ)\s*(?:أمازون|amazon)|(?:أمازون|amazon)\s*(?:بـ|بسعر)\s*[\d٠-٩]', re.I)


def main():
    faults = []
    checked = 0
    for p in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        if rel.startswith(('build/', 'img/')) or rel in ALLOWED:
            continue
        checked += 1
        t = open(p, encoding='utf-8', errors='replace').read()
        m = SRC.search(t)
        if m and re.search(r'amazon', m.group(1), re.I):
            faults.append('%s: the price source line names Amazon' % rel)
        for tbl in re.finditer(r'<table.*?</table>', t, re.S):
            if 'أمازون' in tbl.group(0) or 'amazon' in tbl.group(0).lower():
                faults.append('%s: a comparison table holds an Amazon column' % rel)
                break
        if PRICE_AMZ.search(re.sub(r'<[^>]+>', ' ', t)):
            faults.append('%s: states an Amazon price in the text' % rel)
    for f in faults:
        print(f)
    print('amazon price check: %d faults, %d pages checked' % (len(faults), checked))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
