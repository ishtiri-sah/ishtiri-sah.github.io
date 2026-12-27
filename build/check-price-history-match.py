#!/usr/bin/env python3
"""Gate: the history block on a page must agree with the price on that page.

Main, 22 Dec: the iphone page showed 63,299 in the price box and, three lines lower,
"آخر قراية: 3,516 جنيه" and "نزل من 63,299 لـ3,516". The number the visitor reads first and the
number the page says it read last were two different prices. A page that contradicts itself about
its own price is worse than a wrong price, because it teaches the visitor the whole method is
guesswork.

So: the newest reading in the block must equal the price in the box. No exceptions.
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRICE = re.compile(r'class="pnum"(?![^>]*data-stale)[^>]*>\s*([\d,]+)\s*جنيه')
LAST = re.compile(r'آخر قراية:\s*<b>([\d,]+) جنيه</b>')


def main():
    checked, faults = 0, []
    for p in glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True):
        if p.endswith('index.html'):
            continue
        html = open(p, encoding='utf-8').read()
        m = PRICE.search(html)
        if not m:
            continue
        last = LAST.search(html)
        if not last:
            continue
        checked += 1
        price = int(m.group(1).replace(',', ''))
        shown = int(last.group(1).replace(',', ''))
        if price != shown:
            faults.append('%s: price box says %s, history says last read %s'
                          % (os.path.relpath(p, ROOT), m.group(1), last.group(1)))
    if faults:
        print('price vs history: %d fault(s) in %d page(s)' % (len(faults), checked))
        for f in faults[:20]:
            print('  ' + f)
        return 1
    print('price vs history: %d page(s) carry both, every last-read equals the price shown' % checked)
    return 0


if __name__ == '__main__':
    sys.exit(main())
