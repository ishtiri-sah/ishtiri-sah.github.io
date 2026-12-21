#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Put the stock state on the page as a spec row, from the availability recorded with the price.

A section that knows whether a product is in stock and does not say it leaves the reader
guessing, and leaves the Offer in the structured data as the only claim on the page.

    python3 build/add-availability-row.py [--apply]
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
# every section, not a hand-kept list: the list was why 194 pages had no stock row
SECTIONS = None
ROW = re.compile(r'(<table class="cmp[^"]*"><tbody>)(<tr>)')
HAS = re.compile(r'<th>التوفر</th>')
LABEL = {'in_stock': 'متوفر', 'out_of_stock': 'ناقص', 'delisted': 'اتشال من المتجر'}
# no read ever recorded a stock state: say so, do not invent one
UNKNOWN = 'مش معروف'


def history():
    out = {}
    path = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
    if not os.path.exists(path):
        return out
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except Exception:
            continue
        page, av, at = r.get('page'), r.get('available') or '', r.get('read_at') or ''
        if page and av and (page not in out or at >= out[page][0]):
            out[page] = (at, av)
    return {k: v[1] for k, v in out.items()}


def main():
    av = history()
    done = 0
    unknown = 0
    paths = sorted(__import__('glob').glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)) \
        if SECTIONS is None else [p for sec in SECTIONS
                                  for p in sorted(__import__('glob').glob(os.path.join(ROOT, 'prices', sec, '*.html')))]
    for path in paths:
            if os.path.basename(path) == 'index.html':
                continue
            s = open(path, encoding='utf-8').read()
            rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
            state = LABEL.get(av.get(rel, ''), UNKNOWN)
            # the row follows the newest read: a row written once and never refreshed says
            # «ناقص» for a product that is in stock again
            if HAS.search(s):
                old = re.search(r'<th>التوفر</th><td>([^<]*)</td>', s)
                if old and old.group(1) != state:
                    new = s[:old.start(1)] + state + s[old.end(1):]
                    done += 1
                    if APPLY:
                        open(path, 'w', encoding='utf-8').write(new)
                continue
            if state == UNKNOWN:
                unknown += 1
            new, n = ROW.subn(lambda m: m.group(1) + m.group(2) + '<th>التوفر</th><td>%s</td></tr>' % state, s, count=1)
            if not n:
                continue
            done += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
    print('availability row: %d pages %s · %d say «%s» because no read recorded a stock state'
          % (done, 'written' if APPLY else '[dry]', unknown, UNKNOWN))
    return 0


if __name__ == '__main__':
    sys.exit(main())
