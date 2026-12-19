#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every page that should be crawled needs at least one internal link pointing at it.

A page reachable only through sitemap.xml is a page Google never crawls: the sitemap is not a
link graph. This walks every html file, resolves every href (relative, root-relative, directory
form), and reports the pages with zero inbound internal links. noindex redirect stubs are exempt:
they exist to be found only by whoever already has the old URL.

Run: python3 build/check-orphans.py   — exit 1 when a real page is orphaned.
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
files = set(glob.glob('**/*.html', recursive=True))
indeg = {f: 0 for f in files}


def resolve(page, href):
    href = href.split('#')[0].split('?')[0]
    if not href or href.startswith(('http', 'mailto', 'tel', 'javascript', '#')):
        return None
    t = href.lstrip('/') if href.startswith('/') else os.path.join(os.path.dirname(page), href)
    t = os.path.normpath(t)
    if t.endswith('/') or os.path.isdir(t):
        t = os.path.join(t, 'index.html')
    return t


for p in files:
    s = open(p, encoding='utf-8', errors='ignore').read()
    for href in set(re.findall(r'href="([^"]+)"', s)):
        t = resolve(p, href)
        if t and t in files and t != p:
            indeg[t] += 1

zero = [f for f, n in indeg.items() if n == 0]
def is_stub(f):
    head = open(f, encoding='utf-8', errors='ignore').read()[:1500]
    return 'http-equiv="refresh"' in head and 'noindex' in head


stubs = [f for f in zero if is_stub(f)]
# a redirect stub without noindex gets indexed as a thin page, so it does not count as exempt
bad_stub = [f for f in zero if 'http-equiv="refresh"' in open(f, encoding='utf-8', errors='ignore').read()[:1500]
            and not is_stub(f)]
# 404.html is the error page: it is served, never linked to, and that is correct
real = sorted(set(zero) - set(stubs) - {'404.html'} | set(bad_stub))
if real:
    print('orphaned pages (%d):' % len(real))
    for f in real:
        print(' ', f)
    sys.exit(1)
print('no orphans: %d pages, %d zero-inbound, all of them noindex redirect stubs'
      % (len(files), len(zero)))
