#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: the number of pages showing a price cannot fall off a cliff in one build.

The failure this catches (22 Dec): a build step named «out-of-stock prices put back» took the price
box off 186 pages. Every gate stayed green because they measure consistency, not presence, and the
only visible sign was the count. So the count is a gate now.

    python3 build/check-priced-count.py            # compare with the recorded baseline
    python3 build/check-priced-count.py --record   # accept today's count as the baseline
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, 'build', 'data', 'priced-baseline.json')
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
TOLERANCE = 0.03  # a real build moves the count by a page or two, never by hundreds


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
    floor = int(base * (1 - TOLERANCE))
    if now < floor:
        print('priced pages: %d now, %d at the last baseline · a step removed prices from pages'
              % (now, base))
        print('priced pages: %d faults' % 1)
        return 1
    print('priced pages: %d now · baseline %d · 0 faults' % (now, base))
    return 0


if __name__ == '__main__':
    sys.exit(main())
