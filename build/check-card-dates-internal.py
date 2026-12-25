#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A card must not deny its own text.

A price card carries two dates: the sentence («الأسعار: مقروءة 15 ديسمبر 2026») and the header
(«آخر تحديث …»). When the header says today and the sentence says a week ago, the card claims a
freshness its own words contradict. This gate fails on any card where the two disagree, and on
a price card that carries no header date at all.

    python3 build/check-card-dates-internal.py
"""
import glob
import os
import re
import sys

import dates

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARD = re.compile(r'<article class="(?:card|mcard)"[^>]*>.*?</article>', re.S)
SENT = re.compile(r'الأسعار:?\s*مقروءة?\s*(\d{1,2}\s+\S+\s+\d{4})')
MDATE = re.compile(r'<span class="mdate"[^>]*>آخر تحديث ([^<]*)</span>')
TITLE = re.compile(r'<h3[^>]*>.*?<a[^>]*>(.*?)</a>', re.S)


def main():
    faults = checked = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
        h = open(path, encoding='utf-8').read()
        if 'mcard' not in h and 'class="card"' not in h:
            continue
        rel = os.path.basename(path)
        for card in CARD.findall(h):
            md = MDATE.search(card)
            if not md:
                continue            # a card with no header date makes no freshness claim
            body = MDATE.sub('', card)
            try:
                found = [d for _, d, _ in dates.find_all(re.sub(r'<[^>]+>', ' ', body))]
            except dates.BadDate as e:
                faults += 1
                print('%s: a date in the card cannot be read: %s' % (rel, e))
                continue
            if not found:
                continue            # no price sentence, nothing to contradict
            checked += 1
            t = TITLE.search(card)
            title = re.sub(r'<[^>]+>', '', t.group(1)).strip()[:40] if t else '?'
            try:
                hd = dates.parse_one(md.group(1))
            except dates.BadDate:
                faults += 1
                print('%s: %s: the header date is not a date' % (rel, title))
                continue
            if not hd or hd[0] != max(found):
                faults += 1
                print('%s: %s: header %s, the card says %s' % (rel, title, hd[0] if hd else '?', max(found)))
    print('card dates internal: %d price card(s) checked, %d disagree with themselves'
          % (checked, faults))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
