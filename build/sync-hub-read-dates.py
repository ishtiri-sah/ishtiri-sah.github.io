#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A hub card quotes the date its page's price was read. Keep that date true.

The category hubs list their guides with a line like «الأسعار: مقروءة 15 ديسمبر 2026 من صفحات المنتج».
The guide behind the card is re-read every round, so the hub's date goes stale while the page it
describes is fresh - a hub saying 15 December next to a page read on 25 December.

    python3 build/sync-hub-read-dates.py [--apply]
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
AR = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
      'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
D = re.compile(r'(\d{1,2})\s+(' + '|'.join(AR) + r')\s+(20\d\d)')
CARD = re.compile(r'<h3><a href="([^"]+\.html)">.*?(?=<h3><a href=|</section>|$)', re.S)


def newest(path):
    try:
        t = open(path, encoding='utf-8').read()
    except OSError:
        return None
    ds = []
    for d, m, y in D.findall(t):
        try:
            ds.append((int(y), AR[m], int(d)))
        except KeyError:
            pass
    return max(ds) if ds else None


def main():
    changed = 0
    for hub in sorted(glob.glob('cat-*.html')):
        t = open(hub, encoding='utf-8').read()
        out, last = [], 0
        for m in CARD.finditer(t):
            target = m.group(1)
            n = newest(target)
            if not n:
                continue
            seg = m.group(0)
            d = D.search(seg)
            if not d:
                continue
            cur = (int(d.group(3)), AR[d.group(2)], int(d.group(1)))
            if cur >= n:
                continue
            new = '%d %s %d' % (n[2], [k for k, v in AR.items() if v == n[1]][0], n[0])
            # a card can name the date twice (the line and its sentence); both must move together
            fixed = seg.replace(d.group(0), new)
            out.append((m.start(), m.end(), fixed))
        if not out:
            continue
        for start, end, fixed in reversed(out):
            t = t[:start] + fixed + t[end:]
        changed += len(out)
        print('%s: %d card date(s) refreshed' % (hub, len(out)))
        if APPLY:
            open(hub, 'w', encoding='utf-8').write(t)
    print('hub read dates: %d card(s) %s' % (changed, 'updated' if APPLY else '(dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
