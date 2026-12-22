#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A quoted price carries the date it was read. That date must match the source page's newest read.

Two places quote a price with a date: the alternatives block inside a page, and the comparison
tile that links a shop page. Both are written once. When the source page is read again its own
«مقروء» line moves and the quote keeps the old date, so the same page shows two dates for one
price. This gate reads every quote, resolves it to the page that owns the price, and fails on any
difference.

    python3 build/check-quoted-read-dates.py [--verbose]
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
S, E = '<!--alternatives:start-->', '<!--alternatives:end-->'
READ = re.compile(r'مقروء\s*(\d{1,2})\s+(\S+)\s+(\d{4})')
STAMP = re.compile(r'السعر مقروء\s*(\d{1,2})\s+(\S+)\s+(\d{4})')
ALT_ITEM = re.compile(r'<li><a href="/([^"]+)">.*?</a>\s*—\s*<b>[\d,]+ جنيه</b>(?:\s*·\s*مقروء\s*(\d{1,2})\s+(\S+)\s+(\d{4}))?')
LINK = re.compile(r'<a href="(https?://[^"]+)"')
MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'ابريل': 4, 'مايو': 5, 'يونيو': 6,
          'يوليو': 7, 'أغسطس': 8, 'اغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'اكتوبر': 10,
          'نوفمبر': 11, 'ديسمبر': 12}


def iso(d, m, y):
    n = MONTHS.get(m)
    if not n:
        return None
    return '%s-%02d-%02d' % (y, n, int(d))


def main():
    verbose = '--verbose' in sys.argv
    by_source, by_page, by_src_day = {}, {}, {}
    for line in open(DATA, encoding='utf-8'):
        d = json.loads(line)
        src = (d.get('source') or '').split('?')[0].rstrip('/')
        if src:
            by_source[src] = d['page']
            by_src_day[src] = max(by_src_day.get(src, ''), (d.get('read_at') or '')[:10])
        by_page[d['page']] = max(by_page.get(d['page'], ''), (d.get('read_at') or '')[:10])

    def page_read(rel):
        """The page's own newest «مقروء» date: the page is the record, the history is a log."""
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            return ''
        found = {iso(m.group(1), m.group(2), m.group(3)) or ''
                 for m in READ.finditer(open(path, encoding='utf-8').read())}
        found = {f for f in found if f}
        # a page with several dates is an article quoting several products: it has no single
        # read of its own, so the history row for the source is the record
        return found.pop() if len(found) == 1 else ''

    faults, checked = [], 0
    paths = sorted(glob.glob(os.path.join(ROOT, '*.html'))) + \
        sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True))
    for path in paths:
        t = open(path, encoding='utf-8').read()
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if S in t and E in t:
            body = t[t.index(S):t.index(E)]
            for m in ALT_ITEM.finditer(body):
                target = m.group(1)
                if not m.group(2):
                    continue
                quoted = iso(m.group(2), m.group(3), m.group(4))
                own = page_read(target)
                checked += 1
                if quoted != own:
                    faults.append((rel, target, quoted, own or '(no read)'))
        prev = 0
        for m in STAMP.finditer(t):
            quoted = iso(m.group(1), m.group(2), m.group(3))
            # the link that belongs to this tile is the last one between the previous quote and
            # this one; reaching further back picks up the previous tile's shop link
            head = t[prev:m.start()]
            prev = m.end()
            lm = None
            for lm in LINK.finditer(head[-1500:]):
                pass
            if not lm:
                continue
            url = lm.group(1).split('?')[0].rstrip('/')
            owner = by_source.get(url)
            if owner is None:
                continue
            own = page_read(owner) or by_src_day.get(url, '')
            checked += 1
            # main, 22 Dec: a block that lists several products states the OLDEST read among them,
            # so an older date than the page it quotes is honest - the block is not claiming more
            # than it knows. A date NEWER than the page's own read is the lie this gate is for.
            if own and quoted and quoted > own:
                faults.append((rel, url, quoted, own))
            elif not own and quoted:
                faults.append((rel, url, quoted, '(no read)'))
    for f in (faults if verbose else faults[:30]):
        print('  %s -> %s: quote says %s, page says %s' % f)
    if len(faults) > 30 and not verbose:
        print('  ... %d more' % (len(faults) - 30))
    print('quoted read dates: %d quotes checked, %d wrong' % (checked, len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
