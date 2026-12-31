#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every Offer that carries a price must also say whether the thing is in stock.

A page said «غير متوفر حاليًا» in the body while its structured data carried
`"price": "13499"` and no `availability` field at all, so a search engine read a live
offer at that price. The page and its structured data have to agree.

    python3 build/offer-availability.py --apply
    python3 build/check-availability.py          # the gate (runs inside build/finish.py)
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
OFFER = re.compile(r'"@type"\s*:\s*"Offer".{0,600}?\}', re.S)
AVAIL = re.compile(r'"availability"\s*:\s*"https://schema\.org/[A-Za-z]+"')
from availability_truth import page_says_out_of_stock


def fix(text):
    out_of_stock = page_says_out_of_stock(text)
    want = ('"availability": "https://schema.org/OutOfStock", '
            if out_of_stock else '"availability": "https://schema.org/InStock", ')

    def one(m):
        block = m.group(0)
        if '"price"' not in block:
            return block
        if '"availability"' in block:
            # a later writer rebuilds the Offer from the price record and puts InStock back on a
            # page that says the shop stopped selling it. The page wins: the reader reads the page.
            if out_of_stock:
                return AVAIL.sub('"availability": "https://schema.org/OutOfStock"', block)
            return block
        return block.replace('"price"', want + '"price"', 1)

    return OFFER.sub(one, text)


def main():
    changed = 0
    seen = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        if '/.git/' in path or os.path.basename(path) == '404.html':
            continue
        text = open(path, encoding='utf-8').read()
        seen += 1
        new = fix(text)
        if new != text:
            changed += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
    print('offer availability: %d pages %s, %d checked'
          % (changed, 'written' if APPLY else 'need a fix', seen))
    return 0


if __name__ == '__main__':
    sys.exit(main())
