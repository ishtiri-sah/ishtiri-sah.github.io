#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every card on the eight navbar category pages links to prices, not only to guides.

The navbar promises a category and the card linked a guide or a comparison, so a reader who came
for a price landed on an article. This adds one line to each card: «شوف أسعار <section>», where the
section is the one that card's own linked page points at most. A card whose page points nowhere in
prices falls back to the prices index — never a dead link.

Idempotent: the line sits inside <!--cardprice--> markers and is replaced on each run.
Run from the repo root: python3 build/cat-card-links.py [--apply]
"""
import collections
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
CATS = ['cat-%s.html' % x for x in ('care', 'storage', 'watches', 'audio',
                                    'accessories', 'kitchen', 'home', 'computer')]
OPEN, CLOSE = '<!--cardprice-->', '<!--/cardprice-->'
LABEL = {}


def section_label(sec):
    if sec in LABEL:
        return LABEL[sec]
    p = os.path.join(sec, 'index.html')
    label = sec.strip('/').split('/')[-1]
    if os.path.exists(p):
        s = open(p, encoding='utf-8').read()
        h1 = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)
        if h1:
            label = re.sub('<[^>]+>', '', h1.group(1)).strip()
    LABEL[sec] = label
    return label


def best_section(links):
    """The prices section the card's own linked pages point at most."""
    votes = collections.Counter()
    for h in links:
        t = h.split('#')[0]
        if not os.path.exists(t):
            continue
        s = open(t, encoding='utf-8', errors='ignore').read()
        for sec in re.findall(r'href="[^"]*?(prices/[a-z0-9-]+/)', s):
            votes[sec] += 1
    if votes:
        return votes.most_common(1)[0][0]
    return 'prices/'


# when a card's own page points nowhere in prices, the category's matching section is the honest
# target; a section that does not exist falls back to the prices index
CAT_SECTION = {'cat-home.html': 'prices/appliances/', 'cat-kitchen.html': 'prices/kitchen/',
               'cat-audio.html': 'prices/audio/', 'cat-storage.html': 'prices/storage/',
               'cat-watches.html': 'prices/watches/', 'cat-accessories.html': 'prices/chargers/',
               'cat-computer.html': 'prices/laptops/', 'cat-care.html': 'prices/appliances/'}


changed = 0
for f in CATS:
    if not os.path.exists(f):
        continue
    s = open(f, encoding='utf-8').read()
    out = []
    pos = 0
    for m in re.finditer(r'<article class="card">.*?</article>', s, re.S):
        card = m.group(0)
        links = [h for h in re.findall(r'href="([^"]+)"', card)
                 if not h.startswith(('http', 'mailto', '#')) and not h.startswith('prices/')]
        sec = best_section(links)
        if sec == 'prices/':
            alt = CAT_SECTION.get(f, 'prices/')
            if os.path.exists(os.path.join(alt, 'index.html')):
                sec = alt
        # a section label that already starts with «أسعار» must not get a second one:
        # that is how «شوف أسعار أسعار السماعات» reached 134 cards
        label = section_label(sec)
        if label.startswith('أسعار '):
            label = label[len('أسعار '):]
        line = OPEN + '<p class="cardprice"><a href="%s">شوف أسعار %s</a></p>' % (sec, label) + CLOSE
        if OPEN in card:
            card_new = re.sub(re.escape(OPEN) + r'.*?' + re.escape(CLOSE), line, card, flags=re.S)
        else:
            k = card.rfind('</div>')
            card_new = card[:k] + line + card[k:]
        out.append(s[pos:m.start()])
        out.append(card_new)
        pos = m.end()
    out.append(s[pos:])
    new = ''.join(out)
    if new != s:
        if APPLY:
            open(f, 'w', encoding='utf-8').write(new)
        changed += 1
print('category pages updated: %d%s' % (changed, '' if APPLY else ' [dry]'))
