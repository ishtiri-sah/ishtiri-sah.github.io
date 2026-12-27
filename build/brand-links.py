#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every brand page is reachable from its section index.

Main, 23 Dec: 32 real pages had no inbound link at all - the brand pages
(prices/mobiles/samsung/, prices/air-conditioners/lg/ ...) were reachable only from
sitemap.html. A page nothing links to is a page the crawl never visits.

This adds one block to each section index listing the brands it holds, so the section index is
the way in, and each brand page keeps its way back. Idempotent: the block lives between markers.

    python3 build/brand-links.py [--apply]
"""
import glob
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
OPEN, CLOSE = '<!--brands-->', '<!--/brands-->'


def stub(path):
    return 'http-equiv="refresh"' in open(path, encoding='utf-8', errors='ignore').read()[:1200]


def name_of(path):
    s = open(path, encoding='utf-8', errors='ignore').read()
    m = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)
    t = re.sub('<[^>]+>', '', m.group(1)) if m else ''
    if not t:
        m = re.search(r'<title>(.*?)</title>', s, re.S)
        t = m.group(1) if m else os.path.basename(os.path.dirname(path))
    t = html.unescape(t.split('|')[0]).strip()
    return re.sub(r'^(أسعار|أفضل)\s+', '', t)


changed = 0
for index in sorted(glob.glob('prices/**/index.html', recursive=True)):
    brands = []
    for d in sorted(glob.glob(os.path.join(os.path.dirname(index), '*/index.html'))):
        if stub(d):
            continue
        rel = os.path.relpath(d, os.path.dirname(index)).replace(os.sep, '/')
        brands.append((rel[:-len('index.html')], name_of(d)))
    if not brands:
        continue
    block = (OPEN + '<div class="wrap"><div class="sec-h"><h2>الأسعار حسب الماركة</h2></div><ul>'
             + ''.join('<li><a href="%s">%s</a></li>' % (rel, name) for rel, name in brands)
             + '</ul></div>' + CLOSE)
    s = open(index, encoding='utf-8').read()
    if OPEN in s:
        i0, j0 = s.find(OPEN), s.find(CLOSE) + len(CLOSE)
        new = s[:i0] + block + s[j0:]
    else:
        k = s.find('<footer class="f">')
        if k < 0:
            continue
        new = s[:k] + block + '\n' + s[k:]
    if new == s:
        continue
    if APPLY:
        open(index, 'w', encoding='utf-8').write(new)
    changed += 1
print('section indexes that list their brands: %d%s' % (changed, '' if APPLY else ' [dry]'))
