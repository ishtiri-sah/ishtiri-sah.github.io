#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Report and enforce the internal link graph.

Two rules, because both were real failures on this site:
  * every comparison page needs at least 3 distinct pages linking to it — a comparison that only
    comps.html points at is one hop from the strongest page and no hops from the products it is about;
  * every product page needs a link from its own section index — that is the page Google reaches
    first, and a product the index does not list is reachable only through the sitemap.

Exit 1 on a breach. Also prints the headline count the reports quote.
"""
import glob
import os
import re
import sys
import collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
files = set(glob.glob('**/*.html', recursive=True))


def resolve(page, href):
    href = href.split('#')[0].split('?')[0]
    if not href or href.startswith(('http', 'mailto', 'tel', 'javascript', '#')):
        return None
    t = href.lstrip('/') if href.startswith('/') else os.path.join(os.path.dirname(page), href)
    t = os.path.normpath(t)
    if t.endswith('/') or os.path.isdir(t):
        t = os.path.join(t, 'index.html')
    return t


inn = collections.defaultdict(set)
for p in files:
    s = open(p, encoding='utf-8', errors='ignore').read()
    for href in set(re.findall(r'href="([^"]+)"', s)):
        t = resolve(p, href)
        if t and t in files and t != p:
            inn[t].add(p)


def is_stub(p):
    head = open(p, encoding='utf-8', errors='ignore').read()[:1500]
    return 'http-equiv="refresh"' in head


bad = []
comps = [f for f in files if re.fullmatch(r'c\d+\.html', os.path.basename(f)) and not is_stub(f)]
for c in comps:
    if len(inn[c]) < 3:
        bad.append('%s: comparison with %d inbound' % (c, len(inn[c])))
for p in sorted(files):
    if not p.startswith('prices/') or os.path.basename(p) == 'index.html' or is_stub(p):
        continue
    idx = os.path.join(os.path.dirname(p), 'index.html')
    if idx in files and idx not in inn[p]:
        bad.append('%s: not linked from %s' % (p, idx))
    if not inn[p]:
        bad.append('%s: no inbound link at all' % p)

live = [f for f in files if not is_stub(f) and f != '404.html']
three = sum(1 for f in live if len(inn[f]) >= 3)
print('inbound: %d of %d crawlable pages have 3+ inbound · %d comparisons all have 3+'
      % (three, len(live), len(comps)) if not bad else 'inbound: %d of %d pages have 3+ inbound' % (three, len(live)))
if bad:
    print('\n'.join(bad[:40]))
    sys.exit(1)
