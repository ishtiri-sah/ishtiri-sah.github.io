#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a product page with no live price carries the current-alternative block.

The rule (21 Dec): a page with no price stays live, never a 404, and shows two or three
products in the same category with a price and its read date. A page with no price and no
alternative is out of the sitemap, so it must not sit there bare.

    python3 build/check-no-price.py
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PNUM = re.compile(r'class="pnum"[^>]*>\s*([^<]*)')
MARK = '<!--alt-current-->'


def main():
    checked = 0
    empty = 0
    bad = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        if os.path.basename(path) == 'index.html':
            continue
        t = open(path, encoding='utf-8').read()
        if 'class="pnum"' not in t:
            continue
        # a price hidden for being older than 48h is a temporary state, not a page without a price
        if 'data-stale="1"' in t:
            continue
        checked += 1
        m = PNUM.search(t)
        if m and re.search(r'\d', m.group(1)):
            continue
        empty += 1
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if MARK not in t:
            bad.append(rel)
        elif rel in open(os.path.join(ROOT, 'sitemap.xml'), encoding='utf-8').read() and MARK not in t:
            bad.append(rel + ' (in the sitemap with no alternative)')
    for b in bad:
        print('%s: no price and no current-alternative block' % b)
    print('no-price pages: %d checked · %d without a price · %d missing the alternative block'
          % (checked, empty, len(bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
