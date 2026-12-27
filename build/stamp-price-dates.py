#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page's update date can never be older than the price read it carries.

    python3 build/stamp-price-dates.py [--apply]
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
     'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
READ = re.compile(r'(?:مقروء|مقروءة)[^0-9٠-٩]{0,40}(\d{1,2})\s+(' + '|'.join(M) + r')\s+(\d{4})')
UPD = re.compile(r'آخر تحديث:?\s*(\d{1,2})\s+(' + '|'.join(M) + r')\s+(\d{4})')


def fmt(d):
    for name, num in M.items():
        if num == d[1]:
            return '%d %s %d' % (d[2], name, d[0])


def main():
    fixed = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '*.html'))) + \
            sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        t = open(path, encoding='utf-8').read()
        flat = t.translate(AR)
        r = [(int(a), M[b], int(c)) for a, b, c in READ.findall(flat)]
        u = [(int(a), M[b], int(c)) for a, b, c in UPD.findall(flat)]
        if not r or not u or max(u) >= max(r):
            continue
        new = fmt(max(r))
        t2 = re.sub(r'(آخر تحديث:?\s*)\d{1,2}\s+\S+\s+\d{4}', r'\g<1>' + new, t)
        if t2 != t:
            fixed += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(t2)
    print('%d pages had an update date older than their own price read%s'
          % (fixed, '' if APPLY else ' (dry run)'))


if __name__ == '__main__':
    main()
