#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: price coverage — how many pages actually carry a price box.

Main, 22 Dec: this is the number that would have shown the damage in a second (1207 -> 1047).
Two rules, both must hold: the count never falls below 1200, and it never falls more than 2% below
the last recorded run.

The failure this catches (22 Dec): a build step named «out-of-stock prices put back» took the price
box off 186 pages. Every gate stayed green because they measure consistency, not presence, and the
only visible sign was the count. So the count is a gate now.

    python3 build/check-price-coverage.py            # compare with the recorded baseline
    python3 build/check-price-coverage.py --record   # accept today's count as the baseline
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, 'build', 'data', 'priced-baseline.json')
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
TOLERANCE = 0.02  # a real build moves the count by a page or two, never by hundreds
FLOOR = 1200      # main's absolute floor for this site


def count():
    n = 0
    for p in glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True):
        s = open(p, encoding='utf-8').read().translate(AR)
        if re.search(r'class="pnum"[^>]*>\s*[\d,]+\s*جنيه', s):
            n += 1
    return n


def main():
    now = count()
    if '--record' in sys.argv or not os.path.exists(BASE):
        json.dump({'priced_pages': now, 'recorded_at': '2026-12-22'}, open(BASE, 'w', encoding='utf-8'))
        print('priced pages: %d · baseline recorded' % now)
        return 0
    base = json.load(open(BASE, encoding='utf-8'))['priced_pages']
    faults = []
    if now < FLOOR:
        faults.append('only %d pages carry a price, below the floor of %d' % (now, FLOOR))
    if now < int(base * (1 - TOLERANCE)):
        faults.append('%d pages carry a price, more than 2%% below the last run (%d)' % (now, base))
    for f in faults:
        print(f)
    print('price coverage: %d priced pages · baseline %d · floor %d · %d faults'
          % (now, base, FLOOR, len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
