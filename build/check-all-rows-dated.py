#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: every price in the all-products list carries the date it was read.

Main, 23 Dec: the line above that list promises «كل واحد جنبه آخر سعر قريناه وتاريخه» and no row
carried a date — 1,230 prices with nothing saying when they were read. The promise is the rule the
whole site is built on, so the row has to carry it, and this gate reads the row and the read that
produced it, not just the presence of a date.

    python3 build/check-all-rows-dated.py
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
ALL = os.path.join(ROOT, 'prices', 'all.html')
AR_MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس',
             'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']
ROW = re.compile(r'<li><a href="([^"]*)">.*?</li>', re.S)
PRICE = re.compile(r'<b>[^<]*</b>')
DATE = re.compile(r'class="rd">مقروء\s+(\d{1,2})\s+(' + '|'.join(AR_MONTHS) + r')\s+(\d{4})')


def newest_read_by_page():
    out = {}
    with open(LOG, encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            try:
                o = json.loads(line)
            except ValueError:
                continue
            page = o.get('page') or ''
            if not page.startswith('prices/') or o.get('price') in (None, ''):
                continue
            if page not in out or o['read_at'] > out[page]['read_at']:
                out[page] = o
    return out


def claim_of(rec):
    try:
        y, m, d = rec['read_at'][:10].split('-')
        return (int(y), int(m), int(d))
    except (KeyError, ValueError, TypeError):
        return None


def main():
    if not os.path.exists(ALL):
        print('all rows dated: prices/all.html is missing')
        return 1
    reads = newest_read_by_page()
    html = open(ALL, encoding='utf-8').read()
    faults = []
    priced = 0
    for href, row in ((m.group(1), m.group(0)) for m in ROW.finditer(html)):
        if not PRICE.search(row):
            continue
        priced += 1
        page = 'prices/' + href
        got = DATE.search(row)
        want = claim_of(reads.get(page, {}))
        if not got:
            faults.append('%s: a price with no read date next to it' % page)
            continue
        if want is None:
            faults.append('%s: a date on the row, but the page has no read in the log' % page)
            continue
        have = (int(got.group(3)), AR_MONTHS.index(got.group(2)) + 1, int(got.group(1)))
        if have != want:
            faults.append('%s: the row says %s, the newest read is %s' % (page, have, want))
    if faults:
        print('all rows dated: %d fault(s) on %d priced row(s)' % (len(faults), priced))
        for f in faults[:12]:
            print('  ' + f)
        return 1
    print('all rows dated: %d priced row(s), every one carries the date of the read behind it'
          % priced)
    return 0


if __name__ == '__main__':
    sys.exit(main())
