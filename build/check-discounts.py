#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A «قبل الخصم» line is the store's number, quoted: it must beat the price and its percentage must be arithmetic.

The percentage is never copied from the store; it is computed from the two prices. A line whose
percentage does not match its own two numbers is a lie on the page, and a line where the old price
is not above the price is not a discount at all.

    python3 build/check-discounts.py
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PNUM = re.compile(r'class="pnum">\s*([\d,]+)\s*جنيه')
# both shapes on the site: «(خصم 13%)» inside the source line, and «</s> · خصم 29%» in the old block
WAS = re.compile(r'قبل الخصم\s*([\d,]+)\s*جنيه\s*(?:\(خصم\s*(\d+)%\)|</s>\s*·\s*خصم\s*(\d+)%)')


def main():
    pages = lines = 0
    faults = []
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        if '/.git/' in path:
            continue
        t = open(path, encoding='utf-8').read()
        if 'قبل الخصم' not in t:
            continue
        pages += 1
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        p = PNUM.search(t)
        if not p:
            continue
        price = int(p.group(1).replace(',', ''))
        for w in WAS.finditer(t):
            lines += 1
            was = int(w.group(1).replace(',', ''))
            said = int(w.group(2) or w.group(3))
            if was <= price:
                faults.append('%s: قبل الخصم %s is not above the price %s'
                              % (rel, '{:,}'.format(was), '{:,}'.format(price)))
                continue
            want = int(round((was - price) * 100.0 / was))
            if said != want:
                faults.append('%s: says خصم %d%% but %s→%s is %d%%'
                              % (rel, said, '{:,}'.format(was), '{:,}'.format(price), want))
    for f in faults[:20]:
        print(' ', f)
    print('discounts: %d pages with a قبل الخصم line · %d lines · %d faults' % (pages, lines, len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
