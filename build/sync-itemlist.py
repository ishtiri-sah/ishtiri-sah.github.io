#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The ItemList in a comparison page is a list of the products on that page, and nothing else.

Main, 23 Dec: c55's structured data named three products that are not on it, and the cards on the
page named three others. Across the site, 55 of the 79 comparison pages had an ItemList whose
names did not match their own cards — names left over from an earlier version of the page, and
brands that were plainly wrong (two Samsung phones filed under «realme» on c07).

The cards are the page. This pass reads them — the card heading is the name, the brand tile is
the brand — and rewrites the ItemList from them. It never invents a product, so a page whose cards
are right cannot be made wrong by it.

    python3 build/sync-itemlist.py [--apply]
"""
import glob
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
CARD = re.compile(r'<section class="model">.*?</section>', re.S)
H3 = re.compile(r'<h3>(.*?)</h3>', re.S)
TILE = re.compile(r'<div class="tile"[^>]*>(.*?)</div>', re.S)
LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
TAG = re.compile(r'<[^>]+>')


def text(fragment):
    return re.sub(r'\s+', ' ', html.unescape(TAG.sub(' ', fragment))).strip()


def cards(h):
    out = []
    for m in CARD.finditer(h):
        s = m.group(0)
        name = H3.search(s)
        brand = TILE.search(s)
        if not name:
            continue
        out.append({'name': text(name.group(1)),
                    'brand': text(brand.group(1)) if brand else ''})
    return out


def item_list(products):
    return {'@context': 'https://schema.org', '@type': 'ItemList',
            'itemListElement': [
                {'@type': 'ListItem', 'position': i + 1,
                 'item': {'@type': 'Product', 'name': p['name'],
                          'brand': {'@type': 'Brand', 'name': p['brand']}}}
                for i, p in enumerate(products)]}


def main():
    changed = pages = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
        rel = os.path.basename(path)
        h = open(path, encoding='utf-8').read()
        products = cards(h)
        if not products:
            continue
        pages += 1
        want = item_list(products)

        def fix(m):
            nonlocal changed
            try:
                obj = json.loads(m.group(1))
            except ValueError:
                return m.group(0)
            if not isinstance(obj, dict) or obj.get('@type') != 'ItemList':
                return m.group(0)
            if obj == want:
                return m.group(0)
            changed += 1
            return ('<script type="application/ld+json">'
                    + json.dumps(want, ensure_ascii=False) + '</script>')

        new = LD.sub(fix, h)
        if new != h and APPLY:
            open(path, 'w', encoding='utf-8').write(new)
    print('item lists: %d rewritten from the cards on %d comparison page(s)%s'
          % (changed, pages, '' if APPLY else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
