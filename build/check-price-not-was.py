#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: the price a page shows is the price the buyer pays, not the one it was cut from.

main, 31 Dec: a reader recorded 2b's struck-through price as the price on three pages — fresh
7,299 instead of 5,499, arzum 1,499 instead of 1,099, bosch 11,699 instead of 9,499. The number a
buyer pays was on the same page, next to it, and the record took the wrong one. Nobody would notice
from the page alone: both numbers are real, both are 2b's, and the difference is the whole point of
a discount.

So two checks:
  * a page whose shown price equals its own struck-through price is a fault — the discount line is
    then a claim that the price did not move, which is not what the store says;
  * a page showing more than the newest recorded read for the same day is listed for review: the
    store can raise a price, so it is not a fault, but a jump up is what the wrong number looks
    like, and a person should see it.

    python3 build/check-price-not-was.py
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
PNUM = re.compile(r'class="pnum"[^>]*>\s*([\d,٠-٩]+)')
POLD = re.compile(r'<span class="pold">(?:<s>)?\s*قبل الخصم\s*([\d,٠-٩]+)\s*جنيه')


def money(s):
    return int(s.translate(AR).replace(',', '').replace('\u066c', ''))


def main():
    checked = faults = 0
    review = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        if path.endswith('index.html'):
            continue
        text = open(path, encoding='utf-8', errors='replace').read()
        num = PNUM.search(text)
        if not num:
            continue
        checked += 1
        price = money(num.group(1))
        old = POLD.search(text)
        if old and money(old.group(1)) == price:
            faults += 1
            print('FAULT %s: shows %s جنيه and calls the same number its struck-through price'
                  % (os.path.relpath(path, ROOT).replace(os.sep, '/'), '{:,}'.format(price)))

    # the record can carry the same mistake even where the page has no struck line
    log = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
    recs = []
    if os.path.exists(log):
        for line in open(log, encoding='utf-8'):
            line = line.strip()
            if not line:
                continue
            try:
                recs.append(json.loads(line))
            except ValueError:
                pass
    rec_faults = 0
    for r in recs:
        was, price = r.get('was'), r.get('price')
        if isinstance(was, (int, float)) and isinstance(price, (int, float)) and was == price:
            rec_faults += 1
            print('FAULT record %s: read at %s has price %s and was %s'
                  % (r.get('page'), r.get('read_at'), price, was))
    # a page above the newest read of the same day is the shape of the mistake, so it is listed
    newest = {}
    for r in recs:
        page, price = r.get('page'), r.get('price')
        if not page or price is None:
            continue
        day = (r.get('read_at') or '')[:10]
        prev = newest.get(page)
        if prev is None or day >= prev[0]:
            newest[page] = (day, price)
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        if path.endswith('index.html'):
            continue
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        text = open(path, encoding='utf-8', errors='replace').read()
        num = PNUM.search(text)
        if not num:
            continue
        price = money(num.group(1))
        entry = newest.get(rel)
        if entry and entry[1] and price > entry[1]:
            review.append('%s: page shows %s, the newest read on %s says %s'
                          % (rel, '{:,}'.format(price), entry[0],
                             '{:,}'.format(int(entry[1]))))

    for r in review[:15]:
        print('REVIEW ' + r)
    print('price not was: %d page(s) checked · %d page(s) show their struck price · '
          '%d record row(s) with was == price · %d page(s) above the day\'s newest read'
          % (checked, faults, rec_faults, len(review)))
    if checked == 0:
        print('FAULT price not was: no priced page was read, so this run proves nothing')
        return 1
    return 1 if (faults or rec_faults) else 0


if __name__ == '__main__':
    sys.exit(main())
