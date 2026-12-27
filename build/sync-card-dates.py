#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The «آخر مراجعة» a reader sees on a card is the newest read on the page it opens.

check-review-dates.py has always known this rule and never had a writer, so after a read round
the cards went stale and the gate failed on a page nobody had touched. This is that writer: the
card takes the date of the page it links to, and every other «آخر مراجعة» on the site-wide
indexes takes the newest date the page itself states.

    python3 build/sync-card-dates.py [--apply]
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
     'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
N = {v: k for k, v in M.items()}
DATE = re.compile(r'(\d{1,2})\s+(' + '|'.join(M) + r')\s+(20\d\d)')
CARD = re.compile(r'(<a href="([^"]+)"[\s\S]{0,600}?آخر مراجعة:\s*)(\d{1,2})\s+(\S+)\s+(\d{4})')
OTHER = re.compile(r'(آخر مراجعة(?: للأسعار)?:?\s*)(\d{1,2})\s+(\S+)\s+(\d{4})')
HUBS = ('prices/index.html', 'prices/all.html')


def newest(path):
    try:
        t = open(path, encoding='utf-8').read().translate(AR)
    except OSError:
        return None
    ds = [(int(y), M[m], int(d)) for d, m, y in DATE.findall(t) if m in M and int(y) == 2026]
    return max(ds) if ds else None


def label(d):
    return '%d %s %d' % (d[2], N[d[1]], d[0])


def main():
    changed = 0
    for hub in HUBS:
        path = os.path.join(ROOT, hub)
        if not os.path.exists(path):
            continue
        text = open(path, encoding='utf-8').read()
        new = text

        def card(m):
            target = os.path.normpath(os.path.join(os.path.dirname(path), m.group(2)))
            if os.path.isdir(target):
                target = os.path.join(target, 'index.html')
            want = newest(target) if os.path.exists(target) else None
            if not want:
                return m.group(0)
            return m.group(1) + label(want)

        new = CARD.sub(card, new)
        own = newest(path)
        if own:
            spans = [(c.start(), c.end()) for c in CARD.finditer(new)]
            def other(m):
                if any(a <= m.start() < b for a, b in spans):
                    return m.group(0)
                return m.group(1) + label(own)
            new = OTHER.sub(other, new)
        if new != text:
            changed += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
    print('%s: %d hub page(s) rewritten' % ('applied' if APPLY else 'dry run', changed))
    return 0


if __name__ == '__main__':
    sys.exit(main())
