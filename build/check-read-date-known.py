#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a price on a page has a date, and that date is a reading that exists.

main, 31 Dec: 117 pages carried a read date older than their own newest read — the site was showing
prices whose age nobody could state. A price without a known read date is a price without a source,
so this gate fails on:

  * a page that shows a price and prints no read date at all;
  * a page whose read date matches no row in build/data/price-history.jsonl for that page (a date
    nobody can trace to a reading);
  * a page whose newest read today is not the date it prints — a page written without today's read.

    python3 build/check-read-date-known.py
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر',
     'أكتوبر', 'نوفمبر', 'ديسمبر']
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
PNUM = re.compile(r'class="pnum"[^>]*>\s*[\d,٠-٩]')
READ = re.compile(r'مقروء\s*(\d{1,2})\s+(\S+)\s+(\d{4})')


def main():
    log = {}
    path = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        p = r.get('page')
        if p:
            log.setdefault(p, []).append(r)

    checked = faults = 0
    for page in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        if page.endswith('index.html'):
            continue
        rel = os.path.relpath(page, ROOT).replace(os.sep, '/')
        text = open(page, encoding='utf-8', errors='replace').read()
        if not PNUM.search(text):
            continue
        checked += 1
        m = READ.search(text.translate(AR))
        if not m:
            faults += 1
            print('FAULT %s: shows a price and prints no read date' % rel)
            continue
        day, month, year = int(m.group(1)), m.group(2), m.group(3)
        if month not in M:
            faults += 1
            print('FAULT %s: read date «%s» is not a month' % (rel, m.group(0)))
            continue
        stamp = '%s-%02d-%02d' % (year, M.index(month) + 1, day)
        rows = log.get(rel, [])
        if not any((r.get('read_at') or '')[:10] == stamp for r in rows):
            faults += 1
            print('FAULT %s: prints %s, and no reading in the log has that date' % (rel, stamp))
            continue
        newest = max((r.get('read_at') or '')[:10] for r in rows)
        if newest > stamp:
            faults += 1
            print('FAULT %s: prints %s, its newest read is %s' % (rel, stamp, newest))

    print('read date known: %d priced page(s) · %d fault(s)' % (checked, faults))
    if checked == 0:
        print('FAULT read date known: no priced page was read, so this run proves nothing')
        return 1
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
