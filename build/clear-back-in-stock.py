#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A product the store is selling again leaves the out-of-stock list on its own.

The newest read is the truth: when it says the item is in stock, the page stops carrying the notice,
leaves unavailable-now.json, and its price may be updated again. Without this the list only grows.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'build', 'data', 'unavailable-now.json')
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
NOTICE = re.compile(r'<!--unavailable-notice-->.*?<!--/unavailable-notice-->', re.S)


def main():
    apply = '--apply' in sys.argv
    newest = {}
    for line in open(LOG, encoding='utf-8'):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        p = o.get('page')
        if not p:
            continue
        if p not in newest or o['read_at'] > newest[p]['read_at']:
            newest[p] = o
    data = json.load(open(DATA, encoding='utf-8'))
    back = []
    for key in list(data):
        rel = 'prices/%s.html' % key
        o = newest.get(rel)
        if not o:
            continue
        # only a read made after the page was marked out of stock can say it came back; the
        # entries written today have no later read to prove anything
        if o['read_at'][:10] <= data[key].get('since', ''):
            continue
        if str(o.get('available', '')).lower().replace('-', '_') in ('in_stock', 'instock', 'متوفر'):
            back.append(key)
    for key in back:
        path = os.path.join(ROOT, 'prices', key + '.html')
        if os.path.exists(path):
            t = open(path, encoding='utf-8').read()
            t2 = NOTICE.sub('', t)
            if t2 != t and apply:
                open(path, 'w', encoding='utf-8').write(t2)
        del data[key]
    if apply:
        json.dump(data, open(DATA, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('back in stock: %d pages left the list · %d remain%s'
          % (len(back), len(data), '' if apply else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
