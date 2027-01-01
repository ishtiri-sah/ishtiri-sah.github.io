#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a page's structured data parses, and no item repeats a property.

Search Console mailed on 30 Dec 2026: "Unparsable structured data issues detected — 1 critical
issue: Duplicate unique property", and Google's own words are that critical issues "prevent your
page or feature from appearing in Search results". So both halves are faults here: JSON that does
not parse, and an object that carries the same key twice (json.loads would silently keep the last
one, so the parse is done with a hook that refuses the duplicate).

    python3 build/check-jsonld-clean.py
"""
import concurrent.futures
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {'.git', 'assets', 'img', 'node_modules', 'downloads'}
BLOCK = re.compile(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', re.S)


def strict(pairs):
    seen = set()
    for k, _ in pairs:
        if k in seen:
            raise ValueError('duplicate property: %s' % k)
        seen.add(k)
    return dict(pairs)


def read(rel):
    try:
        return rel, open(os.path.join(ROOT, rel), encoding='utf-8', errors='ignore').read()
    except OSError:
        return rel, ''


def main():
    files = []
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        files.extend(os.path.relpath(os.path.join(dp, f), ROOT).replace(os.sep, '/')
                     for f in fn if f.endswith('.html'))
    with concurrent.futures.ThreadPoolExecutor(max_workers=24) as pool:
        loaded = dict(pool.map(read, files))
    blocks = faults = 0
    for rel, s in loaded.items():
        for raw in BLOCK.findall(s):
            blocks += 1
            try:
                json.loads(raw, object_pairs_hook=strict)
            except ValueError as e:
                faults += 1
                print('%s: %s' % (rel, e))
    print('json-ld: %d pages · %d blocks · %d faults' % (len(files), blocks, faults))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
