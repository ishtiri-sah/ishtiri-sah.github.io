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
    python3 build/check-raneen-stock.py --urls links.txt --out build/data/raneen-stock.json

`--urls FILE` reads one merchant URL per line (an optional `label|url` also works) and checks
those products directly, for products that have no page on our site yet. The JSON it writes is
one object per URL:

    {"url", "label", "state": "متوفر" | "ناقص" | "مش مقروء", "why",
     "price", "currency", "read_at", "sizes": [{"label", "available", "price"}]}

HOW IT RUNS: plain HTTPS GET, no browser and no lease. A desktop User-Agent is the only header,
and that is what gets past the Varnish layer that answers 405 to the cloud browser. It needs a
machine with outbound internet: the repo box (workspace) has it, the tools box does not. Any agent
that gets 405 or an empty body is fetching through a browser, not through this script.
"""
import json
import os
import re
import sys
import datetime
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}


def our_price(page):
    t = open(page, encoding='utf-8', errors='replace').read()
    m = re.search(r'class="pnum"[^>]*>\s*([\d,]+)', t.translate(AR))
    url = re.search(r'<a class="pbtn"[^>]*href="(https?://[^"]+)"', t)
    return (int(m.group(1).replace(',', '')) if m else None, url.group(1) if url else None)


def product_name(html):
    """The product's own name from its JSON-LD Product block, for the page builders."""
    for block in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S):
        try:
            data = json.loads(block)
        except Exception:
            continue
        stack = [data]
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                if node.get('@type') == 'Product' and node.get('name'):
                    return node['name']
                stack.extend(node.values())
            elif isinstance(node, list):
                stack.extend(node)
    return ''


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
    out['name'] = product_name(html)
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


def grab_json(s, key):
    """The object that follows "key": in the page JSON, brace-matched."""
    i = s.find('"%s":{' % key)
    if i < 0:
        return None
    j = s.find('{', i)
    depth = 0
    for k in range(j, min(len(s), j + 400000)):
        if s[k] == '{':
            depth += 1
        elif s[k] == '}':
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(s[j:k + 1].replace('\\"', '"'))
                except Exception:
                    return None
    return None


def fetch(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25).read().decode('utf-8', 'replace')


def read_product(url, label=''):
    """One merchant URL -> state, price and the per-size availability."""
    out = {'url': url, 'label': label, 'name': '', 'state': 'مش مقروء', 'why': '', 'price': None,
           'currency': 'EGP', 'read_at': datetime.datetime.now().astimezone().isoformat(timespec='seconds'),
           'sizes': []}
    try:
        html = fetch(url)
    except Exception as exc:
        out['why'] = 'الصفحة مااتفتحتش (%s)' % str(exc)[:60]
        return out
    out['name'] = product_name(html)
    off = offers(html)
    price = None
    for o in off:
        p = o.get('price') or (o.get('priceSpecification') or {}).get('price')
        try:
            price = int(float(str(p).replace(',', '')))
            out['currency'] = o.get('priceCurrency') or 'EGP'
            break
        except Exception:
            continue
    out['price'] = price
    avail = ' '.join(str(o.get('availability', '')) for o in off)
    is_avail = re.search(r'isAvailable:\s*"?(\d)"?', html)
    if 'OutOfStock' in avail:
        out['state'], out['why'] = 'ناقص', 'availability=OutOfStock في الـschema'
    elif 'InStock' in avail:
        if is_avail and is_avail.group(1) == '0':
            out['state'], out['why'] = 'ناقص', 'InStock في الـschema بس isAvailable=0'
        else:
            out['state'], out['why'] = 'متوفر', 'availability=InStock'
    else:
        out['why'] = 'مفيش availability في الـschema (%s)' % (avail[:40] or 'فاضي')
    # sizes: the page JSON keeps a per-option salable map. An option id that appears there is
    # available; the label ("40", "41.5") is the size the shopper picks. Nothing is guessed: an
    # id missing from the map is not offered as available.
    labels = dict(re.findall(r'\{"id":"(\d+)","label":"([^"]{1,20})"', html))
    # size swatches: <input value="32022" ... data-option-label="40">
    for vid, lab in re.findall(r'value="(\d+)"[^>]*?data-option-label="([^"]{1,12})"', html):
        labels.setdefault(vid, lab)
    sal = grab_json(html, 'salable') or {}
    for attr, opts in sal.items():
        if not isinstance(opts, dict):
            continue
        for oid in opts:
            label = labels.get(oid, '')
            if re.fullmatch(r'\d{2}(?:\.5)?', label or ''):
                out['sizes'].append({'label': label, 'available': True, 'price': price})
    # the page's own stock map: "colorId,sizeId": {"is_in_stock": true|false}
    stock = {}
    for pair, blob in re.findall(r'"(\d+,\d+)":\{"is_in_stock":(true|false)', html):
        stock[pair.split(',')[1]] = (blob == 'true')
    if stock:
        out['sizes'] = [{'label': labels.get(sid, sid), 'available': st, 'price': price}
                        for sid, st in stock.items() if re.fullmatch(r'\d{2}(?:\.5)?', labels.get(sid, ''))]
    if not out['sizes']:
        for oid, label in labels.items():
            if re.fullmatch(r'\d{2}(?:\.5)?', label or ''):
                out['sizes'].append({'label': label, 'available': False, 'price': None})
    return out


def main_urls(src, dst, delay=0.0):
    urls = []
    for line in open(src, encoding='utf-8'):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        label, _, url = line.partition('|')
        # a bare URL line has no label; never let the URL become the label
        urls.append((label.strip() if url else '', url.strip() if url else label.strip()))
    fresh = []
    for l, u in urls:
        if delay:
            time.sleep(delay)
        r = read_product(u, l)
        if '429' in (r.get('why') or ''):
            # rate limited: wait once, then try again before recording it as unread
            time.sleep(25)
            r = read_product(u, l)
        fresh.append(r)
    # merge by URL: a new reading replaces the old one, EXCEPT an unread result never erases a
    # reading that worked. Doubt does not outrank a fact.
    existing = {}
    if os.path.exists(dst):
        try:
            for r in json.load(open(dst, encoding='utf-8')):
                existing[r.get('url', '')] = r
        except Exception:
            existing = {}
    for r in fresh:
        old = existing.get(r['url'])
        if old and r['state'] == 'مش مقروء' and old.get('state') in ('متوفر', 'ناقص'):
            continue
        existing[r['url']] = r
    rows = [existing[u] for u in sorted(existing)]
    json.dump(rows, open(dst, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    c = {}
    for r in rows:
        c[r['state']] = c.get(r['state'], 0) + 1
    print('raneen stock: %d رابط · %s -> %s' % (len(rows), ' · '.join('%s %d' % kv for kv in c.items()), dst))
    return 0


def main():
    args = sys.argv[1:]
    if '--urls' in args:
        src = args[args.index('--urls') + 1]
        dst = args[args.index('--out') + 1] if '--out' in args else 'build/data/raneen-stock.json'
        delay = float(args[args.index('--delay') + 1]) if '--delay' in args else 0.0
        return main_urls(src, dst, delay)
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
