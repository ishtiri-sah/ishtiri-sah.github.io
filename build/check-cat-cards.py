#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A card on a navbar category page must lead somewhere inside prices, and nothing there may 404.

The navbar sold eight categories whose cards only opened guides: the reader who came for a price
got an article. This checks every card on the eight pages for a link into prices/, and checks that
every internal link on those pages resolves to a file that exists. Exit 1 on a breach.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
CATS = ['cat-%s.html' % x for x in ('care', 'storage', 'watches', 'audio',
                                    'accessories', 'kitchen', 'home', 'computer')]
bad = []
cards = 0
for f in CATS:
    if not os.path.exists(f):
        continue
    s = open(f, encoding='utf-8').read()
    for card in re.findall(r'<article class="card">.*?</article>', s, re.S):
        cards += 1
        hrefs = re.findall(r'href="([^"]+)"', card)
        if not any(h.startswith('prices/') for h in hrefs):
            title = re.search(r'<h3[^>]*>(.*?)</h3>', card, re.S)
            bad.append('%s: card without a prices link — %s'
                       % (f, re.sub('<[^>]+>', '', title.group(1))[:50] if title else '?'))
    for h in re.findall(r'href="([^"]+)"', s):
        if h.startswith(('http', 'mailto', '#', 'tel')):
            continue
        raw = h.split('#')[0].split('?')[0]
        t = os.path.normpath(raw.lstrip('/') if raw.startswith('/') else raw)
        if not os.path.exists(t) and not os.path.exists(os.path.join(t, 'index.html')):
            bad.append('%s: link goes nowhere — %s' % (f, h))
if bad:
    print('\n'.join(bad[:30]))
    sys.exit(1)
print('category cards: %d on %d pages, every card links into prices and no link is dead'
      % (cards, len(CATS)))
