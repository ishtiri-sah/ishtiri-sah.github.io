#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The store named on a page is the store the price was read from.

main, 28 Dec: a Raneen sofa page said «السعر على 2B» — the builder defaulted the label instead
of reading it from the record. The label is a claim about where the number came from, so it has
to be the record's own store.

    python3 build/check-store-label.py
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
LOG = 'build/data/price-history.jsonl'
LABEL = re.compile(r'class="plab"[^>]*>\s*السعر على\s*([^<]+)')
ALIAS = {'2b': '2b', 'b.tech': 'btech', 'btech': 'btech', 'رنين': 'raneen', 'raneen': 'raneen',
         'سامسونج': 'samsung', 'samsung': 'samsung', 'فريش': 'fresh', 'fresh': 'fresh',
         'أمازون': 'amazon', 'amazon': 'amazon', 'جوميا': 'jumia', 'jumia': 'jumia',
         'بي تك': 'btech', 'بي.تك': 'btech', 'العربي': 'araby', 'araby': 'araby',
         'alaraby': 'araby', 'راية': 'raya', 'raya': 'raya', 'كارفور': 'carrefour',
         'carrefour': 'carrefour', 'سامسونج مصر': 'samsung', 'اليكتروستار': 'electrostar',
         'electrostar': 'electrostar', 'جاك': 'jac', 'jac': 'jac', 'توشيبا': 'toshiba',
         'toshiba': 'toshiba', 'ال جي': 'lg', 'lg': 'lg'}


def norm(s):
    s = (s or '').strip().lower().replace('مصر', '').strip()
    return ALIAS.get(s, s)


def newest():
    out = {}
    for line in open(LOG, encoding='utf-8'):
        if not line.strip():
            continue
        try:
            o = json.loads(line)
        except ValueError:
            continue
        page = o.get('page') or ''
        if not page.startswith('prices/') or o.get('price') in (None, ''):
            continue
        if page not in out or o.get('read_at', '') > out[page].get('read_at', ''):
            out[page] = o
    return out


def main():
    reads = newest()
    faults = []
    for path in sorted(glob.glob('prices/**/*.html', recursive=True)):
        if path.endswith('index.html'):
            continue
        t = open(path, encoding='utf-8').read()
        m = LABEL.search(t)
        if not m:
            continue
        on_page = norm(m.group(1))
        rec = reads.get(path)
        if not rec:
            faults.append('%s: page prints «%s» but no price read is recorded for it'
                          % (path, m.group(1).strip()))
            continue
        store = norm(rec.get('store'))
        if not store:
            faults.append('%s: page prints «%s» but the read records no store'
                          % (path, m.group(1).strip()))
        elif on_page and store and on_page != store:
            faults.append('%s: page says «%s», the read is from «%s»'
                          % (path, m.group(1).strip(), rec.get('store')))
    for f in faults[:15]:
        print(f)
    print('%d page(s) name a store the read did not come from' % len(faults))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
