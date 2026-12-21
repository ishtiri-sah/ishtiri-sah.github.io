#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Which product pages are telling a price older than the limit, and by how much.

A price is only worth publishing while it is dated, and a date four days old is worse than no
price at all: the reader trusts it. This lists every product page whose newest read is older than
the limit (3 days by default), worst first, so the refresh has a worklist instead of a feeling.

    python3 build/stale-reads.py [--days 3] [--json]
"""
import datetime
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
     'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
READ = re.compile(r'مقروء\s*(\d{1,2})\s+(\S+)\s+(\d{4})')


def main():
    days = 3
    if '--days' in sys.argv:
        days = int(sys.argv[sys.argv.index('--days') + 1])
    today = datetime.date.today()
    stale = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.endswith('/index.html'):
            continue
        t = open(path, encoding='utf-8').read().translate(AR)
        ds = []
        for d, mon, y in READ.findall(t):
            if mon in M:
                ds.append(datetime.date(int(y), M[mon], int(d)))
        if not ds:
            continue
        newest = max(ds)
        age = (today - newest).days
        if age > days:
            stale.append(dict(page=rel, read=newest.isoformat(), days=age))
    stale.sort(key=lambda r: (-r['days'], r['page']))
    if '--json' in sys.argv:
        print(json.dumps(stale, ensure_ascii=False, indent=1))
    else:
        for r in stale[:40]:
            print('%2d days  %s  (%s)' % (r['days'], r['page'], r['read']))
    print('stale reads: %d product pages older than %d days (today %s)' % (len(stale), days, today))
    return 0


if __name__ == '__main__':
    sys.exit(main())
