#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a page that says the product is not on sale may not quote a price in its search snippet.

The three shoes pages were switched to «غير متاح دلوقتي» in the body and kept «259 جنيه، مقروء
19 ديسمبر» in the meta description — the number Google shows in the results. A price the page
itself calls unavailable is the worst kind of stale: it is the one the reader sees first.

    python3 build/check-unavailable-meta.py
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DESC = re.compile(r'(?:name="description"|property="og:description"|name="twitter:description") content="([^"]*)"')
PRICE = re.compile(r'[\d,]{3,}\s*(?:جنيه|ج\.م)')


def main():
    faults = []
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.startswith(('build/', '.git/')):
            continue
        text = open(path, encoding='utf-8', errors='replace').read()
        if 'غير متاح دلوقتي' not in text:
            continue
        for desc in DESC.findall(text):
            if PRICE.search(desc):
                faults.append('%s: snippet still quotes a price: %s' % (rel, desc[:90]))
                break
    if faults:
        print('unavailable pages quoting a price: %d' % len(faults))
        for f in faults[:10]:
            print('  ' + f)
        return 1
    print('unavailable pages quoting a price: none')
    return 0


if __name__ == '__main__':
    sys.exit(main())
