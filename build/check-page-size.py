#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: no page ships empty.

Main, 1 Jan 2027: prices/mobiles/samsung-galaxy-a07s.html sat at 0 bytes, answering 200, linked from
its section and listed in the sitemap — a blank screen for anyone who clicked it. A page under the
floor, or one with no doctype, is a broken build, not a thin page.

    python3 build/check-page-size.py
"""
import concurrent.futures
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
FLOOR = 2000
SKIP = {'.git', 'assets', 'img', 'node_modules', 'downloads', 'build'}


def read(rel):
    try:
        return rel, open(rel, encoding='utf-8', errors='ignore').read()
    except OSError:
        return rel, ''


def main():
    files = []
    for dp, dn, fn in os.walk('.'):
        dn[:] = [d for d in dn if d not in SKIP]
        files.extend(os.path.join(dp, f)[2:].replace(os.sep, '/') for f in fn if f.endswith('.html'))
    with concurrent.futures.ThreadPoolExecutor(max_workers=24) as pool:
        loaded = dict(pool.map(read, files))
    faults = []
    for rel, s in loaded.items():
        if not s:
            faults.append('%s: empty file' % rel)
            continue
        # a redirect stub is deliberately small: it is one meta refresh, not a page
        if 'http-equiv="refresh"' in s[:1200].lower() or 'location.replace(' in s[:2000]:
            continue
        if '<!doctype' not in s[:200].lower():
            faults.append('%s: no doctype' % rel)
        if len(s.encode('utf-8')) < FLOOR:
            faults.append('%s: %d bytes, under the %d floor' % (rel, len(s.encode('utf-8')), FLOOR))
    for f in faults[:20]:
        print(f)
    print('page size: %d pages checked · floor %d bytes · %d faults' % (len(loaded), FLOOR, len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
