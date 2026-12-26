#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The section answer must describe the page it sits on, not the page it was written for.

The answer in build/data/section-answers.json states a count, a cheapest price, a dearest price and
a read date. Those four are facts of the page and they change when the price list changes. This gate
recomputes all four from the page itself and fails when the sentence and the page disagree.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
DATA = 'build/data/section-answers.json'
DATE = r'(\d{1,2} (?:يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر) 2026)'


def fmt(n):
    return '{:,}'.format(n)


def main():
    if not os.path.exists(DATA):
        print('section answer gate: no data file')
        return 0
    data = json.load(open(DATA, encoding='utf-8'))
    bad = 0
    for page, d in sorted(data.items()):
        if not os.path.exists(page):
            print('FAIL %s: page missing' % page)
            bad += 1
            continue
        s = open(page, encoding='utf-8').read()
        # a price on these pages is a price cell, not every "N جنيه" in a heading such as
        # "أقل من 500 جنيه" — the bands would inflate the count and fake the cheapest price.
        prices = [int(x.replace(',', '')) for x in re.findall(r'<td class="num"[^>]*>\s*([\d,]{2,})\s*جنيه', s)]
        if not prices:
            prices = [int(x.replace(',', '')) for x in re.findall(r'<b>([\d,]{2,}) جنيه</b>', s)]
        if not prices:
            print('FAIL %s: no prices on the page' % page)
            bad += 1
            continue
        answer = d['answer']
        checks = [('count', str(len(prices))), ('min', fmt(min(prices))), ('max', fmt(max(prices)))]
        missing = [k for k, v in checks if v not in answer]
        if missing:
            print('FAIL %s: answer does not state the page\'s %s (%s)'
                  % (page, ','.join(missing), ' '.join(v for k, v in checks)))
            bad += 1
        dates = re.findall(DATE, s)
        if dates:
            order = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو',
                     'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']

            def key(d):
                day, month = d.split(' ')[0], d.split(' ')[1]
                return (order.index(month), int(day))
            newest = max(dates, key=key)
            if newest not in answer:
                print('FAIL %s: answer date is not the newest read on the page (%s)' % (page, newest))
                bad += 1
    print('section answer gate: %d page(s), %d failed' % (len(data), bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
