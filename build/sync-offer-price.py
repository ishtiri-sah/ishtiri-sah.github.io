#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The structured data's price must be the price the page shows.

A page whose price box said 7,399 and whose Offer said 7,499 tells a search engine a number the
reader never sees. This copies the visible price into the Offer, and does nothing else.

    python3 build/sync-offer-price.py --apply
    python3 build/check-page-identity.py   # the gate (runs inside build/finish.py)
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv


def main():
    changed = 0
    checked = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        t = open(path, encoding='utf-8').read()
        if 'class="pnum"' not in t:
            continue
        checked += 1
        m = re.search(r'class="pnum"[^>]*>\s*([\d,]+)', t)
        if not m:
            continue
        want = m.group(1).replace(',', '')
        new, n = re.subn(r'"price":\s*"?[\d.]+"?', '"price": "%s"' % want, t, count=1)
        if n and new != t:
            changed += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
    print('offer price: %d of %d pages %s' % (changed, checked, 'synced' if APPLY else 'out of sync'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
