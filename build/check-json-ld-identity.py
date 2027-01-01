#!/usr/bin/env python3
"""Every price page's structured data must describe that page's own product.

A page's Product JSON-LD carries a name, a price and the store URL the offer
lives at. When a page is cloned from another product (the airfryer section was),
all three keep pointing at the clone's source: the page tells Google it sells a
different thing at a different price. This gate reads each page and compares:

  - offers.url must be a link the page itself carries (the buy button),
  - offers.price must be the newest price-history read for that page,
  - the Product name must be the page's own h1 (or title).

Faults are printed one per line and the exit code is non-zero.
"""
import json
import os
import re
import sys
from glob import glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
HREF = re.compile(r'href="([^"]+)"')
H1 = re.compile(r'<h1[^>]*>(.*?)</h1>', re.S)
TITLE = re.compile(r'<title>(.*?)</title>', re.S)
TAG = re.compile(r'<[^>]+>')


def norm(s):
    s = TAG.sub(' ', s or '')
    return re.sub(r'\s+', ' ', s).strip()


CODE = re.compile(r'[A-Za-z0-9][A-Za-z0-9\-_\.]{2,}')
STOP = {'USB', 'LED', 'LCD', 'GB', 'TB', 'RAM', 'SSD', 'HDD', 'CPU', 'GPU', 'NFC', 'EU', 'USA', 'IN', 'AND', 'THE', 'WATT'}


def model_codes(text):
    """The digit-bearing model tokens a product name carries, so two names can
    be compared on identity instead of on wording. Separators are split, so
    W25-154 and 154/W25 compare equal while AF800B and AF900B do not."""
    out = set()
    for tok in CODE.findall(text or ''):
        for part in re.split(r'[-_/\.]+', tok):
            part = part.strip()
            if len(part) < 2:
                continue
            if not any(c.isdigit() for c in part):
                continue
            if part.upper() in STOP:
                continue
            out.add(part.upper())
    return out


def newest_prices():
    newest = {}
    path = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
    if not os.path.exists(path):
        return newest
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        page = row.get('page')
        if not page:
            continue
        if newest.get(page, {}).get('read_at', '') <= (row.get('read_at') or ''):
            newest[page] = row
    return newest


def main():
    newest = newest_prices()
    pages = sorted(glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True))
    faults = []
    checked = 0
    for path in pages:
        rel = os.path.relpath(path, ROOT)
        try:
            s = open(path, encoding='utf-8', errors='replace').read()
        except OSError:
            continue
        prods = []
        for block in LD.findall(s):
            try:
                obj = json.loads(block)
            except ValueError:
                continue
            if isinstance(obj, dict) and obj.get('@type') == 'Product':
                prods.append(obj)
        if not prods:
            continue
        checked += 1
        prod = prods[0]
        offers = prod.get('offers') or {}
        if isinstance(offers, list):
            offers = offers[0] if offers else {}
        if not isinstance(offers, dict):
            offers = {}
        if len(prods) > 1:
            faults.append('%s: %d Product blocks, one page one product' % (rel, len(prods)))
        url = (offers.get('url') or '').strip()
        if url and url not in set(HREF.findall(s)):
            faults.append('%s: structured data offers %s, which is not a link on the page' % (rel, url))
        price = str(offers.get('price') or '').replace(',', '').strip()
        row = newest.get(rel)
        if price and row and row.get('price') is not None:
            if price != str(row.get('price')):
                faults.append('%s: structured data price %s is not the newest read %s' % (rel, price, row.get('price')))
        name = norm(prod.get('name'))
        h1 = norm(H1.search(s).group(1)) if H1.search(s) else ''
        title = norm(TITLE.search(s).group(1)) if TITLE.search(s) else ''
        ld_codes = model_codes(name)
        page_codes = model_codes(h1 + ' ' + title)
        if ld_codes and page_codes and not (ld_codes & page_codes):
            faults.append('%s: structured data names model %s, the page heading names %s'
                          % (rel, '/'.join(sorted(ld_codes))[:40], '/'.join(sorted(page_codes))[:40]))
    for f in faults:
        print(f)
    print('%d page(s) with structured data checked · %d fault(s)' % (checked, len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
