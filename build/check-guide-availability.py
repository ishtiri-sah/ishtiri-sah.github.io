#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a guide card for a product the store stopped selling carries the notice.

Main, 23 Dec: the read said out of stock, the gate was right, and c55 still offered the fridge.
The gate existed for prices/ pages and not for the cards inside a guide, which is the shape of
the whole site's problem — a gate that watches the artefact it was written for, not the page list.

So this one starts from the pages: every root page, every store URL it quotes, the newest read of
that URL. Out of stock and no box on the card is a fault, and a box on a product that is back on
sale is a fault too.

    python3 build/check-guide-availability.py
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from availability import out_of_stock  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOP = re.compile(r'https://(?:www\.)?(?:2b\.com\.eg|samsung\.com)/[^"\s<]+')
BOX = re.compile(r'<div class="unavail"[^>]*data-src="([^"]*)"')
SKIP = {'404.html', 'index.html', 'sitemap.html'}


def main():
    dead = out_of_stock()
    faults = []
    pages = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
        name = os.path.basename(path)
        if name in SKIP or name.startswith('prices-'):
            continue
        html = open(path, encoding='utf-8').read()
        want = {u for u in SHOP.findall(html) if u in dead}
        have = set(BOX.findall(html))
        if want or have:
            pages += 1
        for src in sorted(want - have):
            faults.append('%s: %s is out of stock at the store and the card does not say so'
                          % (name, src.rsplit('/', 1)[-1][:60]))
        for src in sorted(have - want):
            faults.append('%s: the card says «غير متوفر» but the newest read of %s is %s'
                          % (name, src.rsplit('/', 1)[-1][:60],
                             dead.get(src, {}).get('available') or 'not out of stock'))
    if faults:
        print('guide availability: %d fault(s) on %d page(s)' % (len(faults), pages))
        for f in faults[:12]:
            print('  ' + f)
        return 1
    print('guide availability: %d page(s) quote a product the store stopped selling, every one says so'
          % pages)
    return 0


if __name__ == '__main__':
    sys.exit(main())
