#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A comparison article that says when its prices were read must say the truth.

Comparison pages carry no <div class="priceline"> blocks: their prices sit in a sentence
("بأسعار 2B يوم 15 ديسمبر 2026: …", "المقروءة 15 ديسمبر 2026") and in the search snippet, which is
the same sentence in the <meta>. apply-guide-reads only knows the block shape, so those sentences
never moved even after every product behind them was re-read. Main, 23 Dec: the description is
generated from a source that does not follow the reads — so this writer and the gate now share one
definition of the date a page may claim (build/readdates.py).

The date a page may claim is the oldest of the newest reads of the products it quotes: on that
day, every price on the page had been read at least once. If a quoted product has never been
read, the page cannot claim a newer date and is reported instead of guessed.

--check turns the writer into a gate: it changes nothing and fails when a page is out of date.
Fails loudly: a page that quotes prices but has no date sentence is printed, not skipped.

    python3 build/apply-article-reads.py [--apply | --check] [--only c55.html]
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from readdates import (AR, AR_DIGITS, DATE, claim, claim_text,  # noqa: E402
                       newest_by_source)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
CHECK = '--check' in sys.argv
ONLY = []
for _i, _a in enumerate(sys.argv):
    if _a == '--only' and _i + 1 < len(sys.argv):
        ONLY.append(sys.argv[_i + 1])
PRICE = re.compile(r'\d[\d,]{2,}\s*(?:جنيه|ج\.م)')
# the HTML sitemap's numbers are the titles of the pages it lists, not a claim of its own
SKIP = {'sitemap.html'}


def main():
    best = newest_by_source()
    changed = pages = 0
    noisy = []
    for p in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
        rel = os.path.basename(p)
        if (ONLY and rel not in ONLY) or rel in SKIP:
            continue
        h = open(p, encoding='utf-8').read()
        if not DATE.search(h):
            if PRICE.search(h):
                noisy.append(rel)
            continue
        want, missing = claim(h, best)
        if want is None:
            if missing:
                print('NO READ for a quoted product, date left alone: %s (%d url(s))'
                      % (rel, len(missing)))
            continue
        new = claim_text(want)
        y, m, d = want.split('-')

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
    if CHECK:
        return 1 if (changed or noisy) else 0
    return 0


if __name__ == '__main__':
    sys.exit(main())
