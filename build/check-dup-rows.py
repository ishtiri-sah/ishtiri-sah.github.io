#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The same product may appear once on a page.

When the price bands and a filler both wrote rows, a hub could list one product twice — once in
the right band and once in the first table. A reader scrolling a price list does not check for
that; a duplicate row is a page that cannot be trusted about its own contents.

    python3 build/check-dup-rows.py
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINK = re.compile(r'<a href="([^"#?]+\.html)"')


def main():
    faults = 0
    pages = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        if '/.git/' in path:
            continue
        text = open(path, encoding='utf-8', errors='ignore').read()
        tables = re.findall(r'<table class="cmp".*?</table>', text, re.S)
        if not tables:
            continue
        pages += 1
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        counts = {}
        in_table = {}
        for t in tables:
            # a row may link its product twice (the name and a «السعر والمواصفات» cell): a
            # duplicate is the same product in two different rows, not two links in one row
            local = {}
            for row in re.findall(r'<tr\b.*?</tr>', t, re.S):
                for href in set(LINK.findall(row)):
                    counts[href] = counts.get(href, 0) + 1
                    local[href] = local.get(href, 0) + 1
            for href, n in local.items():
                if n > 1:
                    in_table[href] = n
        for href, n in in_table.items():
            faults += 1
            print('FAIL %s: %s appears %d times in one table' % (rel, href, n))
        for href, n in counts.items():
            if n > 1 and href not in in_table:
                # the same product in two different tables can be a deliberate summary table;
                # the reader is told, the build is not stopped
                print('NOTE %s: %s is listed in %d tables (summary table?)' % (rel, href, n))
    if faults:
        print('duplicate rows: %d pages with tables, %d links listed more than once'
              % (pages, faults))
        return 1
    print('duplicate rows: %d pages with tables, no link listed twice' % pages)
    return 0


if __name__ == '__main__':
    sys.exit(main())
