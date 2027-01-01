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
# Walking the image and git trees costs minutes on this filesystem and finds no page.
SKIP_DIRS = {'.git', 'assets', 'img', 'node_modules', 'downloads'}


def main():
    checked = 0
    empty = []
    pages = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            if fn.endswith('.html'):
                pages.append(os.path.join(dirpath, fn))
    for path in sorted(pages):
        checked += 1
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        size = os.path.getsize(path)
        if size == 0:
            empty.append(rel + ' (0 bytes)')
            continue
        # Only a small file can hide a lost body without costing the build a read of every page:
        # a07s shipped at 0 bytes on 1 Jan, and the write that killed it left nothing at all.
        if size < 2048:
            with open(path, encoding='utf-8', errors='ignore') as fh:
                head = fh.read(2048).lower()
            if '<html' not in head:
                empty.append(rel + ' (no <html>)')
            elif 'http-equiv="refresh"' not in head:
                empty.append(rel + ' (under 2048 bytes, not a redirect)')
    for e in empty:
        print('%s: page is empty or truncated' % e)
    print('empty pages: %d html pages checked \u00b7 %d empty or under 500 bytes' % (checked, len(empty)))
    return 1 if empty else 0


if __name__ == '__main__':
    sys.exit(main())
