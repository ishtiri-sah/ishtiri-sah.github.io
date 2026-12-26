#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Point a page at the page that actually answers the query it ranks for.

Google shows c08.html for "الفرق بين سامسونج a17 و a36" at position 9, but c08 compares A17 5G with
A56 — the reader who clicks is on the wrong page, and the page that answers the query (c100.html) is
invisible. This pass adds one honest pointer near the top of the page it belongs on, with links that
must exist. It never changes the page's own claim: c08 stays an A56 comparison.

Input: build/data/cross-links.json
  {"c08.html": {"note": "...", "links": [["c100.html", "..."], ...]}}

    python3 build/add-cross-links.py [--apply]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
DATA = 'build/data/cross-links.json'
MARK = '<!--cross-link-->'


def main():
    if not os.path.exists(DATA):
        print('cross links: no data file')
        return 0
    data = json.load(open(DATA, encoding='utf-8'))
    placed = 0
    for page, d in sorted(data.items()):
        if not os.path.exists(page):
            print('missing page: %s' % page)
            continue
        missing = [u for u, _ in d['links'] if not os.path.exists(u.split('#')[0])]
        if missing:
            print('FAIL %s: target missing %s' % (page, ','.join(missing)))
            continue
        s = open(page, encoding='utf-8').read()
        if MARK in s:
            continue
        m = s.find('</h1>')
        if m < 0:
            continue
        links = ' · '.join('<a href="/%s">%s</a>' % (u.lstrip('/'), t) for u, t in d['links'])
        block = (MARK + '<p class="xlink" style="background:#f8fafc;border:1px solid #e2e8f0;'
                 'border-radius:10px;padding:10px 12px;margin:10px 0 14px">%s %s</p>'
                 % (d['note'], links))
        s = s[:m + 5] + block + s[m + 5:]
        placed += 1
        print('cross link placed: %s' % page)
        if APPLY:
            open(page, 'w', encoding='utf-8').write(s)
    print('cross links: %d page(s)%s' % (placed, '' if APPLY else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
