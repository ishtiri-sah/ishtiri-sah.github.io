#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The struck price must be the one the same browser read saw, not whatever sat in the markup.

main, 31 Dec: eleven guide pages carried a «قبل الخصم» the store never asked for — c92 said
«كان 9,999» on a product whose real old price is 5,999, so the page promised a 44% discount on a
product that has none. The wrong number is always the same shape: the first price in the block is
the struck one, and a reader that takes `.price` grabbed it.

Input is the browser re-read file, one row per product:

    {"page": "c49.html", "recorded": 1499, "seen_was": 2099, ...}

A row whose `seen_was` is missing or not a positive number is skipped: no read, no number.

    python3 build/fix-struck-prices.py --file reads.json [--apply]
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
PRICELINE = re.compile(
    r'(<div class="priceline">\s*<b>)([\d,]+)( ج\.م</b>\s*<span class="was">)([\d,]+)'
    r'( ج\.م</span>)(\s*<span class="disc-ar">)(خصم \d+%)', re.S)


def arg(name):
    for i, a in enumerate(sys.argv):
        if a == name and i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return None


def egp(n):
    if isinstance(n, str):
        n = n.replace(',', '').strip()
    return '{:,}'.format(int(n))


def main():
    path = arg('--file')
    if not path:
        print('need --file reads.json')
        return 2
    rows = json.load(open(path, encoding='utf-8'))
    if isinstance(rows, dict):
        rows = rows.get('rows') or rows.get('changed') or []
    fixed, skipped, missing = 0, 0, []
    for r in rows:
        page = r.get('page')
        was = r.get('seen_was')
        price = r.get('seen') or r.get('recorded')
        if not page or not isinstance(was, (int, float)) or was <= 0:
            skipped += 1
            continue
        p = os.path.join(ROOT, page)
        if not os.path.exists(p):
            missing.append(page)
            continue
        s = open(p, encoding='utf-8').read()
        hit = {'n': 0}

        def one(m):
            # only the priceline that belongs to this product: the one whose price is the price
            # this read saw. Another product on the same page keeps its own struck price.
            if egp(m.group(2)) != egp(price):
                return m.group(0)
            hit['n'] += 1
            pct = round((was - price) * 100.0 / was)
            return (m.group(1) + m.group(2) + m.group(3) + egp(was) + m.group(5)
                    + m.group(6) + 'خصم %d%%' % pct)

        new = PRICELINE.sub(one, s)
        if not hit['n']:
            missing.append('%s (no priceline at %s)' % (page, egp(price)))
            continue
        if new != s:
            fixed += 1
            if APPLY:
                open(p, 'w', encoding='utf-8').write(new)
    print('struck prices: %d page(s) %s · %d row(s) with no struck price to write · %d unmatched'
          % (fixed, 'fixed' if APPLY else 'to fix', skipped, len(missing)))
    for m in missing[:10]:
        print('  unmatched: ' + m)
    return 0


if __name__ == '__main__':
    sys.exit(main())
