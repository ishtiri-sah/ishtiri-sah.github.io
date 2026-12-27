#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The cheapest, dearest and middle lines on a hub are computed from its own rows, never typed.

A row's price moves and the sentence above the table keeps the old number, so one page shows two
prices for one model. This recomputes the three lines from the rows that are on the page, using the
same reading of a row the gate uses, and writes them back.

    python3 build/fix-hub-lines.py [--apply]
"""
import glob
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRFULL = re.compile(r'<tr\b([^>]*)>(.*?)</tr>', re.S)
DP = re.compile(r'data-p="(\d+)"')
DN = re.compile(r'data-n="([^"]*)"')
NUM = r'([\d,]+)'
CHEAP = re.compile(r'(أرخص موديل:.*?بسعر\s*)' + NUM)
DEAR = re.compile(r'(أغلى موديل:.*?بسعر\s*)' + NUM)
MEDIAN = re.compile(r'(نص المدى:\s*)' + NUM)
PRICE = re.compile(r'[\d,]+\s*جنيه')


def rows_of(text):
    out, seen = [], set()
    for attrs, body in TRFULL.findall(text):
        href = re.search(r'<a href="([^"#]+\.html)"', body)
        key = href.group(1) if href else body[:80]
        if key in seen:
            continue
        seen.add(key)
        mp = DP.search(attrs)
        if mp:
            out.append(int(mp.group(1)))
            continue
        mprice = re.search(r'class="num">\s*' + NUM, body)
        if mprice:
            out.append(int(mprice.group(1).replace(',', '')))
    return out


def main():
    apply = '--apply' in sys.argv
    changed = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', 'index.html'), recursive=True)):
        t = open(path, encoding='utf-8').read()
        if 'نص المدى' not in t and 'أرخص موديل' not in t:
            continue
        vals = rows_of(t)
        if not vals:
            continue
        srt = sorted(vals)
        mid = srt[len(srt) // 2] if len(srt) % 2 else (srt[len(srt) // 2 - 1] + srt[len(srt) // 2]) // 2
        lo, hi = min(vals), max(vals)
        new = CHEAP.sub(lambda m: m.group(1) + format(lo, ','), t)
        new = DEAR.sub(lambda m: m.group(1) + format(hi, ','), new)
        new = MEDIAN.sub(lambda m: m.group(1) + format(mid, ','), new)
        # every price in the line moves together: a line that says "بسعر 8,499 عند 36"
        # contradicts itself, and replacing only the first number leaves the lie behind
        for marker, val in (('أرخص موديل', lo), ('أغلى موديل', hi), ('نص المدى', mid)):
            new = re.sub(marker + r'[^<\n]*',
                         lambda m, v=val: PRICE.sub(format(v, ',') + ' جنيه', m.group(0)),
                         new)
        if new != t:
            changed += 1
            if apply:
                tmp = path + '.tmp'
                with open(tmp, 'w', encoding='utf-8') as fh:
                    fh.write(new)
                os.replace(tmp, path)
    print('hub lines recomputed: %d pages%s' % (changed, '' if apply else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
