#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page may not show a price for a product it says is unavailable.

main, 28 Dec, on c21: «لو الكارت مفيهوش سعر، يبقى سطر التوصية وسطر المواصفات والملخّص لازم
يكونوا فاضيين أو يقولوا غير متاح. أي رقم بيفضل = فشل البوابة.»
The shapes come from unavailable_prices.py, which the writer uses too.

    python3 build/check-price-summary.py
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unavailable_prices as U  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def faults(path):
    t = open(path, encoding='utf-8').read()
    cards = U.cards_of(t)
    gone = [c for c in cards if c['price'] is None and U.UNAVAIL.search(c['body'])]
    if not gone or len(cards) < 2:
        return []
    name = os.path.basename(path)
    out = []
    live = len(cards) - len(gone)

    for c in gone:
        # 1. nothing inside the card itself carries a price
        for m in U.MONEY.finditer(c['body']):
            out.append('%s: «%s» card holds %s' % (name, c['name'][:26], m.group(0)))
        # 2. the pick list may name the model, never with a number
        for li in re.findall(r'<li>(.*?)</li>', t, re.S):
            if c['model'] and c['model'] in li and U.MONEY.search(li):
                out.append('%s: pick line for «%s» holds %s'
                           % (name, c['name'][:26], U.MONEY.search(li).group(0)))
        # 3. the catch-all: the model named within 60 characters of a price
        if c['model']:
            for m in re.finditer(re.escape(c['model']), t):
                tail = t[m.end():m.end() + 60]
                mm = U.MONEY.search(tail)
                if mm and mm.start() < 60:
                    out.append('%s: «%s» named beside %s' % (name, c['model'], mm.group(0)))
                    break

    # 4. the specs price row carries one number per available card, no more
    m, cells = U.price_row_cells(t)
    if m:
        nums = [x for x in cells if U.MONEY.search(x)]
        if len(nums) != live:
            out.append('%s: specs price row has %d number(s) for %d available card(s)'
                       % (name, len(nums), live))

    # 5. the summary enumeration lists one price per available card
    for sm in U.SUM.finditer(t):
        got = len(re.findall(r'[\d٠-٩][\d,٠-٩]*', sm.group(2)))
        if got != live:
            out.append('%s: summary lists %d price(s) for %d available card(s)' % (name, got, live))
    return out


def main():
    bad = []
    pages = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'c*.html'))):
        f = faults(path)
        if f:
            pages += 1
            bad += f
    for b in bad[:25]:
        print(b)
    print('%d price(s) left on a page for a product it calls unavailable, on %d page(s)'
          % (len(bad), pages))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
