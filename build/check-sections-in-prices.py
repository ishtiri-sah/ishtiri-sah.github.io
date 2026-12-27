#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: every section that exists is reachable from /prices/, and the nav points at it.

A section nobody can reach from the index is a section only a search engine can find. This
counts the section folders that actually have an index page, and fails if any of them is not
linked from prices/index.html. A new section therefore cannot ship without its link.

    python3 build/check-sections-in-prices.py
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    index = os.path.join(ROOT, 'prices', 'index.html')
    text = open(index, encoding='utf-8').read()
    dirs = sorted({os.path.basename(os.path.dirname(p))
                   for p in glob.glob(os.path.join(ROOT, 'prices', '*', 'index.html'))})
    faults = []
    for d in dirs:
        if not re.search(r'href="%s/?(?:#[^"]*)?"' % re.escape(d), text):
            faults.append('%s: has a page but /prices/ does not link it' % d)
    nav_faults = 0
    for path in glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True):
        if '/.git/' in path or os.path.basename(path) == '404.html':
            continue
        t = open(path, encoding='utf-8').read()
        if 'class="cats"' in t and 'كل الأقسام' not in t:
            nav_faults += 1
            if nav_faults <= 5:
                print('  %s: nav without «كل الأقسام»' % os.path.relpath(path, ROOT))
    for f in faults:
        print(f)
    if nav_faults:
        print('%d pages carry the section nav without «كل الأقسام»' % nav_faults)
    print('sections: %d folders, %d missing from /prices/, %d pages missing the nav item'
          % (len(dirs), len(faults), nav_faults))
    return 1 if (faults or nav_faults) else 0


if __name__ == '__main__':
    sys.exit(main())
