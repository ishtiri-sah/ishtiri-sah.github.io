#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Flag product pages whose merchant price block repeats exactly on a different product.

The tell is not the price alone: 2B has served the same block (list price, current
price and saving) on two unrelated products, which means at least one of them is not
that product's price. Matching current price + list price + read date is the signal.

This never fails the build — an identical block can be real. It writes
build/data/dup-prices.json and prints the groups so the next build shows them.
"""
import collections
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'build', 'data', 'dup-prices.json')

CUR = re.compile(r'<p class="pnum"[^>]*>\s*([0-9,]+)\s*جنيه')
OLD = re.compile(r'قبل الخصم\s*([0-9,]+)\s*جنيه')
OLD2 = re.compile(r'بدل\s*([0-9,]+)')
DATE = re.compile(r'مقروء[ة]? ([0-9]+ [أ-ي]+ [0-9]{4})')
META = re.compile(r'على ([^ ]+) ([0-9,]+) جنيه، مقروء[ة]? ([0-9]+ [أ-ي]+ [0-9]{4})')
TITLE = re.compile(r'<title>سعر (.*?) في مصر')


def rows():
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(f, ROOT).replace(os.sep, '/')
        if rel.endswith('index.html'):
            continue
        s = open(f, encoding='utf-8').read()
        m = META.search(s)
        if not m:
            continue
        store = m.group(1)
        cur = CUR.search(s)
        price = int(cur.group(1).replace(',', '')) if cur else int(m.group(2).replace(',', ''))
        old = OLD.search(s) or OLD2.search(s)
        d = DATE.search(s)
        t = TITLE.search(s)
        out.append(dict(file=rel, store=store, price=price,
                        list=int(old.group(1).replace(',', '')) if old else None,
                        date=d.group(1) if d else m.group(3),
                        name=re.sub('<[^>]+>', '', t.group(1)).strip() if t else rel))
    return out


def main():
    data = rows()
    groups = collections.defaultdict(list)
    for r in data:
        if r['list']:
            groups[(r['store'], r['price'], r['list'], r['date'])].append(r)
    dups = [dict(store=k[0], price=k[1], list=k[2], date=k[3], pages=v)
            for k, v in groups.items() if len(v) > 1]
    json.dump(dups, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('duplicate price blocks: %d group(s) over %d page(s)' % (len(dups), sum(len(d['pages']) for d in dups)))
    for d in dups:
        print('  %s %s (was %s, %s): %s' % (d['store'], f"{d['price']:,}", f"{d['list']:,}", d['date'],
                                            ' | '.join(p['file'] for p in d['pages'])))
    print('written:', os.path.relpath(OUT, ROOT))


if __name__ == '__main__':
    main()
