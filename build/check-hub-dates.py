#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A hub's dates must equal priceread.hub_date(page) — the same function the writer calls.

Three ways a hub can lie, all faults:
  1. it prints a date older than every product a visitor can reach from it (a stale saved field);
  2. it prints a date newer than that oldest product (hiding an old price);
  3. it prints a price-review date although no priced product is reachable from it.

Both lines on the page («أقدم قراية» and «آخر مراجعة للأسعار») carry the same number, so both are
checked against it. The number itself comes from build/priceread.py: one definition, called by
the writer and by this gate, so the two can never disagree about a fact they share.

    python3 build/check-hub-dates.py
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import priceread

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
M = priceread.MONTHS
STATED = re.compile(r'أقدم قراية:\s*<b>(\d{1,2})\s+(\S+)\s+(\d{4})</b>')
REVIEW = re.compile(r'آخر مراجعة(?: كاملة)? للأسعار:\s*(\d{1,2})\s+(\S+)\s+(\d{4})')


def parse(m):
    if not m or m.group(2) not in M:
        return None
    return (int(m.group(3)), M[m.group(2)], int(m.group(1)))


def main():
    products = priceread.all_products()
    faults = []
    hubs = ['prices/index.html', 'prices/all.html', 'sitemap.html']
    hubs += [os.path.relpath(p, ROOT).replace(os.sep, '/')
             for p in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', 'index.html'), recursive=True))]
    seen = set()
    for rel in hubs:
        if rel in seen or not os.path.exists(os.path.join(ROOT, rel)):
            continue
        seen.add(rel)
        text = open(os.path.join(ROOT, rel), encoding='utf-8').read().translate(AR)
        real = priceread.hub_date(rel, text, products)
        # on the two site-wide indexes the «آخر مراجعة» line follows the review-date rule
        # (the newest read), so only «أقدم قراية» is checked against hub_date there
        sitewide = rel in priceread.SITEWIDE
        present = []
        for name, pattern in (('أقدم قراية', STATED), ('آخر مراجعة للأسعار', REVIEW)):
            if sitewide and name == 'آخر مراجعة للأسعار':
                continue
            stated = parse(pattern.search(text))
            if stated:
                present.append(name)
            if real is None:
                if stated:
                    faults.append('%s: prints «%s» but no priced product is reachable from it'
                                  % (rel, name))
                continue
            if stated is None:
                continue
            if stated != real:
                faults.append('%s: «%s» says %04d-%02d-%02d but the oldest reachable read is %04d-%02d-%02d'
                              % ((rel, name) + stated + real))
        if real is not None and not present:
            faults.append('%s: priced products reachable but no date line at all' % rel)
    for f in faults:
        print(f)
    print('\n%d hub date faults' % len(faults))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
