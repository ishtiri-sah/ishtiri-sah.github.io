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
SECTIONS = ['kitchen', 'kitchen-tools', 'shoes', 'toys', 'sport', 'beauty', 'baby', 'furniture']
ROW = re.compile(r'(<table class="cmp[^"]*"><tbody>)(<tr>)')
HAS = re.compile(r'<th>التوفر</th>')
LABEL = {'in_stock': 'متوفر', 'out_of_stock': 'ناقص', 'delisted': 'اتشال من المتجر'}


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
    for sec in SECTIONS:
        for path in sorted(__import__('glob').glob(os.path.join(ROOT, 'prices', sec, '*.html'))):
            if os.path.basename(path) == 'index.html':
                continue
            s = open(path, encoding='utf-8').read()
            if HAS.search(s):
                continue
            rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
            state = LABEL.get(av.get(rel, ''))
            if not state:
                continue
            new, n = ROW.subn(lambda m: m.group(1) + m.group(2) + '<th>التوفر</th><td>%s</td></tr>' % state, s, count=1)
            if not n:
                continue
            done += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
    print('availability row: %d pages %s' % (done, 'written' if APPLY else '[dry]'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
