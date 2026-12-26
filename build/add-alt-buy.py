#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page whose store has stopped selling it still needs a way to buy.

main, 26 Dec: A17 5G and A18 went out of stock at Samsung, and the pages became a dead end — a
reader arriving from Google could not buy anything, and the site earned nothing. The alternative
is a second store's own offer, read in a browser, with its date and its link.

Input: build/data/alt-buy.json
  {"prices/mobiles/x.html": {"store": "2B", "price": 20499, "url": "...", "note": "8/256 أزرق",
                             "read_at": "26 ديسمبر 2026", "checked": "2026-12-26T12:26"}}

Refuses a page with no unavailable notice (it is not a dead end) and is idempotent.

    python3 build/add-alt-buy.py [--apply]
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
DATA = 'build/data/alt-buy.json'
MARK = '<!--alt-buy-->'
NOTICE = '<!--unavailable-notice-->'


def main():
    if not os.path.exists(DATA):
        print('alt buy: no data file')
        return 0
    data = json.load(open(DATA, encoding='utf-8'))
    placed = 0
    for page, d in sorted(data.items()):
        if not os.path.exists(page):
            print('missing page: %s' % page)
            continue
        s = open(page, encoding='utf-8').read()
        if MARK in s:
            continue
        if NOTICE not in s:
            print('not a dead end, skipped: %s' % page)
            continue
        note = (' · ' + d['note']) if d.get('note') else ''
        block = (MARK + '<p class="altbuy" style="margin:8px 0 14px">مش متوفر عند سامسونج دلوقتي، '
                 'وموجود على <b>%s</b> بـ<b>%s جنيه</b>%s — مقروء %s. '
                 '<a href="%s" target="_blank" rel="noopener">شوفه على %s</a></p>'
                 % (d['store'], '{:,}'.format(int(d['price'])), note, d['read_at'], d['url'], d['store']))
        # the notice above says "the price below is the last one read", so the second store's
        # offer goes after the store's own price box, never between the two.
        i = s.find('class="pbx"')
        if i < 0:
            i = s.find(NOTICE)
        j = s.find('</div>', i)
        if j < 0:
            continue
        s = s[:j + 6] + block + s[j + 6:]
        placed += 1
        print('alt buy placed: %s (%s %s)' % (page, d['store'], d['price']))
        if APPLY:
            open(page, 'w', encoding='utf-8').write(s)
    print('alt buy: %d page(s)%s' % (placed, '' if APPLY else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
