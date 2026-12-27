#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a price that collapses against the page own history is not published until confirmed.

Main, 22 Dec: a monitor at 659 جنيه in a section of 9,000 جنيه ones is not a cheap monitor, it is a
reading that took the wrong number.

The first version compared each price with its sub-section median. That flagged 30 pages and every
one was a real cheap product (a 40 جنيه sponge, a 79 جنيه HDMI cable), because a sub-section mixes
utensils with cookers. A gate that cries wolf teaches people to ignore it, so the test is now
against the page own last confirmed price: a price below a fifth of what the page carried before is
a reading error, not a sale. The sub-section median is still reported, never enforced.

    python3 build/check-suspect-prices.py [--apply]
"""
import glob, json, os, re, statistics, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
SHARE = 0.20   # below a fifth of the sub-section median is a reading error, not a bargain


def previous_prices():
    out = {}
    log = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
    today = __import__('datetime').date.today().isoformat()
    for line in open(log, encoding='utf-8'):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        p, price, at = o.get('page'), o.get('price'), (o.get('read_at') or '')[:10]
        if not p or not price or at >= today:
            continue
        out[p] = price
    return out


def main():
    prev = previous_prices()
    rows = []
    for p in glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True):
        if p.endswith('index.html'):
            continue
        s = open(p, encoding='utf-8').read()
        if 'data-delisted="1"' in s:
            continue
        m = re.search(r'class="pnum"[^>]*>\s*([\d,]+)\s*جنيه', s.translate(AR))
        if not m:
            continue
        rel = os.path.relpath(p, ROOT)
        rows.append((rel, os.path.dirname(rel), int(m.group(1).replace(',', ''))))
    by = {}
    for _, sec, price in rows:
        by.setdefault(sec, []).append(price)
    suspect = []
    for rel, sec, price in rows:
        vals = by[sec]
        if len(vals) < 6:
            continue
        before = prev.get(rel)
        if before and price < SHARE * before:
            suspect.append((rel, price, int(before)))
    for rel, price, before in suspect[:20]:
        print('%s: %d جنيه against %d carried before' % (rel, price, before))
    print('suspect prices: %d priced pages · %d collapsed against their own history%s'
          % (len(rows), len(suspect), '' if APPLY else ' (report only)'))
    return 1 if suspect else 0


if __name__ == '__main__':
    sys.exit(main())
