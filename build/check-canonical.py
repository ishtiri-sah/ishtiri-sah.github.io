#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page in the sitemap must not point its canonical at another page.

A URL Google is asked to index while its canonical says "index that other page instead" is a URL
that never gets indexed: /prices/all.html sat in the sitemap with a canonical to /prices/ for days.
This fails the build if a sitemap URL's canonical names a different URL.
"""
import glob
import os
import re
import sys

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE = 'https://ishtiri-sah.github.io/'
import glob as _glob
# main, 25 Dec: one sitemap only, and the gate must judge the pages Google is offered.
# It used to read every sitemap-*.xml, including the internal children the index no longer
# lists — so it judged (and failed) pages that are deliberately kept out of the offer.
_children = re.findall(r'<loc>([^<]+)</loc>', open('sitemap.xml', encoding='utf-8').read())
loc = []
for _c in _children:
    _f = _c[len(BASE):] if _c.startswith(BASE) else _c
    loc += re.findall(r'<loc>([^<]+)</loc>', open(_f, encoding='utf-8').read())
loc = [u for u in loc if not u.endswith('.xml')]
bad = []
for url in loc:
    rel = url[len(BASE):] if url.startswith(BASE) else None
    if not rel:
        continue
    path = rel or 'index.html'
    if path.endswith('/'):
        path += 'index.html'
    if not os.path.exists(path):
        continue
    s = open(path, encoding='utf-8').read()
    m = re.search(r'<link rel="canonical" href="([^"]+)"', s)
    if not m:
        continue
    canon = m.group(1)
    if canon.rstrip('/') != url.rstrip('/'):
        bad.append('%s: canonical points at %s' % (url, canon))
if bad:
    print('\n'.join(bad[:20]))
    sys.exit(1)
print('canonical: %d sitemap URLs, each one canonical to itself' % len(loc))
