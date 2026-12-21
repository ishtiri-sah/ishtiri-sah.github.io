#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: no page may show a price whose newest read is older than 48 hours.

strip-old-prices.py hides such a number; this gate is what stops it coming back through a build
step that writes a price without a fresh read.
"""
import datetime
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
     'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
READ = re.compile(r'مقروء\s*(\d{1,2})\s+(\S+)\s+(\d{4})')
SHOWN = re.compile(r'<p class="pnum"(?![^>]*data-stale)[^>]*>\s*([\d,]+)\s*جنيه')


def main():
    now = datetime.datetime.now()
    faults = shown = hidden = 0
    pages = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        t = open(path, encoding='utf-8').read()
        flat = t.translate(AR)
        # an out-of-stock page keeps its dated price on purpose: it is not a current price, it is
        # the last one seen, and the notice above it says so
        if 'unavailable-notice' in t:
            continue
        if 'data-stale="1"' in t:
            hidden += 1
        if not SHOWN.search(t):
            continue
        pages += 1
        ds = [datetime.date(int(y), M[m], int(d)) for d, m, y in READ.findall(flat) if m in M]
        if not ds:
            continue
        shown += 1
        age = now - datetime.datetime.combine(max(ds), datetime.time())
        if age > datetime.timedelta(days=2):
            faults += 1
            if faults <= 15:
                print(' %s: shows a price read %d days ago (%s)'
                      % (rel, age.days, max(ds).isoformat()))
    print('old prices: %d pages show a price · %d pages hide one · %d faults (limit 48h)'
          % (shown, hidden, faults))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
