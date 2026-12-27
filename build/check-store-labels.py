#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A price-history row's store must be the store the page itself names.

586 rows carried `"store": "2b"` while their source was a raneen page. The pages rendered the
right store, so no visitor saw it — but every count built on that field was wrong, and this
agent reported three different numbers for the same set before finding why.

The page is the evidence: it prints the store next to the price («السعر على رنين»,
«آخر سعر مقروء على 2B»). A page that does not name a store is not a fault — it is left alone
and counted separately, because guessing a store is worse than leaving a row unsaid.

    python3 build/check-store-labels.py [--verbose]
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LABEL = re.compile(r'class="plab">([^<]*)')
STORES = (
    ('raneen', ('رنين', 'raneen')),
    ('2b', ('2B', '2b.com')),
    ('btech', ('B.TECH', 'btech', 'بى تك', 'بي تك')),
    ('samsung', ('سامسونج', 'samsung')),
)


def store_on_page(text):
    """The store the page names next to its price, or None when it names none."""
    m = LABEL.search(text)
    if not m:
        return None
    lab = m.group(1)
    for key, words in STORES:
        if any(w in lab for w in words):
            return key
    return None


def newest_rows():
    newest = {}
    for line in open(os.path.join(ROOT, 'build', 'data', 'price-history.jsonl'), encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        o = json.loads(line)
        page = o.get('page')
        if not page:
            continue
        if str(o.get('read_at') or '') > newest.get(page, ('', None))[0]:
            newest[page] = (str(o.get('read_at') or ''), o)
    return newest


def main():
    verbose = '--verbose' in sys.argv
    faults, unnamed, checked = [], 0, 0
    for page, (ra, row) in sorted(newest_rows().items()):
        path = os.path.join(ROOT, page)
        if not os.path.exists(path):
            continue
        text = open(path, encoding='utf-8').read()
        said = store_on_page(text)
        checked += 1
        if said is None:
            unnamed += 1
            continue
        row_store = (row.get('store') or '').strip()
        # the record writes the store in Arabic or in Latin: same store, same answer
        norm = row_store.lower()
        for key, words in STORES:
            if any(w.lower() in norm for w in words):
                norm = key
                break
        if norm != said:
            faults.append('%s: the page says %s, the record says %r (read %s)'
                          % (page, said, row_store, ra))
    for f in faults[:5 if not verbose else len(faults)]:
        print('FAULT ' + f)
    print('store labels: %d pages checked · %d unnamed by the page (left alone) · %d fault(s)'
          % (checked, unnamed, len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
