#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every product page links to three other models in its own section.

A product page that only its section index points at sits at the edge of the link graph: one
inbound link, so a crawl budget that never reaches the index never reaches the page. Three
same-section links per page give every model a few paths in, and they help the reader too: the
model they were looking at is gone or too expensive, and here are the neighbours.

Delisted and out-of-stock models are never offered: unavailable-now.json is the exclusion list,
so the block can never recommend something the shop no longer sells.

Idempotent: the block lives between markers and is rebuilt from the section's own pages.
Run from the repo root: python3 build/sibling-links.py [--apply]
"""
import glob
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
OPEN, CLOSE = '<!--siblings-->', '<!--/siblings-->'
PICK = 3

unavail = set()
if os.path.exists('build/data/unavailable-now.json'):
    unavail = set(json.load(open('build/data/unavailable-now.json', encoding='utf-8')))


def is_stub(path):
    return 'http-equiv="refresh"' in open(path, encoding='utf-8', errors='ignore').read()[:1200]


def title_of(path):
    s = open(path, encoding='utf-8', errors='ignore').read()
    h1 = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)
    t = re.sub('<[^>]+>', '', h1.group(1)) if h1 else ''
    if not t:
        m = re.search(r'<title>(.*?)</title>', s, re.S)
        t = m.group(1) if m else ''
    t = html.unescape(t.split('|')[0]).strip()
    return re.sub(r'^سعر\s+', '', t)


pages = {}
for p in glob.glob('prices/**/*.html', recursive=True):
    if os.path.basename(p) == 'index.html' or is_stub(p):
        continue
    slug = p[len('prices/'):-len('.html')]
    if slug in unavail:
        continue
    pages.setdefault(os.path.dirname(p), []).append(p)

titles = {p: title_of(p) for sec in pages.values() for p in sec}
changed = 0
for sec, members in pages.items():
    members = sorted(members)
    if len(members) < 2:
        continue
    for i, p in enumerate(members):
        picks = [members[(i + k) % len(members)] for k in range(1, min(PICK, len(members) - 1) + 1)]
        block = (OPEN + '<div class="wrap" id="sib"><div class="sec-h"><h2>موديلات تانية في نفس القسم</h2></div><ul>'
                 + ''.join('<li><a href="%s">%s</a></li>' % (os.path.basename(q), titles[q]) for q in picks)
                 + '</ul><p class="note"><a href="index.html">كل موديلات القسم في جدول واحد بسعرها</a></p></div>' + CLOSE)
        s = open(p, encoding='utf-8').read()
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
            open(p, 'w', encoding='utf-8').write(new)
        changed += 1
print('product pages with sibling links: %d%s' % (changed, '' if APPLY else ' [dry]'))
