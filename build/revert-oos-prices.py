#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""An out-of-stock page keeps the price it had before, not the price read while it was out of stock.

The price of something the store has stopped selling is not a price: it can be the last unit at any
number, a different offer, or a page error. So the dated price already on the page stays and only
the availability line moves. This walks every page in unavailable-now.json, finds its last read
before today, and puts that price and date back.

    python3 build/revert-oos-prices.py [--apply]
"""
import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
DATA = os.path.join(ROOT, 'build', 'data', 'unavailable-now.json')
M = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر',
     'أكتوبر', 'نوفمبر', 'ديسمبر']
PNUM = re.compile(r'(<p class="pnum"[^>]*>)\s*([\d,]+)\s*جنيه')


def main():
    apply = '--apply' in sys.argv
    today = datetime.date.today()
    last = {}
    for line in open(LOG, encoding='utf-8'):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        d = o['read_at'][:10]
        if d >= today.isoformat():
            continue
        if o['page'] not in last or last[o['page']]['read_at'] < o['read_at']:
            last[o['page']] = o
    un = json.load(open(DATA, encoding='utf-8'))
    fixed = 0
    for key in un:
        page = 'prices/' + key + '.html'
        path = os.path.join(ROOT, page)
        if not os.path.exists(path) or page not in last:
            continue
        old = last[page]
        t = open(path, encoding='utf-8').read()
        m = PNUM.search(t)
        if not m:
            continue
        cur = int(m.group(2).replace(',', ''))
        src = re.search(r'<p class="psrc">([^<]*)', t)
        src_txt = src.group(1) if src else ''
        if cur == old['price'] and '{:,} جنيه'.format(old['price']) in src_txt:
            continue
        out = t[:m.start()] + m.group(1) + '{:,} جنيه'.format(old['price']) + t[m.end():]
        # the date on the source line goes back with the price it belongs to
        d = datetime.date.fromisoformat(old['read_at'][:10])
        out = re.sub(r'(مقروء\s*)\d{1,2}\s+\S+\s+\d{4}',
                     lambda mm: mm.group(1) + '%d %s %d' % (d.day, M[d.month - 1], d.year),
                     out, count=1)
        # the source line carries the price too: two numbers on one page is the defect itself
        if src:
            new_src = re.sub(r'[\d,]+\s*جنيه', '{:,} جنيه'.format(old['price']), src_txt, count=1)
            out = out[:src.start(1)] + new_src + out[src.end(1):]
        fixed += 1
        if apply:
            open(path, 'w', encoding='utf-8').write(out)
    print('out-of-stock prices put back: %d pages%s' % (fixed, '' if apply else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
