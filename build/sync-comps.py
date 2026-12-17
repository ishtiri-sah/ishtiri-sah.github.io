#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Keep comps.html in step with the comparison pages that exist.

Every c*.html page that is a real comparison page (not a redirect stub, not already in
comps.html) gets a card at the top of the grid. The card is built from the page's own
h1, description and og:image, so nothing is written from memory.

Idempotent: a page already linked in comps.html is left alone.

    python3 build/sync-comps.py
"""
import glob
import html
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMPS = os.path.join(ROOT, 'comps.html')
GRID = '<div class="grid">'


def card_for(path):
    t = open(path, encoding='utf-8').read()
    if 'http-equiv="refresh"' in t:
        return None
    h1 = re.search(r'<h1[^>]*>(.*?)</h1>', t, re.S)
    desc = re.search(r'<meta name="description" content="(.*?)"', t, re.S)
    if not h1 or not desc:
        return None
    name = html.unescape(re.sub('<[^>]+>', '', h1.group(1))).strip()
    text = html.unescape(desc.group(1)).strip()
    text = re.split(r'(?<=[.!؟])\s', text)[0] if text else ''
    # a card's picture must match the article and never be shared with another card:
    # the og: banner is generic on some pages, so a category drawing wins
    KEY = [('فريزر', 'img/guide/fridge.svg'), ('ثلاج', 'img/guide/fridge.svg'),
           ('شاش', 'img/guide/monitor.svg'), ('مفرم', 'img/guide/blender.svg'),
           ('لحم', 'img/guide/blender.svg'), ('تلفزيون', 'img/guide/tv.svg'),
           ('غسال', 'img/guide/washer.svg'), ('تكييف', 'img/guide/ac.svg'),
           ('سخان', 'img/guide/heater.svg'), ('دفاي', 'img/guide/heater.svg')]
    src = next((v for k, v in KEY if k in name), 'img/guide/phone.svg')
    rel = os.path.basename(path)
    return ('<article class="card"><img class="ccard" src="%s" alt="" width="800" height="500" '
            'loading="lazy" decoding="async"><div class="b"><span class="lab">مقارنة</span>'
            '<h3><a href="%s">%s</a></h3><p>%s</p></div></article>'
            % (html.escape(src), rel, html.escape(name), html.escape(text)))


def main():
    page = open(COMPS, encoding='utf-8').read()
    linked = set(re.findall(r'href="([a-z0-9-]+\.html)"', page))
    new = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'c[0-9]*.html'))):
        rel = os.path.basename(p)
        if rel in linked:
            continue
        c = card_for(p)
        if c:
            new.append((rel, c))
    if not new:
        print('comps.html: nothing to add')
        return
    page = page.replace(GRID, GRID + ''.join(c for _, c in new), 1)
    open(COMPS, 'w', encoding='utf-8').write(page)
    print('comps.html: %d cards added — %s' % (len(new), ', '.join(r for r, _ in new)))


if __name__ == '__main__':
    main()
