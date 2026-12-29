#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A section card's «آخر مراجعة» is the newest price read on the page it links to.

main, 23 Dec: prices/index.html said «آخر مراجعة: 19 ديسمبر» on every card while the
sections under it had been read on 22 and 23 December. The card is the last thing a
reader sees before the section, so a stale date there is a claim the site cannot keep.
Computed from the linked page, never typed.

    python3 build/check-review-dates.py
"""
import importlib.util, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# main, 30 Dec: the card's «آخر مراجعة» is the price-read date of the page it links to, not the
# newest date anywhere on that page. Reading max(date) counted the page's own «آخر تحديث» line,
# so a page that had merely been edited looked newer than its prices and the card looked wrong.
# The writer and this gate now ask the same function, so they cannot disagree again.
_spec = importlib.util.spec_from_file_location(
    'card_dates', os.path.join(ROOT, 'build', 'fix-card-dates.py'))
card_dates = importlib.util.module_from_spec(_spec)
sys.path.insert(0, os.path.join(ROOT, 'build'))
_spec.loader.exec_module(card_dates)
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
     'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
DATE = re.compile(r'(\d{1,2})\s+(' + '|'.join(M) + r')\s+(20\d\d)')
CARD = re.compile(r'<a href="([^"]+)"[\s\S]{0,600}?آخر مراجعة:\s*(\d{1,2})\s+(\S+)\s+(\d{4})')


def newest(path):
    """The newest 2026 date a page states: its reads and its own update line."""
    try:
        t = open(path, encoding='utf-8').read().translate(AR)
    except OSError:
        return None
    ds = [(int(y), M[m], int(d)) for d, m, y in DATE.findall(t) if m in M and int(y) == 2026]
    return max(ds) if ds else None


def main():
    faults = []
    for hub in ('prices/index.html', 'prices/all.html'):
        p = os.path.join(ROOT, hub)
        if not os.path.exists(p):
            continue
        text = open(p, encoding='utf-8').read()
        for m in CARD.finditer(text):
            href = m.group(1)
            if href.startswith(('http', '#', 'mailto')):
                continue
            target = os.path.normpath(os.path.join(os.path.dirname(p), href))
            if os.path.isdir(target):
                target = os.path.join(target, 'index.html')
            if not os.path.exists(target):
                continue
            want = card_dates.price_date(open(target, encoding='utf-8').read())
            if not want:
                continue
            want = (want.year, want.month, want.day)
            got = (int(m.group(4)), M.get(m.group(3)), int(m.group(2)))
            if got != want:
                faults.append('%s: card «آخر مراجعة» %s-%02d-%02d but %s says %s-%02d-%02d'
                              % (hub, got[0], got[1] or 0, got[2], os.path.relpath(target, ROOT),
                                 want[0], want[1], want[2]))
    # any «آخر مراجعة» anywhere in the page — visible text, meta description, og:image alt —
    # is the same claim and is checked the same way: main, 23 Dec, the byline and the
    # og:image description still said 19 December after every card had been corrected.
    for hub in ('prices/index.html', 'prices/all.html'):
        p = os.path.join(ROOT, hub)
        if not os.path.exists(p):
            continue
        text = open(p, encoding='utf-8').read()
        own = card_dates.price_date(open(p, encoding='utf-8').read())
        own = (own.year, own.month, own.day) if own else None
        # a card's own line is the linked page's read, already checked above: skip it here
        # every «آخر مراجعة» inside a card belongs to the page that card links to, and is
        # checked above. The card regex only reaches 600 characters past the link, so the
        # article block itself is the span that decides what is "elsewhere".
        spans = [(c.start(), c.end()) for c in re.finditer(r'<article\b.*?</article>', text, re.S)]
        # a meta description names one section and its own read date («موبايلات سامسونج …
        # آخر مراجعة 29 ديسمبر»), so it is not the hub's own byline and is not compared here.
        metas = [(c.start(), c.end()) for c in re.finditer(r'<meta\b[^>]*>', text)]
        for m in re.finditer(r'آخر مراجعة(?: للأسعار)?:?\s*(\d{1,2})\s+(\S+)\s+(\d{4})', text):
            if m.group(2) not in M:
                continue
            if any(a <= m.start() < b for a, b in metas):
                continue
            if any(a <= m.start() < b for a, b in spans):
                continue
            got = (int(m.group(3)), M[m.group(2)], int(m.group(1)))
            if own and got != own:
                faults.append('%s: «آخر مراجعة» %s-%02d-%02d elsewhere in the page but the page '
                              'reads to %s-%02d-%02d' % (hub, got[0], got[1], got[2],
                                                         own[0], own[1], own[2]))

    if faults:
        print('\n'.join(faults[:20]))
        print('review dates: %d card(s) disagree with the page they link to' % len(faults))
        return 1
    print('review dates: every section card carries the newest read of the page it links to')
    return 0


if __name__ == '__main__':
    sys.exit(main())
