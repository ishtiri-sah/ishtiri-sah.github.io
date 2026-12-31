#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A priced product page must carry a Product node. 220 of them lost it.

main, 29 Dec: Search Console said the a17 page's Merchant listing item was invalid, and the reason
was not a missing Offer field — the page had no Product node at all. A check of the tree found 220
priced pages in the same state. The gates never saw it because they only inspect the Product nodes
that exist; none of them asked whether a page that shows a price has one.

Only what the page itself proves goes in: the name from its own h1, the description from its own
meta, the price and the store link from its own price box, and the brand from its own slug. No
image, no shippingDetails, no hasMerchantReturnPolicy — those are the brand's or the shop's facts,
and inventing them is worse than the missing field.

    python3 build/restore-product-schema.py [--apply]
"""
import glob
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from importlib import import_module  # noqa: E402
from availability_truth import page_says_out_of_stock  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
H1 = re.compile(r'<h1[^>]*>(.*?)</h1>', re.S)
DESC = re.compile(r'<meta name="description" content="([^"]*)"')
PNUM = re.compile(r'<p class="pnum"[^>]*>\s*([\d,]+)\s*جنيه')
PBTN = re.compile(r'class="pbtn" href="(https?://[^"]+)"')
CANON = re.compile(r'<link rel="canonical" href="([^"]+)"')

BRANDS = {
    'samsung': 'Samsung', 'philips': 'Philips', 'anker': 'Anker', 'xiaomi': 'Xiaomi',
    'realme': 'Realme', 'oppo': 'Oppo', 'honor': 'Honor', 'tecno': 'Tecno', 'infinix': 'Infinix',
    'nokia': 'Nokia', 'apple': 'Apple', 'iphone': 'Apple', 'lg': 'LG', 'toshiba': 'Toshiba',
    'bosch': 'Bosch', 'beko': 'Beko', 'fresh': 'Fresh', 'unionaire': 'Unionaire', 'carrier': 'Carrier',
    'ariston': 'Ariston', 'midea': 'Midea', 'haier': 'Haier', 'hisense': 'Hisense', 'sharp': 'Sharp',
    'sony': 'Sony', 'jbl': 'JBL', 'logitech': 'Logitech', 'hp': 'HP', 'dell': 'Dell', 'lenovo': 'Lenovo',
    'asus': 'Asus', 'acer': 'Acer', 'huawei': 'Huawei', 'nivea': 'Nivea', 'dove': 'Dove',
    'loreal': "L'Oreal", 'l-oreal': "L'Oreal", 'garnier': 'Garnier', 'himalaya': 'Himalaya',
    'colgate': 'Colgate', 'chicco': 'Chicco', 'pampers': 'Pampers', 'ravpower': 'Ravpower',
    'oraimo': 'Oraimo', 'joyroom': 'Joyroom', 'remax': 'Remax', 'baseus': 'Baseus', 'ugreen': 'Ugreen',
}


def has_product(text):
    for b in LD.findall(text):
        try:
            o = json.loads(b)
        except Exception:
            continue
        if isinstance(o, dict) and o.get('@type') == 'Product':
            return True
    return False


def clean(t):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', t)).strip()


def product_name(text):
    m = H1.search(text)
    if not m:
        return ''
    n = clean(m.group(1))
    n = re.sub(r'^سعر\s+', '', n)
    n = re.sub(r'\s+في\s+مصر\s*$', '', n)
    return n.strip()


IMG = re.compile(r'<img[^>]+src="([^"]*img/[^"]+\.(?:jpe?g|png|webp))"', re.I)


def local_image(text, path=''):
    """The page's own product photo, if it has one: our file, not a brand's hotlink.

    Pages carry it either as an absolute path (/assets/img/products/..) or relative to the page
    (../../img/audio/x.jpg), so the relative form is resolved against the page's own folder.
    """
    m = IMG.search(text)
    if not m:
        return ''
    src = m.group(1)
    if src.startswith('http'):
        return src if 'ishtiri-sah.github.io' in src else ''
    if src.startswith('/'):
        return 'https://ishtiri-sah.github.io' + src
    depth = path.count(os.sep) - 0
    rel = os.path.relpath(os.path.join(ROOT, 'prices'), ROOT)
    ups = src.count('../')
    base = os.path.dirname(os.path.relpath(path, ROOT))
    target = os.path.normpath(os.path.join(base, src))
    return 'https://ishtiri-sah.github.io/' + target.replace(os.sep, '/')


def brand_for(path):
    slug = os.path.basename(path)[:-len('.html')].lower()
    for key, name in BRANDS.items():
        if slug.startswith(key + '-') or slug == key:
            return name
    return ''


def fill_existing(text, path=''):
    img = local_image(text, path)
    btn = PBTN.search(text)

    def fix(m):
        try:
            o = json.loads(m.group(1))
        except Exception:
            return m.group(0)
        if not isinstance(o, dict) or o.get('@type') != 'Product':
            return m.group(0)
        changed = False
        if img and not o.get('image'):
            o['image'] = img
            changed = True
        off = o.get('offers')
        if isinstance(off, list):
            off = off[0] if off else None
        if isinstance(off, dict) and btn and off.get('url') != btn.group(1):
            off['url'] = btn.group(1)
            changed = True
        if not changed:
            return m.group(0)
        return '<script type="application/ld+json">' + json.dumps(o, ensure_ascii=False) + '</script>'
    return LD.sub(fix, text)


def main():
    n = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        if path.endswith('index.html'):
            continue
        text = open(path, encoding='utf-8').read()
        if 'class="pbx"' not in text:
            continue
        if has_product(text):
            # a node that exists can still be wrong: no photo where the page shows one, or an
            # Offer pointing at our own page instead of the store button (29 Dec)
            fixed = fill_existing(text, path)
            if fixed != text:
                n += 1
                if APPLY:
                    open(path, 'w', encoding='utf-8').write(fixed)
            continue
        price = PNUM.search(text)
        name = product_name(text)
        if not name:
            continue
        desc = DESC.search(text)
        link = PBTN.search(text) or CANON.search(text)
        # one definition, one module: availability_truth decides what "not available" means.
        # The extra phrase is the page's own read-time note, which that module does not count.
        out_of_stock = (page_says_out_of_stock(text) or 'مش متوفر وقت القراءة' in text)
        product = {'@context': 'https://schema.org', '@type': 'Product', 'name': html.unescape(name)}
        if desc:
            product['description'] = html.unescape(desc.group(1)).strip()[:320]
        img = local_image(text, path)
        if img:
            product['image'] = img
        brand = brand_for(path)
        if brand:
            product['brand'] = {'@type': 'Brand', 'name': brand}
        # a page that shows no number gets no offer: the node names the product, and nothing in
        # it claims a price the page does not publish
        if price:
            offer = {'@type': 'Offer',
                     'price': price.group(1).replace(',', ''),
                     'priceCurrency': 'EGP',
                     'availability': ('https://schema.org/OutOfStock' if out_of_stock
                                      else 'https://schema.org/InStock')}
            if link:
                offer['url'] = link.group(1)
            product['offers'] = offer
        block = ('<script type="application/ld+json">' + json.dumps(product, ensure_ascii=False)
                 + '</script>')
        out = text.replace('</head>', block + '</head>', 1)
        n += 1
        if APPLY:
            open(path, 'w', encoding='utf-8').write(out)
    print('product schema %s: %d page(s)' % ('restored' if APPLY else 'would restore', n))
    return 0


if __name__ == '__main__':
    sys.exit(main())
