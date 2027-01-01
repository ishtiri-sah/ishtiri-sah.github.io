#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: every page's meta description says enough to be worth reading.

Bing's own recommendation on 1 Jan 2027 was that descriptions on many pages were too short; 455
of 1,585 carried under 120 characters. Under 120 leaves a result with nothing to convince a
reader with, so it is a publish fault. Over 160 is cut off in a result: that is reported, not
faulted, because the text itself is whole. A redirect stub carries no description and is skipped.

    python3 build/check-meta-description-length.py
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {'.git', 'assets', 'img', 'node_modules', 'downloads'}
MIN, MAX = 120, 160


def main():
    checked, short, long_pages = 0, [], []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in sorted(filenames):
            if not fn.endswith('.html'):
                continue
            path = os.path.join(dirpath, fn)
            s = open(path, encoding='utf-8', errors='ignore').read()
            if 'http-equiv="refresh"' in s[:2048].lower():
                continue
            m = re.search(r'<meta name="description" content="([^"]*)"', s)
            if not m:
                continue
            checked += 1
            n = len(m.group(1))
            rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
            if n < MIN:
                short.append((rel, n))
            elif n > MAX:
                long_pages.append((rel, n))
    for rel, n in sorted(short, key=lambda x: x[1])[:15]:
        print('%s: description is %d characters (needs at least %d)' % (rel, n, MIN))
    print('meta description length: %d pages checked | %d under %d | %d over %d (truncated in a '
          'result, not a fault)' % (checked, len(short), MIN, len(long_pages), MAX))
    return 1 if short else 0


if __name__ == '__main__':
    sys.exit(main())
