#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a price sentence carries one number, never two welded together.

build/apply-reads.py substitutes the price text inside the page's own sentence. On a page whose
price had a decimal part (53,998.92) the substitution left «53,998.53,998.92 جنيه» — a number no
store ever quoted, published on a live page. This reads the pages and refuses that shape.

    python3 build/check-doubled-numbers.py
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOUBLE = re.compile(r'\d{1,3}(?:,\d{3})+\.\d{1,3}(?:,\d{3})+')


def main():
    bad = []
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.startswith(('build/', '.git/')):
            continue
        text = open(path, encoding='utf-8', errors='replace').read()
        for m in DOUBLE.finditer(text):
            bad.append('%s: %s' % (rel, m.group(0)))
    if bad:
        print('doubled numbers: %d' % len(bad))
        for b in bad[:15]:
            print('  ' + b)
        return 1
    print('doubled numbers: none')
    return 0


if __name__ == '__main__':
    sys.exit(main())
