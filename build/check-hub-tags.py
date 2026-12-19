#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: the hub filters must work on every table on the page, not just the first.

An index split into price bands (shoes, toys, anything with more than one
`table.cmp`) silently filtered only the first table: the search box found 15 of
27 rows and the sort reordered one band. Two things have to hold on every page
in build/data/hub-pages.txt:

  * every row of every `table.cmp` carries its `data-n` tag, and
  * a page with more than one table runs the all-tables script, not the
    single-table one.

    python3 build/check-hub-tags.py
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = open(os.path.join(ROOT, 'build', 'data', 'hub-pages.txt'), encoding='utf-8').read().split()
TABLE = re.compile(r'<table class="cmp">(.*?)</table>', re.S)
TBODY = re.compile(r'<tbody>(.*?)</tbody>', re.S)
ROW = re.compile(r'<tr\b[^>]*>', re.S)


def main():
    faults, multi = [], 0
    for page in PAGES:
        path = os.path.join(ROOT, page)
        if not os.path.exists(path):
            faults.append((page, 'missing page'))
            continue
        s = open(path, encoding='utf-8').read()
        tables = TABLE.findall(s)
        if len(tables) < 2:
            continue
        multi += 1
        if 'var tables=' not in s:
            faults.append((page, 'runs the single-table script on %d tables' % len(tables)))
        for ti, body in enumerate(tables, 1):
            # only data rows count: a <thead> row is a label, not a row the filter shows
            rows = [r for tb in TBODY.findall(body) for r in ROW.findall(tb)]
            untagged = [r for r in rows if 'data-n=' not in r]
            if untagged:
                faults.append((page, 'table %d: %d of %d rows have no data tag'
                               % (ti, len(untagged), len(rows))))
    if faults:
        print('hub tags: %d faults across %d multi-table indexes' % (len(faults), multi))
        for page, why in faults[:20]:
            print('  %s  %s' % (page, why))
        print('FAIL: a split index must tag and filter every row it shows')
        return 1
    print('hub tags: %d multi-table indexes, every row tagged, all-tables script on each' % multi)
    return 0


if __name__ == '__main__':
    sys.exit(main())
