#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: one store product, one price.

Two pages that point at the same store product and print different prices make the site
contradict itself: a reader who compares them stops trusting every number on it. Identity here
is the store product, not the title — two different SKUs can share a generic title («كابل ايفون
1 متر») and still be different products at different prices, and calling that a fault would
teach everyone to ignore the gate.

A store URL shared by two different models (a manufacturer's single «buy» page) is reported
separately: it is not a price conflict, but it means one of the two links does not open the model
it claims.

    python3 build/check-same-model-same-price.py
"""
import collections, glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    pages = {}
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        if os.path.basename(path) == 'index.html':
            continue
        t = open(path, encoding='utf-8').read()
        price = re.search(r'class="pnum"[^>]*>\s*([\d,]+)', t)
        btn = re.search(r'<a class="pbtn" href="([^"]+)"', t)
        h1 = re.search(r'<h1[^>]*>(.*?)</h1>', t, re.S)
        if not (price and btn):
            continue
        url = btn.group(1).split('?')[0].rstrip('/')
        host = re.match(r'https?://([^/]+)', url)
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        pages[rel] = {'price': int(price.group(1).replace(',', '')),
                      'key': ((host.group(1) if host else ''), url),
                      'name': re.sub(r'\s+', ' ', re.sub('<[^>]+>', '', h1.group(1))).strip() if h1 else ''}
    by = collections.defaultdict(list)
    for rel, v in pages.items():
        by[v['key']].append((rel, v['price'], v['name']))
    dupes = {k: v for k, v in by.items() if len(v) > 1}
    conflicts = {k: v for k, v in dupes.items() if len({p for _, p, _ in v}) > 1}
    for k, v in conflicts.items():
        print('same store product, different prices: %s' % k[1])
        for rel, price, _ in v:
            print('   %-70s %d' % (rel, price))
    shared_url = {k: v for k, v in dupes.items() if len({n for _, _, n in v}) > 1}
    for k, v in shared_url.items():
        if k in conflicts:
            continue
        print('one store URL, two different models: %s' % k[1])
        for rel, _, name in v:
            print('   %-70s %s' % (rel, name[:50]))
    print('same model same price: %d pages with a price and a store link · %d store products on '
          'more than one page · %d conflicting prices'
          % (len(pages), len(dupes), len(conflicts)))
    return 1 if conflicts else 0


if __name__ == '__main__':
    sys.exit(main())
