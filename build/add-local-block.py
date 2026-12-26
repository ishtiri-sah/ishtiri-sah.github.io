#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A block that answers a local question honestly.

People search «5g رخيص في بحري» — a district, not a product. The site cannot price a district,
because an online store sells at one price nationwide; what actually differs is delivery. This pass
adds that answer where the question lands, in the site's own words, and points at the model pages.

Input: build/data/local-blocks.json
  {"prices/5g.html": {"title": "...", "body": "...", "links": [["...", "..."]]}}

    python3 build/add-local-block.py [--apply]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
DATA = 'build/data/local-blocks.json'


def main():
    if not os.path.exists(DATA):
        print('local block: no data file')
        return 0
    data = json.load(open(DATA, encoding='utf-8'))
    placed = 0
    for page, d in sorted(data.items()):
        if not os.path.exists(page):
            print('missing page: %s' % page)
            continue
        mark = '<!--local-block:%s-->' % d['key']
        s = open(page, encoding='utf-8').read()
        if mark in s:
            continue
        missing = [u for u, _ in d.get('links', []) if not os.path.exists(u.split('#')[0])]
        if missing:
            print('FAIL %s: target missing %s' % (page, ','.join(missing)))
            continue
        m = s.find('</h1>')
        if m < 0:
            continue
        links = ''
        if d.get('links'):
            links = ('<p style="margin:8px 0 0">%s</p>' %
                     ' · '.join('<a href="/%s">%s</a>' % (u.lstrip('/'), t) for u, t in d['links']))
        block = (mark + '<div class="local" style="background:#f0fdfa;border:1px solid #99f6e4;'
                 'border-radius:12px;padding:12px 14px;margin:12px 0 16px">'
                 '<h2 style="margin:0 0 6px;font-size:19px">%s</h2><p style="margin:0">%s</p>%s</div>'
                 % (d['title'], d['body'], links))
        s = s[:m + 5] + block + s[m + 5:]
        placed += 1
        print('local block placed: %s' % page)
        if APPLY:
            open(page, 'w', encoding='utf-8').write(s)
    print('local block: %d page(s)%s' % (placed, '' if APPLY else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
