#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: no page ships empty.

A sandbox pause killed a write mid-flight and left prices/watches/amazfit-active-max-2b.html at
0 bytes; it was committed that way and only the shell gate noticed a missing tail. An empty file
is not a page, so it is checked before anything else can pass.

    python3 build/check-empty-pages.py
"""
import glob, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    checked = 0
    empty = []
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        if '/.git/' in path:
            continue
        checked += 1
        if os.path.getsize(path) < 500:
            empty.append(os.path.relpath(path, ROOT).replace(os.sep, '/'))
    for e in empty:
        print('%s: page is empty or truncated' % e)
    print('empty pages: %d html pages checked · %d empty or under 500 bytes' % (checked, len(empty)))
    return 1 if empty else 0


if __name__ == '__main__':
    sys.exit(main())
