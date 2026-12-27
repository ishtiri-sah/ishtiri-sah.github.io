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
import collections, difflib, glob, json, os, re, sys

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
        # the query string is part of the identity: samsung.com/.../galaxy-s26/buy is one page
        # for three models, and the ?modelCode= is the only thing that names which one. Dropping
        # it made two correct per-model links look like one shared link.
        url = btn.group(1).rstrip('/')
        host = re.match(r'https?://([^/]+)', url)
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        family = 'عيلة' in t
        pages[rel] = {'price': int(price.group(1).replace(',', '')),
                      'key': ((host.group(1) if host else ''), url),
                      'name': re.sub(r'\s+', ' ', re.sub('<[^>]+>', '', h1.group(1))).strip() if h1 else '',
                      'family': family}
    by = collections.defaultdict(list)
    for rel, v in pages.items():
        by[v['key']].append((rel, v['price'], v['name']))
    dupes = {k: v for k, v in by.items() if len(v) > 1}
    conflicts = {k: v for k, v in dupes.items() if len({p for _, p, _ in v}) > 1}
    for k, v in conflicts.items():
        print('same store product, different prices: %s' % k[1])
        for rel, price, _ in v:
            print('   %-70s %d' % (rel, price))
    def unrelated(names):
        """Two pages of the same store product whose titles barely overlap: not a duplicate page
        of one product, but two different models pointing at one link."""
        names = sorted(names)
        if len(names) < 2:
            return False
        return difflib.SequenceMatcher(None, names[0], names[1]).ratio() < 0.55

    shared_url = {k: v for k, v in dupes.items()
                  if unrelated({n for _, _, n in v}) and not all(pages[rel]['family'] for rel, _, _ in v)}
    for k, v in shared_url.items():
        if k in conflicts:
            continue
        print('one store URL, two different models, and neither page says it is a family link: %s' % k[1])
        for rel, _, name in v:
            print('   %-70s %s' % (rel, name[:50]))
    declared = set()
    dpath = os.path.join(ROOT, 'build', 'data', 'duplicate-pages.json')
    if os.path.exists(dpath):
        declared = set(json.load(open(dpath, encoding='utf-8')))
    undeclared = []
    for k, v in dupes.items():
        if len({p for _, p, _ in v}) == 1:          # same price: a duplicate pair
            rels = [rel for rel, _, _ in v]
            if not any(rel in declared for rel in rels):
                undeclared.append(rels)
    for rels in undeclared:
        print('same product, same price, on %d pages and none is declared a duplicate: %s'
              % (len(rels), ', '.join(rels)))
    print('same model same price: %d pages with a price and a store link · %d store products on '
          'more than one page · %d conflicting prices'
          % (len(pages), len(dupes), len(conflicts)))
    print('  · %d of those are the same product on two pages at the same price (duplicate pages, '
          'not a price conflict)' % (len(dupes) - len(conflicts)))
    # only a price conflict fails the build: two pages for one product at the same price is a
    # duplicate-page job for another gate, and calling it a fault here would make this gate noisy
    return 1 if (conflicts or undeclared) else 0


if __name__ == '__main__':
    sys.exit(main())
