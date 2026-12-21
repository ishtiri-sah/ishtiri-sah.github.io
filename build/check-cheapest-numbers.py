#!/usr/bin/env python3
"""A page that says «أرخص واحد بـ18,350» must not be naming a number that isn't the cheapest it shows.

Reads the prices the page itself publishes (data-price, put there by add-price-attrs.py) and checks
every «أرخص … بـN جنيه» / «أغلى … بـN جنيه» claim: a number that is one of the page's own prices
has to be the lowest (cheapest) or highest (dearest) of them. A number that is none of the page's
prices is a difference between two models, not a price, so it is counted and not judged.
Exit 1 on a fault.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRICE = re.compile(r'data-price="(\d+)"')
CLAIM = re.compile(r'(أرخص|أغلى)[^<>{}\n]{0,60}?(?:بـ|ب)\s*([\d,]+)\s*جنيه')


def main():
    pages = claims = judged = skipped = 0
    faults = []
    for dirpath, _, names in os.walk(ROOT):
        if '/.git' in dirpath or '/build' in dirpath:
            continue
        for n in names:
            if not n.endswith('.html'):
                continue
            p = os.path.join(dirpath, n)
            t = open(p, encoding='utf-8').read()
            prices = {int(x) for x in PRICE.findall(t)}
            if len(prices) < 2:
                continue
            pages += 1
            rel = os.path.relpath(p, ROOT)
            for m in CLAIM.finditer(t):
                claims += 1
                num = int(m.group(2).replace(',', ''))
                if num not in prices:
                    skipped += 1
                    continue
                judged += 1
                want = min(prices) if m.group(1) == 'أرخص' else max(prices)
                if num != want:
                    faults.append('%s: «%s» says %s but the %s price on the page is %s'
                                  % (rel, m.group(0)[:60], '{:,}'.format(num),
                                     'cheapest' if m.group(1) == 'أرخص' else 'dearest',
                                     '{:,}'.format(want)))
    for f in faults[:20]:
        print(' ', f)
    print('cheapest numbers: %d pages with prices · %d claims · %d judged · %d are differences · %d faults'
          % (pages, claims, judged, skipped, len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
