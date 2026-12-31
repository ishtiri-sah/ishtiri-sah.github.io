#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A struck price must be the one the same browser read saw — a discount nobody read is a lie.

main, 31 Dec: c92 said «كان 9,999» on a product whose real old price is 5,999, so the page
promised a 44% discount on a product with no discount at all. The cause is the same one that
makes a fetched price wrong on 2B: the first price in the block is the struck one, and a reader
that takes `.price` grabs it.

The evidence lives in build/data/struck-prices.json, one entry per (page, price) written by the
browser re-read. This gate compares what a page prints with what that read saw:

  - a struck price that disagrees with its entry is a fault;
  - a page whose price has no entry is counted and listed: nobody has read its old price in a
    browser, so the number on the page is unconfirmed, and it is a queue, not a wall.

    python3 build/check-struck-provenance.py
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'build', 'data', 'struck-prices.json')
WAS = re.compile(r'<span class="was">([\d,]+) ج\.م</span>')
PRICELINE = re.compile(r'<div class="priceline">\s*<b>([\d,]+) ج\.م</b>\s*<span class="was">([\d,]+)')


def main():
    if not os.path.exists(DATA):
        print('struck prices: no browser re-read recorded yet · 0 fault(s)')
        return 0
    known = json.load(open(DATA, encoding='utf-8'))
    by_page = {}
    for e in known.values():
        by_page.setdefault(e['page'], {})[int(e['price'])] = int(e['was'])
    faults, checked, queue = [], 0, []
    for p in sorted(glob.glob(os.path.join(ROOT, '*.html'))
                    + glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        text = open(p, encoding='utf-8').read()
        for m in PRICELINE.finditer(text):
            price = int(m.group(1).replace(',', ''))
            was = int(m.group(2).replace(',', ''))
            checked += 1
            seen = by_page.get(rel, {}).get(price)
            if seen is None:
                queue.append('%s: price %s shows «كان %s» with no browser read of that old price'
                             % (rel, m.group(1), m.group(2)))
            elif seen != was:
                faults.append('%s: shows «كان %s» at %s but the browser read saw %s'
                              % (rel, m.group(2), m.group(1), '{:,}'.format(seen)))
    for f in faults[:15]:
        print('FAULT ' + f)
    print('struck prices: %d struck price(s) checked · %d fault(s) · %d with no browser read (queue)'
          % (checked, len(faults), len(queue)))
    for q in queue[:8]:
        print('  ' + q)
    if checked == 0:
        print('FAULT struck prices: no struck price was read, so this run proves nothing')
        return 1
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
