#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The shop link on a product page must open that product, not a lookalike.

A page can end up carrying another product's link: the Gigabyte external SSD opened a Crucial X9,
and the daily reader then wrote the Crucial price onto the Gigabyte page every morning. Brand
names are the cheapest identity proof we have: if the shop URL names a brand the page itself never
mentions, the link is opening a different product.

    python3 build/check-buy-link-model.py
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINK = re.compile(r'href="(https://(?:2b\.com\.eg|www\.raneen\.com)/[^"]+)"')
TITLE = re.compile(r'<title>([^<]*)</title>')
# product brands only: a chip inside a laptop model is not the product's brand
BRANDS = ('samsung apple iphone xiaomi redmi anker lg toshiba fresh ariston zanussi crucial '
          'kingston sandisk seagate lenovo dell asus acer huawei oppo realme infinix tecno nokia '
          'honor sony jbl oraimo midea haier sharp beko bosch philips braun kenwood mienta '
          'tornado unionaire olympic casio logitech canon epson brother tp-link d-link gigabyte '
          'msi viewsonic benq hisense elba whirlpool indesit tcl nikon fujifilm beats').split()


def main():
    faults = checked = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        if path.endswith('index.html'):
            continue
        t = open(path, encoding='utf-8').read()
        # a delisted page links its alternative on purpose: that link is not the buy link
        if 'المنتج اتشال من المتجر' in t or 'data-delisted' in t:
            continue
        m = LINK.search(t)
        tm = TITLE.search(t)
        if not m or not tm:
            continue
        title = tm.group(1).lower()
        raw = m.group(1).split('?')[0].rstrip('/').split('/')[-1].replace('.html', '').lower()
        if re.match(r'^(?:el)?\d{7,}', raw):
            continue
        checked += 1
        for b in BRANDS:
            if b in raw and b not in title and b not in path.lower():
                faults += 1
                print('  %s: page never mentions %s, the link opens %s'
                      % (os.path.relpath(path, ROOT), b, raw[:52]))
                break
    print('buy link model: %d pages checked · %d wrong' % (checked, faults))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
