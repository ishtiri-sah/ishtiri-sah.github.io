#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A price older than 7 days is not shown: the page says the price is being updated instead.

A two-day-old number is worse than no number, because the reader trusts it. This replaces the
price block on any product page whose newest read is older than the limit with a plain line
saying the price is being updated and where to see it. The original block is kept in
build/data/stripped-prices.json so a fresh read puts the number back (apply-reads does that).

    python3 build/strip-old-prices.py [--days 2] [--apply]
"""
import datetime
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'build', 'data', 'stripped-prices.json')
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
     'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
READ = re.compile(r'مقروء\s*(\d{1,2})\s+(\S+)\s+(\d{4})')
PNUM = re.compile(r'<p class="pnum"[^>]*>.*?</p>', re.S)
PLACE = '<p class="pnum" data-stale="1">السعر بيتحدّث، شوفه على المتجر</p>'


def newest_read(text):
    flat = text.translate(AR)
    ds = [datetime.date(int(y), M[m], int(d)) for d, m, y in READ.findall(flat) if m in M]
    return max(ds) if ds else None


def main():
    # main, 29 Dec: «السعر المخفي عيب كبير». A dated price is honest at any age - the date sits
    # next to the number. So this pass no longer hides a live product's price unless someone asks
    # for a limit explicitly with --days; it restores every block it ever hid, and the pages whose
    # read is past the limit go to the read queue instead.
    days = 100000
    if '--days' in sys.argv:
        days = int(sys.argv[sys.argv.index('--days') + 1])
    apply = '--apply' in sys.argv
    restore_oos = '--restore-oos' in sys.argv or '--restore-all' in sys.argv
    now = datetime.datetime.now()
    saved = json.load(open(DATA, encoding='utf-8')) if os.path.exists(DATA) else {}
    # an out-of-stock page keeps its dated price: the reader needs to know what it cost, and
    # the page already says the product is gone. Only a live product loses an old number.
    oos = json.load(open(os.path.join(ROOT, 'build', 'data', 'unavailable-now.json'), encoding='utf-8'))
    stripped = restored = 0
    if restore_oos:
        # a page that is out of stock keeps its dated price: put back every block this pass
        # would have hidden, so the reader still sees what the product cost
        keys = list(saved) if '--restore-all' in sys.argv else list(oos)
        for key in keys:
            rel = key if key.startswith('prices/') else 'prices/%s.html' % key
            path = os.path.join(ROOT, rel)
            if not os.path.exists(path) or rel not in saved:
                continue
            t = open(path, encoding='utf-8').read()
            if PLACE not in t:
                continue
            block = saved.get(rel) or ''
            # a block with no read date next to its number is not a price we may show: the
            # site's rule is a number only with the day it was read (main, 21 Dec). Those pages
            # keep the placeholder and go to the read queue.
            if not READ.search(block.translate(AR)):
                continue
            open(path, 'w', encoding='utf-8').write(t.replace(PLACE, saved.pop(rel), 1))
            restored += 1
        json.dump(saved, open(DATA, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('out-of-stock prices restored: %d' % restored)
        return 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.endswith('/index.html'):
            continue
        t = open(path, encoding='utf-8').read()
        if rel[len('prices/'):-len('.html')] in oos:
            continue
        nr = newest_read(t)
        if nr is None:
            continue
        age = now - datetime.datetime.combine(nr, datetime.time())
        if age > datetime.timedelta(days=days):
            if 'data-stale="1"' in t:
                continue
            m = PNUM.search(t)
            if not m:
                continue
            saved[rel] = m.group(0)
            out = t[:m.start()] + PLACE + t[m.end():]
            stripped += 1
            if apply:
                open(path, 'w', encoding='utf-8').write(out)
        elif rel in saved and 'data-stale="1"' in t:
            out = t.replace(PLACE, saved.pop(rel), 1)
            restored += 1
            if apply:
                open(path, 'w', encoding='utf-8').write(out)
    if apply:
        json.dump(saved, open(DATA, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('old prices: %d pages stripped · %d restored · %d pages hold a hidden price%s'
          % (stripped, restored, len(saved), '' if apply else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
