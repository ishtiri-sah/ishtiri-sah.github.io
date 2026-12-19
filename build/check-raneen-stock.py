#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Is a Raneen product actually out of stock? Read the field, not the words.

Raneen's product page keeps «غير متوفر» in the DOM inside a hidden element
(`x-show="!isAvailable" x-cloak`), so any text search finds "out of stock" on a product that is
in stock — that is how five available products were marked unavailable on 19 Dec. The state is
in two machine fields, and both must agree with our own price before it counts:

  * `isAvailable: "1"` in the product component, and
  * the JSON-LD offer whose `price` equals the price on our page, and its `availability`.

No matching offer, or a price that differs, means «مش مقروء» — and an unread product gets no
notice at all.

    python3 build/check-raneen-stock.py            # every page in unavailable-now.json
"""
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}


def our_price(page):
    t = open(page, encoding='utf-8', errors='replace').read()
    m = re.search(r'class="pnum"[^>]*>\s*([\d,]+)', t.translate(AR))
    url = re.search(r'<a class="pbtn"[^>]*href="(https?://[^"]+)"', t)
    return (int(m.group(1).replace(',', '')) if m else None, url.group(1) if url else None)


def offers(html):
    out = []
    for block in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S):
        try:
            data = json.loads(block)
        except Exception:
            continue
        stack = [data]
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                if node.get('@type') == 'Offer' or 'availability' in node:
                    out.append(node)
                stack.extend(node.values())
            elif isinstance(node, list):
                stack.extend(node)
    return out


def verdict(page):
    price, url = our_price(page)
    if not url:
        return 'مش مقروء', 'مفيش لينك متجر على الصفحة'
    try:
        html = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25).read().decode('utf-8', 'replace')
    except Exception as exc:
        return 'مش مقروء', 'الصفحة مااتفتحتش (%s)' % str(exc)[:40]
    is_avail = re.search(r'isAvailable:\s*"?(\d)"?', html)
    off = offers(html)
    match = None
    for o in off:
        p = o.get('price') or (o.get('priceSpecification') or {}).get('price')
        try:
            p = int(float(str(p).replace(',', '')))
        except Exception:
            continue
        if price and p == price:
            match = o
            break
    if not match:
        return 'مش مقروء', 'مفيش offer بسعر مطابق (%s)' % (price or '؟')
    avail = str(match.get('availability', ''))
    if 'OutOfStock' in avail:
        return 'ناقص', 'availability=OutOfStock وسعر مطابق'
    if 'InStock' in avail:
        if is_avail and is_avail.group(1) == '0':
            return 'ناقص', 'InStock في الـschema بس isAvailable=0'
        return 'متوفر', 'availability=InStock وسعر مطابق'
    return 'مش مقروء', 'availability=%s' % avail[:40]


def main():
    data = json.load(open(os.path.join(ROOT, 'build', 'data', 'unavailable-now.json'), encoding='utf-8'))
    counts = {'متوفر': 0, 'ناقص': 0, 'مش مقروء': 0}
    for slug in sorted(data):
        page = os.path.join(ROOT, 'prices', slug + '.html')
        if not os.path.exists(page):
            print('%-58s %s' % (slug, 'الصفحة مش موجودة'))
            continue
        state, why = verdict(page)
        counts[state] += 1
        print('%-58s %-9s %s' % (slug[:58], state, why))
    print('raneen stock: %d متوفر · %d ناقص · %d مش مقروء' % (counts['متوفر'], counts['ناقص'], counts['مش مقروء']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
