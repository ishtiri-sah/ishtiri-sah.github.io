#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a price that cannot be real is not published.

Two tests, because one alone either misses absurd numbers or buries the team in false alarms:
  1. a hard band every consumer price must sit inside (10 to 5,000,000 جنيه);
  2. a price more than ten times the 90th percentile of its own section. The percentile is used
     instead of the median because a section mixes a 299 جنيه accessory with a 25,000 جنيه bed, and
     the median would call the bed an error. There is deliberately no low-side test: a 469 جنيه
     feature phone sits legitimately in a section of 9,000 جنيه smartphones, so a low-side rule
     would flag real products and teach everyone to ignore the gate.

    python3 build/check-price-outliers.py
"""
import glob, os, re, statistics, sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
FLOOR, CEIL = 10, 5_000_000


def pct(vals, q):
    vals = sorted(vals)
    if not vals:
        return 0
    k = max(0, min(len(vals) - 1, int(round(q * (len(vals) - 1)))))
    return vals[k]


def main():
    rows = []
    for p in glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True):
        if p.endswith('index.html'):
            continue
        s = open(p, encoding='utf-8').read()
        if 'data-noprice="1"' in s or 'data-stale="1"' in s:
            continue
        m = re.search(r'class="pnum"[^>]*>\s*([\d,]+)\s*جنيه', s.translate(AR))
        if not m:
            continue
        rows.append((os.path.relpath(p, ROOT), '/'.join(os.path.relpath(p, ROOT).split('/')[:2]),
                     int(m.group(1).replace(',', ''))))
    by = defaultdict(list)
    for _, sec, price in rows:
        by[sec].append(price)
    faults = []
    for page, sec, price in rows:
        if price < FLOOR or price > CEIL:
            faults.append('%s: %d جنيه is outside the publishable band' % (page, price))
            continue
        vals = by[sec]
        if len(vals) < 8:
            continue
        hi = pct(vals, 0.9)
        if hi and price > 10 * hi:
            faults.append('%s: %d جنيه is over ten times the section 90th percentile (%d)'
                          % (page, price, hi))
    for f in faults[:20]:
        print(f)
    print('price outliers: %d priced pages checked · %d faults' % (len(rows), len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
