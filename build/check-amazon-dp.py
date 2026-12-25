#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A product we can vouch for links its own page on Amazon, not a search.

The reverse of this gate is how the site lost every product link on 25 Dec: a pass rewrote all
/dp/ASIN links into /s?k=ASIN, and nothing failed. A search link where a product page exists is a
fault now.

    python3 build/check-amazon-dp.py
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.path.join(ROOT, 'build', 'verified-asins.json')
SEARCH = re.compile(r'amazon\.eg/s\?k=([A-Z0-9]{10})(?![A-Za-z0-9])')


def main():
    data = json.load(open(FILE, encoding='utf-8')).get('asins', {})
    ok = {a for a, r in data.items()
          if r.get('status') == 'verified-available' or (r.get('status') == 'unverified' and not r.get('note'))}
    faults = []
    pages = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.startswith(('build/', '.git/')):
            continue
        text = open(path, encoding='utf-8').read()
        if 'amazon.eg' not in text:
            continue
        pages += 1
        for asin in SEARCH.findall(text):
            if asin in ok:
                faults.append('%s: %s has a product page but the page links a search' % (rel, asin))
    print('amazon dp links: %d page(s) link amazon · %d fault(s)' % (pages, len(faults)))
    for f in faults[:15]:
        print('  ' + f)
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
