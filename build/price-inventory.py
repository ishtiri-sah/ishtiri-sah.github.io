#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every page that shows a price, with the newest day that price was read.

The price gate only judges pages a push touches, and it skips hubs and noindex
pages. This inventory skips nothing: it is the list the read rounds work from,
so a page the gate excludes can never quietly go stale.

    python3 build/price-inventory.py            # summary by day
    python3 build/price-inventory.py --list     # every page, oldest first
"""
import datetime, glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
     'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
READ = re.compile(r'(?:مقروء|مقروءة)[^0-9٠-٩]{0,40}(\d{1,2})\s+(' + '|'.join(M) + r')\s+(\d{4})')
PRICE = re.compile(r'[\d٠-٩][\d,٠-٩.]*\s*(?:ج\.م|جنيه)')
SKIP = {'404.html'}


def rows():
    out = []
    for path in sorted(glob.glob(os.path.join(ROOT, '*.html'))) + \
            sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel in SKIP:
            continue
        text = open(path, encoding='utf-8').read()
        flat = text.translate(AR)
        if not PRICE.search(flat):
            continue
        reads = [datetime.date(int(c), M[b], int(a)) for a, b, c in READ.findall(flat)]
        out.append({'page': rel, 'newest': max(reads) if reads else None,
                    'noindex': 'content="noindex' in text,
                    'prices': len(PRICE.findall(flat))})
    return out


def main():
    data = rows()
    today = datetime.date.today()
    stale = [r for r in data if not r['newest'] or (today - r['newest']).days > 7]
    if '--list' in sys.argv:
        for r in sorted(data, key=lambda r: (r['newest'] or datetime.date(1990, 1, 1))):
            flag = ' STALE' if r in stale else ''
            print('%s  %-4s %-4s %s' % (r['newest'] or 'none', 'noin' if r['noindex'] else '', flag, r['page']))
        return 0
    by_day = {}
    for r in data:
        by_day[r['newest']] = by_day.get(r['newest'], 0) + 1
    for d in sorted(by_day, key=lambda x: (x is None, x)):
        print('%s  %d page(s)' % (d or 'no read date', by_day[d]))
    print('\n%d pages show a price · %d stale (older than 7 days or undated)' % (len(data), len(stale)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
