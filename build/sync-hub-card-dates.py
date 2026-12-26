#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A hub card's «آخر مراجعة» is the newest date on the page it links to, and it is written here.

The card text is built when the hub is generated, so it keeps the date it had that day: after a
read round moved ten Samsung pages to 26 December, prices/index.html still showed «25 ديسمبر» on
the cards pointing at them, and the gate failed on a page nobody had edited.

Same rule as check-review-dates.py, applied instead of checked: the newest 2026 date the linked
page states.

    python3 build/sync-hub-card-dates.py [--apply]
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
     'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
DATE = re.compile(r'(\d{1,2})\s+(' + '|'.join(M) + r')\s+(20\d\d)')
CARD = re.compile(r'(<a href="([^"]+)"[\s\S]{0,600}?آخر مراجعة:\s*)(\d{1,2})(\s+(\S+)\s+(\d{4}))')


def newest(path):
    try:
        t = open(path, encoding='utf-8').read().translate(AR)
    except OSError:
        return None
    ds = [(int(y), M[m], int(d)) for d, m, y in DATE.findall(t) if m in M and int(y) == 2026]
    return max(ds) if ds else None


def main():
    changed = 0
    for hub in ('prices/index.html', 'prices/all.html'):
        if not os.path.exists(hub):
            continue
        text = open(hub, encoding='utf-8').read()
        base = os.path.dirname(hub)

        def rep(m):
            href = m.group(2)
            if href.startswith(('http', '#', 'mailto')):
                return m.group(0)
            target = os.path.normpath(os.path.join(base, href))
            if os.path.isdir(target):
                target = os.path.join(target, 'index.html')
            want = newest(target) if os.path.exists(target) else None
            if not want:
                return m.group(0)
            y, mo, d = want
            month = [k for k, v in M.items() if v == mo][0]
            if (int(m.group(3)), M.get(m.group(5)), int(m.group(6))) == (d, mo, y):
                return m.group(0)
            return '%s%d %s %d' % (m.group(1), d, month, y)

        new = CARD.sub(rep, text)
        if new != text:
            changed += 1
            print('hub card dates rewritten: %s' % hub)
            if APPLY:
                open(hub, 'w', encoding='utf-8').write(new)
    print('hub card dates: %d hub page(s)%s' % (changed, '' if APPLY else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
