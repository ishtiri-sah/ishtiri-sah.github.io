#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""No price without the day it was read, and no read older than a week.

Faults (not warnings):
  1. a page that shows a price but never says when it was read;
  2. a page whose newest price read is more than seven days old.

    python3 build/check-prices.py
"""
import datetime, glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
     'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
READ = re.compile(r'(?:مقروء|مقروءة)[^0-9٠-٩]{0,40}(\d{1,2})\s+(' + '|'.join(M) + r')\s+(\d{4})')
PRICE = re.compile(r'[\d٠-٩][\d,٠-٩.]*\s*(?:ج\.م|جنيه)')
HUB = re.compile(r'^(index|all|sitemap)\.html$')


def main():
    faults, today = [], datetime.date.today()
    for path in sorted(glob.glob(os.path.join(ROOT, '*.html'))) + \
            sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel == '404.html':
            continue
        flat = open(path, encoding='utf-8').read().translate(AR)
        reads = [datetime.date(int(c), M[b], int(a)) for a, b, c in READ.findall(flat)]
        if not PRICE.search(flat):
            continue
        hub = 'class="sub readline"' in flat or re.search(r'(^|/)index\.html$', rel) or \
            rel in ('prices/all.html', 'sitemap.html')
        stated = re.search(r'أقدم قراية:\s*<b>(\d{1,2})\s+(\S+)\s+(\d{4})</b>', flat)
        if stated and stated.group(2) in M:
            claim = datetime.date(int(stated.group(3)), M[stated.group(2)], int(stated.group(1)))
            listed = []
            for row in re.findall(r'<tr>(.*?)</tr>', flat, re.S):
                row_txt = re.sub(r'<[^>]+>', ' ', row)
                for a, b, c in READ.findall(row_txt):
                    listed.append(datetime.date(int(c), M[b], int(a)))
            if listed and claim != min(listed):
                faults.append('%s: says the oldest read is %s but its products start at %s'
                              % (rel, claim.isoformat(), min(listed).isoformat()))
        if not reads:
            faults.append('%s: shows a price with no read date' % rel)
        elif hub:
            continue
        elif (today - max(reads)).days > 7:
            faults.append('%s: newest price read is %s — older than 7 days'
                          % (rel, max(reads).isoformat()))
    for f in faults:
        print(f)
    print('\n%d price faults' % len(faults))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
