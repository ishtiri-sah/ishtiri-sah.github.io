#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A hub card's «آخر مراجعة» date must be the date of the page it links to.

main, 2 Jan 2027: six cards on prices/index.html said «آخر مراجعة 31 ديسمبر 2026» while the pages
they link to said ٢٥ ديسمبر. build-prices.py writes the cards early from the newest read it has,
and the pages' own dates are settled later in the build — so the card keeps a date the page it
points at never carries. This pass runs last and copies each linked page's own date into its card.

    python3 build/sync-card-dates.py [--apply]
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
DAY = r'\d{1,2}\s+(?:يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر)\s+\d{4}'
CARD = re.compile(r'(<article class="card".*?</article>)', re.S)
HREF = re.compile(r'href="([^"]+)"')
LINE = re.compile(r'آخر مراجعة للأسعار:\s*(' + DAY + r')')
CARD_DATE = re.compile(r'آخر مراجعة\s*(' + DAY + r')')


def main():
    hub = os.path.join(ROOT, 'prices', 'index.html')
    text = open(hub, encoding='utf-8').read()
    changed = 0
    for block in CARD.findall(text):
        m = HREF.search(block)
        if not m:
            continue
        target = m.group(1).split('#')[0]
        if not target.endswith(('.html', '/')):
            continue
        path = os.path.join(ROOT, 'prices', target)
        if os.path.isdir(path):
            path = os.path.join(path, 'index.html')
        if not os.path.exists(path):
            continue
        page = open(path, encoding='utf-8', errors='ignore').read()
        lm = LINE.search(page)
        if not lm:
            continue
        want = lm.group(1)
        cm = CARD_DATE.search(block)
        if not cm or cm.group(1) == want:
            continue
        fixed = CARD_DATE.sub('آخر مراجعة ' + want, block, count=1)
        text = text.replace(block, fixed, 1)
        changed += 1
        print('%s: card date %s -> %s' % (target, cm.group(1), want))
    print('card dates synced: %d%s' % (changed, '' if APPLY else ' [dry]'))
    if APPLY and changed:
        open(hub, 'w', encoding='utf-8').write(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
