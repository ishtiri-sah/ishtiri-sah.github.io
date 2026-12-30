#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Two numbers for one product on one page is the fault: the price block and the prose must agree."""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
PNUM = re.compile(r'<p class="pnum"(?![^>]*data-stale)[^>]*>\s*([\d,]+)\s*جنيه')
NUMBER = re.compile(r'(?<![\d,])([\d,]{3,})\s*جنيه')


def money(v):
    """A whole pound prints without decimals; piastres print as the store shows them."""
    v = float(v)
    return format(int(round(v)), ',') if abs(v - round(v)) < 0.005 else format(round(v, 2), ',')


def main():
    hist = {}
    empty = []
    for line in open(LOG, encoding='utf-8'):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        # main, 30 Dec: a row with no price used to kill this gate with float(None), so the
        # gate never ran at all. A read that settled nothing is a content error to report, not
        # an exception: name the page, say what the row was, and keep checking the rest.
        try:
            price = float(o['price'])
        except (TypeError, ValueError, KeyError):
            empty.append((o.get('page', '?'), o.get('read_at', '?'), o.get('price')))
            continue
        hist.setdefault(o['page'], set()).add(price)  # a price may carry piastres
    faults = pages = 0
    for page, when, value in empty:
        faults += 1
        print(' %s: a log row with no price (read_at %s, price %r) — a read that settled nothing '
              'is not a price' % (page, when, value))
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.endswith('/index.html') or rel not in hist:
            continue
        t = open(path, encoding='utf-8').read()
        # the «تاريخ السعر» block exists to show the other prices this product had: counting
        # them as a second price today makes every page with a price change fail its own gate
        t = re.sub(r'<!--history:start-->.*?<!--history:end-->', '', t, flags=re.S)
        # main, 30 Dec: a sentence that announces a change («طلع من 1,549 لـ1,599») names the old
        # price on purpose. It is the page telling the reader what moved, not a second price on
        # offer, so it comes out before the scan - the history block above is stripped for the
        # same reason.
        t = re.sub(r'[^<>]{0,120}آخر تغيير[^<>]{0,160}', ' ', t)
        t = re.sub(r'[^<>]{0,60}من\s*\d[\d,\.]*\s*لـ\s*\d[\d,\.]*[^<>]{0,80}', ' ', t)
        # «قارنه بإيه: … موديل مختلف بـ1,549 جنيه» names another product's price, which can equal
        # one of this product's old prices by coincidence. It is not a price of this page.
        t = re.sub(r'<p[^>]*>(?:(?!</p>).)*?(?:قارنه بإيه|موديل مختلف بـ)(?:(?!</p>).)*?</p>', ' ', t, flags=re.S)
        if len(PNUM.findall(t)) != 1:
            continue
        pages += 1
        cur = int(PNUM.search(t).group(1).replace(',', ''))
        stale = [n for n in (float(x.replace(',', '')) for x in NUMBER.findall(t))
                 if n in hist[rel] and n != cur]
        if stale:
            faults += 1
            if faults <= 10:
                print(' %s: shows %s and also %s, both prices of this product'
                      % (rel, '{:,}'.format(cur), ', '.join('{:,}'.format(n) for n in sorted(set(stale)))))
    print('one price: %d single-product pages checked · %d with two prices' % (pages, faults))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
