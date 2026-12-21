#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: no page claims it was read at a time that has not happened yet.

A price with a read time in the future destroys the credibility of every date on the site: the
reader cannot tell which numbers were actually looked at. The comparison is against the moment
the gate runs, so a page written with a wrong clock is caught before it is published.

    python3 build/check-future-reads.py
"""
import datetime, glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
     'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
READ = re.compile(r'مقروء\s*(\d{1,2})\s+(\S+)\s+(\d{4})\s*الساعة\s*(\d{1,2}):(\d{2})(?::\d{2})?\s*'
                  r'(صباحاً|صباحًا|صباحا|مساءً|مساء|مساءا)')
# the page's own update line carries a clock too, and a date moved to today keeps an old time
UPD = re.compile(r'آخر تحديث للصفحة:\s*(\d{1,2})\s+(\S+)\s+(\d{4})،\s*(\d{1,2}):(\d{2})(?::\d{2})?\s*'
                 r'(صباحاً|صباحًا|صباحا|مساءً|مساء|مساءا)')


def main():
    now = datetime.datetime.now()
    checked = 0
    reads = 0
    bad = []
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        if '/.git/' in path:
            continue
        checked += 1
        t = open(path, encoding='utf-8').read().translate(AR)
        for m in list(READ.finditer(t)) + list(UPD.finditer(t)):
            d, mon, y, h, mi, half = m.groups()
            if mon not in M:
                continue
            hour = int(h) % 12 + (12 if half.startswith('مساء') else 0)
            try:
                when = datetime.datetime(int(y), M[mon], int(d), hour, int(mi))
            except ValueError:
                continue
            reads += 1
            if when > now + datetime.timedelta(minutes=5):
                bad.append((os.path.relpath(path, ROOT).replace(os.sep, '/'),
                            when.strftime('%Y-%m-%d %H:%M')))
    for p, w in bad[:20]:
        print('%s: read time %s is in the future' % (p, w))
    print('future reads: %d pages checked · %d read times · %d in the future (now %s)'
          % (checked, reads, len(bad), now.strftime('%Y-%m-%d %H:%M')))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
