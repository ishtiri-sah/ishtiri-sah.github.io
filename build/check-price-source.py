#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a price's source is a product page, never a search, category or index page.

Main, 23 Dec: a 2b search tile showed the Beko at 6,399 while its product page showed 4,519 —
the tile carries the struck-through old price. Anyone who reads a price off a listing writes a
wrong number in one stroke, so a read logged against a listing is a fault in the record itself.

    python3 build/check-price-source.py
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
LISTING = re.compile(r'/catalogsearch/|/s\?k=|/search\?|/category/|\?q=|/ar/[a-z0-9-]+\.html\?p=|/collections/')


def main():
    faults = []
    total = 0
    for line in open(LOG, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        src = (row.get('source') or '')
        if not src.startswith('http'):
            continue
        total += 1
        # a raneen product URL carries /category/<id>/ as its path suffix and is still a
        # product page: the product path is what decides
        if '/catalog/product/view/' in src:
            continue
        if LISTING.search(src):
            faults.append('%s %s: %s' % (row.get('page') or '?', row.get('price'), src[:90]))
    if faults:
        print('price sources: %d of %d reads came from a listing page' % (len(faults), total))
        for f in faults[:10]:
            print('  ' + f)
        return 1
    print('price sources: all %d reads name a product page' % total)
    return 0


if __name__ == '__main__':
    sys.exit(main())
