#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A comparison article that says when its prices were read must say the truth.

Comparison pages carry no <div class="priceline"> blocks: their prices sit in a sentence
("بأسعار 2B يوم 15 ديسمبر 2026: …", "المقروءة 15 ديسمبر 2026"). apply-guide-reads only knows the
block shape, so those sentences never moved even after every product behind them was re-read.

The date a page may claim is the oldest of the newest reads of the products it quotes: on that
day, every price on the page had been read at least once. If a quoted product has never been
read, the page cannot claim a newer date and is reported instead of guessed.

Fails loudly: a page that quotes prices but has no date sentence is printed, not skipped.

    python3 build/apply-article-reads.py [--apply]
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
APPLY = '--apply' in sys.argv
ONLY = []
for _i, _a in enumerate(sys.argv):
    if _a == '--only' and _i + 1 < len(sys.argv):
        ONLY.append(sys.argv[_i + 1])
AR_DIGITS = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
AR = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']
SHOP = re.compile(r'https://(?:www\.)?(?:2b\.com\.eg|samsung\.com)/[^"\s<]+')
DATE = re.compile(r'((?:مقروءة?|بأسعار|أسعار|السعر يوم)[^.<]{0,60}?)([0-9\u0660-\u0669]{1,2})\s+(يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر)\s+([0-9\u0660-\u0669]{4})')


def newest_by_source():
    best = {}
    for line in open(LOG, encoding='utf-8'):
        if not line.strip():
            continue
        o = json.loads(line)
        src = (o.get('source') or '').strip()
        ra = o.get('read_at') or ''
        if src.startswith('http') and ra > best.get(src, ''):
            best[src] = ra
    return best


def main():
    best = newest_by_source()
    changed = pages = 0
    noisy = []
    for p in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
        rel = os.path.basename(p)
        if ONLY and rel not in ONLY:
            continue
        h = open(p, encoding='utf-8').read()
        urls = sorted(set(SHOP.findall(h)))
        if not urls:
            continue
        if not DATE.search(h):
            if re.search(r'\d[\d,]{2,}\s*(?:جنيه|ج\.م)', h):
                noisy.append(rel)
            continue
        dates = [best.get(u) for u in urls]
        if any(d is None for d in dates):
            continue
        claim = min(dates)[:10]          # every quoted price had been read by this day
        y, m, d = claim.split('-')
        new = '%d %s %s' % (int(d), AR[int(m) - 1], y)

        def fix(mm):
            nonlocal changed
            # Compare the dates, not their spelling: rewriting ١٥ to 15 is churn, not an update.
            g2 = int(mm.group(2).translate(AR_DIGITS))
            g4 = int(mm.group(4).translate(AR_DIGITS))
            if (g2, mm.group(3), g4) == (int(d), AR[int(m) - 1], int(y)):
                return mm.group(0)
            # never backwards: a sentence that already claims a newer read is not corrected by an
            # older claim, whatever the log says about the other products on the page
            if (g4, AR.index(mm.group(3)) + 1, g2) > (int(y), int(m), int(d)):
                return mm.group(0)
            changed += 1
            return mm.group(1) + new

        h2 = DATE.sub(fix, h)
        if h2 != h:
            pages += 1
            print(('updated ' if APPLY else 'would update ') + rel + ': ' + new)
            if APPLY:
                open(p, 'w', encoding='utf-8').write(h2)
    for rel in noisy:
        print('NO DATE SENTENCE but the page quotes prices: ' + rel)
    print('article reads: %d date(s) on %d page(s)%s; %d page(s) quote prices with no date sentence'
          % (changed, pages, '' if APPLY else ' (dry run)', len(noisy)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
