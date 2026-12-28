#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Record the read behind a page that was just built, with the way it was read.

A page written by build-price-section.py carries a price the builder copied from its record. The
log is what the read-method gate and the hub date lines read, so the same read has to land there:
one row with the price, the store, the read time and `method`, plus the per-page method note that
log-page-reads copies when it re-logs the page from its own sentence.

    python3 build/log-new-page-read.py --page prices/x/y.html --price 6699 --store 2B \
        --url https://... --read-at 2026-12-28T17:13 --method browser [--apply]
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
METHODS = os.path.join(ROOT, 'build', 'data', 'read-methods.json')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--page', required=True)
    ap.add_argument('--price', required=True, type=int)
    ap.add_argument('--store', default='2B')
    ap.add_argument('--url')
    ap.add_argument('--read-at', required=True)
    ap.add_argument('--method', default='browser')
    ap.add_argument('--available', default='in_stock')
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()
    row = {'page': a.page, 'store': a.store, 'price': a.price, 'was': None,
           'available': a.available, 'read_at': a.read_at, 'source': a.url,
           'method': a.method, 'logged_at': a.read_at + ':00'}
    rows = [l for l in open(LOG, encoding='utf-8') if l.strip()]
    same = [l for l in rows if json.loads(l).get('page') == a.page
            and str(json.loads(l).get('read_at')) == a.read_at]
    if same:
        print('%s: a row for this read already exists' % a.page)
        return 0
    if a.apply:
        with open(LOG, 'a', encoding='utf-8') as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + '\n')
        try:
            cur = json.load(open(METHODS, encoding='utf-8'))
        except (OSError, ValueError):
            cur = {}
        cur[a.page] = {'method': a.method, 'at': a.read_at}
        json.dump(cur, open(METHODS, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('%s: %s read at %s by %s%s' % (a.page, a.price, a.read_at, a.method,
                                         '' if a.apply else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
