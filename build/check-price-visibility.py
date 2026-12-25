#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A price in the structured data has to be a price the visitor can see.

main, 23 Dec: seventeen samsung pages printed a price and, one line under it, «السعر مش
منشور دلوقتي»; the freezer printed no price at all while its schema carried 49,999 and
InStock. A number published to Google that the reader cannot see breaks the structured-data
policy, and a page that says both things at once is wrong whichever half you believe.

Two faults:
  1. an Offer price in JSON-LD that does not appear as a price on the page;
  2. a page that shows a price and also says the price is not published.

    python3 build/check-price-visibility.py
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
LD = re.compile(r'<script type="application/ld\+json">([\s\S]*?)</script>')
NOTPUB = re.compile(r'السعر مش منشور|السعر غير منشور|السعر مش معروض')
PNUM = re.compile(r'<p class="pnum">([\s\S]*?)</p>')
NUMS = re.compile(r'\d[\d,\.]*')


def offer_prices(text):
    out = []
    for block in LD.findall(text):
        try:
            data = json.loads(block)
        except Exception:
            continue
        for node in (data if isinstance(data, list) else [data]):
            if not isinstance(node, dict):
                continue
            off = node.get('offers')
            for o in (off if isinstance(off, list) else [off] if off else []):
                if isinstance(o, dict) and o.get('price'):
                    out.append(str(o['price']))
    return out


def main():
    faults = []
    pages = 0
    for path in glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        text = open(path, encoding='utf-8').read().translate(AR)
        pages += 1
        body = LD.sub(' ', text)
        shown = PNUM.findall(body)
        shown_nums = set()
        for cell in shown:
            shown_nums |= {n.replace(',', '').rstrip('.') for n in NUMS.findall(cell)}
        # a price is also "shown" when it is written in the page text next to the currency,
        # which is how the model pages print it (no price block, a sentence instead)
        for n in re.findall(r'([\d٠-٩][\d,٠-٩.]*)\s*(?:جنيه|ج\.م)', body):
            shown_nums.add(n.replace(',', '').rstrip('.'))
        box = re.search(r'<div class="pbx"[^>]*>([\s\S]*?)</div>', body)
        box_nums = set()
        if box:
            box_nums = {n.replace(',', '').rstrip('.') for n in
                        re.findall(r'([\d][\d,\.]*)\s*(?:جنيه|ج\.م)', box.group(1))}
        if box and box_nums and NOTPUB.search(box.group(1)):
            faults.append('%s: the price block shows a price and says «السعر مش منشور»' % rel)
        # main, 25 Dec: 11 charger pages stopped publishing a price and the Offer kept the old
        # number with InStock. A price anywhere else on the page (a history row, a «آخر سعر
        # مقروء» sentence) is not a price the reader can see, so it does not count as shown.
        stale_box = bool(box) and ('data-stale' in box.group(0) or NOTPUB.search(box.group(1)))
        if stale_box:
            for price in offer_prices(text):
                faults.append('%s: the price box says the price is not published, the Offer still '
                              'carries %s' % (rel, price))
        for price in offer_prices(text):
            key = price.replace(',', '').rstrip('.')
            if key not in shown_nums:
                faults.append('%s: schema price %s is not a price the page shows' % (rel, price))
    if faults:
        print('\n'.join(faults[:20]))
        print('price visibility: %d page(s) checked, %d fault(s)' % (pages, len(faults)))
        return 1
    print('price visibility: %d page(s) checked, every schema price is on the page and no page '
          'denies its own price' % pages)
    return 0


if __name__ == '__main__':
    sys.exit(main())
