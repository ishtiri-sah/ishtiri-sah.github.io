#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The structured data's price must be the price the page shows.

A page whose price box said 7,399 and whose Offer said 7,499 tells a search engine a number the
reader never sees. This copies the visible price into the Offer, and does nothing else.

    python3 build/sync-offer-price.py --apply
    python3 build/check-page-identity.py   # the gate (runs inside build/finish.py)
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv

import importlib.util
_spec = importlib.util.spec_from_file_location('price_source', os.path.join(ROOT, 'build', 'price-source.py'))
_ps = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_ps)
NEWEST = _ps.newest_by_page()
LD = re.compile(r'<script type="application/ld\+json">([\s\S]*?)</script>')


def strip_price(text):
    """A page that hides its price must not lend one to the search engine.

    main, 25 Dec: 11 charger pages stopped publishing a price («السعر بيتحدّث، شوفه على المتجر»)
    while the Offer still carried the old number with InStock. Google reads that as a price the
    reader never sees. The Offer loses the amount, and its availability follows the store's own
    last read instead of a word typed blind.
    """
    out = re.sub(r'\s*"price":\s*"?[\d.]+"?', '', text, count=1)
    out = re.sub(r'\s*"priceCurrency":\s*"[^"]*"', '', out, count=1)
    return out


def _walk_offers(node, fn):
    if isinstance(node, list):
        for x in node:
            _walk_offers(x, fn)
    elif isinstance(node, dict):
        off = node.get('offers')
        if isinstance(off, dict):
            fn(off)
        elif isinstance(off, list):
            for o in off:
                if isinstance(o, dict):
                    fn(o)


def strip_price_json(text):
    """Drop the Offer's amount. Returns (new_text, changed)."""
    changed = [False]

    def drop(o):
        for k in ('price', 'priceCurrency', 'priceSpecification'):
            if k in o:
                o.pop(k)
                changed[0] = True

    def fix(m):
        try:
            data = json.loads(m.group(1))
        except Exception:
            return m.group(0)
        _walk_offers(data, drop)
        return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False) + '</script>'

    return LD.sub(fix, text), changed[0]


def set_availability(text, value):
    def put(o):
        o['availability'] = 'https://schema.org/%s' % value

    def fix(m):
        try:
            data = json.loads(m.group(1))
        except Exception:
            return m.group(0)
        _walk_offers(data, put)
        return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False) + '</script>'

    return LD.sub(fix, text)


def main():
    changed = 0
    checked = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        t = open(path, encoding='utf-8').read()
        if 'class="pnum"' not in t:
            continue
        checked += 1
        m = re.search(r'class="pnum"[^>]*>\s*([\d,]+)', t)
        if not m:
            # the page shows no number: no number may be published on its behalf.
            # Done on the parsed object, not with a regex: dropping a key with a regex leaves
            # a trailing comma and the block stops being JSON at all (11 pages, 25 Dec).
            new, changed_here = strip_price_json(t)
            if changed_here:
                rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
                hit = NEWEST.get(rel)
                avail = str((hit or {}).get('available', '')).lower()
                if avail in ('in', 'in_stock', 'instock', 'available'):
                    new = set_availability(new, 'InStock')
                elif avail in ('out', 'out_of_stock', 'oos'):
                    new = set_availability(new, 'OutOfStock')
                if new != t:
                    changed += 1
                    if APPLY:
                        open(path, 'w', encoding='utf-8').write(new)
            continue
        want = m.group(1).replace(',', '')
        new, n = re.subn(r'"price":\s*"?[\d.]+"?', '"price": "%s"' % want, t, count=1)
        if n and new != t:
            changed += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
    print('offer price: %d of %d pages %s' % (changed, checked, 'synced' if APPLY else 'out of sync'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
