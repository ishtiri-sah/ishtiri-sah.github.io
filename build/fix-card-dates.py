#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A card's date is when its price was read, not when the page was last edited.

Main, 23 Dec: 13 home cards said «آخر تحديث 23 ديسمبر» in the header while the sentence inside
the same card said «الأسعار: مقروءة 15 ديسمبر 2026». The card claimed freshness its own text
denied. page-dates moves a page's update date on any edit; card-dates copied that date; nobody
compared the two dates inside the card.

The date a card may show is the price-read date its target page states. Both the sentence and
the header take it, so they can never disagree.

    python3 build/fix-card-dates.py [--apply]
"""
import glob
import os
import re
import sys

import dates

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
CARD = re.compile(r'<article class="(?:card|mcard)"[^>]*>.*?</article>', re.S)
LINK = re.compile(r'<h3[^>]*>.*?href="([^"]+)"', re.S)
SENT = re.compile(r'(الأسعار:\s*مقروءة?\s*)(\d{1,2}\s+\S+\s+\d{4})')
MDATE = re.compile(r'(<span class="mdate"[^>]*>آخر تحديث )([^<]*)(</span>)')
PRICE_WORDS = re.compile(r'مقروءة?|أسعار')


def price_date(text):
    """The newest price-read date the page states about itself."""
    flat = text.translate(dates.AR)
    best = None
    for m in PRICE_WORDS.finditer(flat):
        chunk = flat[m.start():m.start() + 90]
        try:
            got = dates.parse_one(chunk)
        except dates.BadDate:
            continue
        if got and (best is None or got[0] > best):
            best = got[0]
    return best


def main():
    changed = cards = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
        h = open(path, encoding='utf-8').read()
        rel = os.path.basename(path)

        def fix(m):
            nonlocal changed
            card = m.group(0)
            sm = SENT.search(card)
            if not sm:
                return card          # a card with no price sentence makes no price claim
            lm = LINK.search(card)
            if not lm:
                return card
            target = os.path.join(ROOT, lm.group(1).split('#')[0])
            if os.path.isdir(target):
                target = os.path.join(target, 'index.html')
            if not os.path.exists(target):
                return card
            d = price_date(open(target, encoding='utf-8').read())
            if not d:
                return card
            new_date = dates.fmt_ar(d)
            out = SENT.sub(lambda mm: mm.group(1) + new_date, card, count=1)
            md = MDATE.search(out)
            if md:
                out = MDATE.sub(lambda mm: mm.group(1) + new_date + mm.group(3), out, count=1)
            else:
                out = out.replace('</article>', '<span class="mdate">آخر تحديث ' + new_date +
                                  '</span></article>', 1)
            if out != card:
                changed += 1
                print('%s: %s -> %s' % (rel, lm.group(1), new_date))
            return out

        h2 = CARD.sub(fix, h)
        if APPLY and h2 != h:
            open(path, 'w', encoding='utf-8').write(h2)
    print('card dates: %d card(s) aligned with their own price sentence%s'
          % (changed, '' if APPLY else ' (dry run)'))


if __name__ == '__main__':
    main()
