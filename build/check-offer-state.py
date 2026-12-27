#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every Product is either backed by a valid offer or claims none. Half-states are the fault.

main, 26 Dec: «كل Product لازم يكون عنده عرض صالح أو مفيش عروض خالص. الحالتين مسموحين، النص-نص
ممنوع.» This is the gate that keeps the site out of the state that produced «2 invalid items» in
Search Console. The definition of a valid offer lives in build/offerrules.py and is the same one the
writing pass uses.
"""
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from offerrules import offers_of, is_valid_offer  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)


def main():
    products = bad = 0
    for p in sorted(glob.glob('**/*.html', recursive=True)):
        if p.startswith(('build/', '_site/')):
            continue
        s = open(p, encoding='utf-8', errors='ignore').read()
        if '"Product"' not in s:
            continue
        for m in LD.finditer(s):
            try:
                data = json.loads(m.group(1))
            except Exception:
                continue

            def walk(o):
                nonlocal products, bad
                if isinstance(o, dict):
                    if o.get('@type') == 'Product':
                        products += 1
                        offs = offers_of(o)
                        if offs and not all(is_valid_offer(x) for x in offs):
                            print('FAIL %s: a Product carries an offer that cannot pass' % p)
                            bad += 1
                    for v in o.values():
                        walk(v)
                elif isinstance(o, list):
                    for v in o:
                        walk(v)
            walk(data)
    print('offer state: %d Product node(s), %d in a half-state' % (products, bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
