#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: every page offers the way to the sections.

Main, 1 Jan 2027: "الـ٣٦ المفهرسة لازم كل واحدة توصل منها لصفحات الأقسام المهمة". Measured before
the fix: the homepage linked to all 42 section indexes, the other indexed pages to between one and
five. With 36 of 1,581 pages indexed, the link from a page Google already has is what gets another
page crawled, so a page that links to fewer than ten sections is a publish fault.

    python3 build/check-sector-nav.py
"""
import concurrent.futures
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {'.git', 'assets', 'img', 'node_modules', 'downloads'}
MIN = 10


def read(rel):
    try:
        return rel, open(os.path.join(ROOT, rel), encoding='utf-8', errors='ignore').read()
    except OSError:
        return rel, ''


def main():
    sectors = {d for d in os.listdir(os.path.join(ROOT, 'prices'))
               if os.path.isdir(os.path.join(ROOT, 'prices', d))}
    files = []
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        files.extend(os.path.relpath(os.path.join(dp, f), ROOT).replace(os.sep, '/')
                     for f in fn if f.endswith('.html'))
    with concurrent.futures.ThreadPoolExecutor(max_workers=24) as pool:
        loaded = dict(pool.map(read, files))
    checked, thin = 0, []
    for rel, s in loaded.items():
        if 'http-equiv="refresh"' in s[:1200].lower():
            continue
        checked += 1
        base = os.path.dirname(rel)
        hit = set()
        for h in re.findall(r'href="([^"]+)"', s):
            h = h.split('#')[0].split('?')[0]
            if not h or h.startswith(('http', '//', 'mailto:', 'tel:', 'javascript:')):
                continue
            t = h.lstrip('/') if h.startswith('/') else os.path.normpath(os.path.join(base, h))
            m = re.match(r'prices/([^/]+)/?$', t.rstrip('/'))
            if m and m.group(1) in sectors:
                hit.add(m.group(1))
        if len(hit) < MIN:
            thin.append((rel, len(hit)))
    for rel, n in sorted(thin, key=lambda x: x[1])[:15]:
        print('%s: links to %d section indexes (needs %d)' % (rel, n, MIN))
    print('sector nav: %d pages checked · %d below %d sections' % (checked, len(thin), MIN))
    return 1 if thin else 0


if __name__ == '__main__':
    sys.exit(main())
