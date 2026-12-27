#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Structured data must say what the page says.

Three faults, each one a page telling Google something it does not tell the visitor:
  * availability disagrees with the visible state (a page showing «غير متوفر» offering InStock);
  * an Offer without price or priceCurrency (Google cannot read an offer with no amount);
  * the schema price differs from the price printed on the page.

    python3 build/check-jsonld.py
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
PRICE = re.compile(r'class="pnum">([\d,]+) جنيه')
from availability_truth import page_says_out_of_stock


def offers_of(obj):
    if isinstance(obj, list):
        for o in obj:
            yield from offers_of(o)
        return
    if not isinstance(obj, dict):
        return
    off = obj.get('offers')
    if isinstance(off, dict):
        yield off
    elif isinstance(off, list):
        for o in off:
            if isinstance(o, dict):
                yield o
    for v in obj.values():
        if isinstance(v, (dict, list)) and v is not off:
            yield from offers_of(v)


def check(path):
    h = open(path, encoding='utf-8').read()
    faults = []
    unavailable = page_says_out_of_stock(h)
    pm = PRICE.search(h)
    visible = int(pm.group(1).replace(',', '')) if pm else None
    blocks = LD.findall(h)
    if not blocks and 'http-equiv="refresh"' in h and 'noindex' in h:
        # A moved page is a redirect stub, not a product: no schema is correct for it, and it
        # must stay noindex so the redirect target is the page that gets indexed.
        return []
    if not blocks:
        # The gate starts from the list of product pages, not from the structured data that
        # happens to exist: a product page with no schema at all is the worst case, not a skip.
        return ['no structured data at all']
    for block in blocks:
        try:
            obj = json.loads(block)
        except Exception:
            continue
        for off in offers_of(obj):
            av = str(off.get('availability', ''))
            if unavailable and 'OutOfStock' not in av and 'Discontinued' not in av:
                faults.append('availability says %s but the page says غير متوفر' % (av.split('/')[-1] or 'nothing'))
            if not unavailable and 'OutOfStock' in av:
                faults.append('availability says OutOfStock but the page shows a price with no unavailable notice')
            # a delisted product has no price to give, and inventing one is worse than the
            # silence: Discontinued is the whole statement (main, 25 Dec)
            discontinued = 'Discontinued' in str(off.get('availability', ''))
            # a page that hides its price («السعر بيتحدّث، شوفه على المتجر») must not lend the
            # search engine a number the reader cannot see; no price is the honest Offer there
            # (main, 25 Dec — 11 charger pages published an old price with InStock)
            hidden = 'data-stale' in h or 'السعر مش منشور' in h
            if 'price' not in off and not discontinued and not hidden:
                faults.append('Offer has no price')
            if 'priceCurrency' not in off and not discontinued and not hidden:
                faults.append('Offer has no priceCurrency')
            sp = off.get('price')
            if sp is not None and visible is not None:
                try:
                    if float(sp) != float(visible):
                        faults.append('schema price %s, the page shows %s' % (sp, visible))
                except Exception:
                    pass
    return faults


def main():
    bad = 0
    pages = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        if path.endswith('index.html'):
            continue
        pages += 1
        f = check(path)
        if f:
            bad += 1
            print(os.path.relpath(path, ROOT) + ': ' + '; '.join(f))
    print('json-ld: %d page(s) checked, %d with faults' % (pages, bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
