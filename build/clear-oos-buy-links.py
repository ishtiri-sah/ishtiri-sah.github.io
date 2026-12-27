#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""An out-of-stock product keeps its dated price and loses its buy button.

Main's rule (22 Dec, after reversing the earlier one): the price stays because it is a fact with
a date, the page says «غير متوفر حاليًا» next to it, and the link that sends a reader to the shop
to buy is removed — there is nothing to buy. The Amazon alternative link stays: that is the way
out of the page, not a promise the product is for sale.

    python3 build/clear-oos-buy-links.py [--apply]
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
# the notice marker is the site's own statement that the product is not for sale right now, and
# it is more reliable than any wording: a page that carries it must not carry a buy button
OOS = ('غير متوفر حاليًا', 'غير متوفر حاليآ', 'مش متوفر حاليًا', '<!--unavailable-notice-->')
SHOP = re.compile(r'<a class="pbtn" href="https://(?:www\.)?(?:raneen|2b|samsung)\.com[^"]*"[^>]*>.*?</a>', re.S)


def main():
    changed = []
    for p in glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True):
        if p.endswith('index.html'):
            continue
        s = open(p, encoding='utf-8').read()
        if not any(w in s for w in OOS):
            continue
        new = SHOP.sub('', s, count=1)
        if new != s:
            changed.append(os.path.relpath(p, ROOT))
            if APPLY:
                open(p, 'w', encoding='utf-8').write(new)
    print('out-of-stock buy links: %d pages %s' % (len(changed), 'cleared' if APPLY else 'to clear'))
    for c in changed[:8]:
        print(' ', c)


if __name__ == '__main__':
    main()
