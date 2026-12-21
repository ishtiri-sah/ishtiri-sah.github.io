#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fail the build when a section index's title or description states a number its table denies.

The 17 December 2026 fault: /prices/air-conditioners/ was titled «9 موديلات من 20,999 جنيه»
while its own table listed 7 models from 21,999. Nobody typed that deliberately — the number
was written once and the table moved on. A title is a promise about the page under it, so this
gate compares the promise with the rows.

    python3 build/check-index-claims.py     # exit 1 on a fault
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')  # + ٬ below: the Arabic thousands mark
NUMCELL = re.compile(r'class="num"[^>]*>\s*([\d,٠-٩]+)')
COUNT = re.compile(r'(\d+)\s*(موديلات|موديل|منتج)')
MINPRICE = re.compile(r'من\s*([\d,]+)\s*جنيه')
CHEAPEST = re.compile(r'أرخصهم\s*([\d,]+)\s*جنيه')
DEAREST = re.compile(r'أغلاهم\s*([\d,]+)\s*جنيه')


def claims(text):
    flat = text.translate(AR).replace('\u066c', ',')
    c = COUNT.search(flat)
    p = MINPRICE.search(flat)
    if not c and 'موديلين' in flat:
        return 2, (int(p.group(1).replace(',', '')) if p else None)
    return (int(c.group(1)) if c else None), (int(p.group(1).replace(',', '')) if p else None)


def main():
    faults, checked = [], 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', 'index.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.startswith('prices/brands') or rel == 'prices/models/index.html':
            continue
        t = open(path, encoding='utf-8').read()
        flat_all = t.translate(AR).replace('\u066c', ',')
        # one price per product: a hub that repeats a model in two tables is still one model
        seen, order, prices = set(), [], []
        for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>', flat_all, re.S):
            lk = re.search(r'<a href="([^"#]+\.html)"', row)
            if not lk:
                continue          # a comparison row is not a product
            key = lk.group(1)
            if key in seen:
                continue
            seen.add(key)
            order.append(key)
            m = NUMCELL.search(row)
            if m:
                prices.append(int(m.group(1).replace(',', '')))
        if not order:
            prices = [int(v.replace(',', '')) for v in NUMCELL.findall(flat_all)]
            order = prices
        if not prices:
            continue
        checked += 1
        models = len(order)
        n, lo, hi = models or len(prices), min(prices), max(prices)
        for label, pattern in (('title', r'<title>(.*?)</title>'),
                               ('description', r'<meta name="description" content="([^"]*)"'),
                               ('og:title', r'<meta property="og:title" content="([^"]*)"'),
                               ('og:description', r'<meta property="og:description" content="([^"]*)"')):
            m = re.search(pattern, t, re.S)
            if not m:
                continue
            cn, cp = claims(m.group(1))
            if cn is not None and cn != n:
                faults.append('%s %s: says %d موديل، the table has %d' % (rel, label, cn, n))
            if cp is not None and cp != lo:
                faults.append('%s %s: says من %s جنيه، the table starts at %s'
                              % (rel, label, format(cp, ','), format(lo, ',')))
            flat = m.group(1).translate(AR)
            for pat, want, what in ((CHEAPEST, lo, 'أرخصهم'), (DEAREST, hi, 'أغلاهم')):
                q = pat.search(flat)
                if q and int(q.group(1).replace(',', '')) != want:
                    faults.append('%s %s: says %s %s جنيه، the table says %s'
                                  % (rel, label, what, q.group(1), format(want, ',')))
        # the sentence the hub writes about itself: «N لابتوب بسعر مقروء في القسم، من X لـY جنيه»
        INTRO_CLAIM = re.search(r'(\d+)\s+\S+\s+بسعر مقروء في القسم، من\s+([\d,]+)\s+لـ([\d,]+)', flat)
        if INTRO_CLAIM:
            ic_n = int(INTRO_CLAIM.group(1))
            ic_lo = int(INTRO_CLAIM.group(2).replace(',', ''))
            ic_hi = int(INTRO_CLAIM.group(3).replace(',', ''))
            if ic_n != n:
                faults.append('%s intro: says %d, the page lists %d' % (rel, ic_n, n))
            if ic_lo != lo:
                faults.append('%s intro: says from %s, the table starts at %s'
                              % (rel, format(ic_lo, ','), format(lo, ',')))
        # the number the page prints about itself must be the number of products it lists
        md = re.search(r'عدد الموديلات المعروضة:\s*([\d,]+)', t)
        if md and int(md.group(1).replace(',', '')) != n:
            faults.append('%s summary: says %s موديل، the page lists %d' % (rel, md.group(1), n))
    for f in faults:
        print(f)
    print('%d section indexes checked · %d faults' % (checked, len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
