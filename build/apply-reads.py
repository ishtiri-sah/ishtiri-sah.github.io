#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Put a set of reads taken in one sitting onto their pages, field by field.

Reads arrive as JSON: [{page, price, was, clock, half, date, seller, left, shop}].
seller/left are optional and only used on a marketplace, where the price belongs to a seller. Only three things are touched:
the price number, the «قبل الخصم» number with its percentage, and the line that says when we read
it. A page-wide substitution once wrote dates over capacities, so nothing else is rewritten.

    python3 build/apply-reads.py --file build/data/reads.json [--apply]
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv


def arg(n, d=None):
    for i, a in enumerate(sys.argv):
        if a == n and i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return d


def main():
    path = arg('--file')
    if not path:
        print('need --file')
        return 2
    reads = json.load(open(path, encoding='utf-8'))
    done = 0
    for r in reads:
        p = os.path.join(ROOT, r['page'])
        if not os.path.exists(p):
            print('missing page', r['page'])
            continue
        t = open(p, encoding='utf-8').read()
        price = '{:,}'.format(r['price'])
        new = re.sub(r'(class="pnum">\s*)[\d,]+', lambda m: m.group(1) + price, t, count=1)
        if r.get('was'):
            was = '{:,}'.format(r['was'])
            pct = int(round((r['was'] - r['price']) * 100.0 / r['was']))
            new = re.sub(r'قبل الخصم\s*[\d,]+\s*جنيه</s>\s*·\s*خصم\s*\d+%',
                         'قبل الخصم %s جنيه</s> · خصم %d%%' % (was, pct), new, count=1)
        date = r.get('date', '21 ديسمبر 2026')
        line = 'مقروء %s الساعة %s %s' % (date, r['clock'], r['half'])
        new = re.sub(r'مقروء\s*\d{1,2}\s+\S+\s+\d{4}\s*الساعة\s*[\d:]+\s*(?:صباحًا|مساءً)',
                     line, new, count=1)
        # the structured data's price moves with the visible one: two numbers for one product is
        # the defect the identity gate exists for
        new = re.sub(r'"price":\s*"?[\d.]+"?', '"price": "%d"' % r['price'], new, count=1)
        # the same claim inside the meta description, scoped to the number+date pair only
        new = re.sub(r'[\d,]+(\s*جنيه،\s*مقروء\s*)\d{1,2}\s+\S+\s+\d{4}',
                     lambda m: price + m.group(1) + date, new)
        # a marketplace price without its seller cannot be checked: the same product is sold by
        # more than one seller at more than one price, so the line names the shop, the seller,
        # the price once, and how many were left at the moment of the read.
        seller = r.get('seller')
        if seller or r.get('shop'):
            left = r.get('left')
            state = ('باقي %s فقط وقت القراءة' % left) if left else 'متوفر وقت القراءة'
            shop = r.get('shop') or 'رنين'
            who = shop
            by = ' · البايع %s' % seller if seller else ''
            # the store's own strikethrough price, quoted as theirs and read at the same moment;
            # the percentage is computed from the two numbers, never copied from the store
            disc = ''
            was = r.get('was')
            if was and was > r['price'] and (shop != '2B'):
                pct = int(round((was - r['price']) * 100.0 / was))
                disc = ' · قبل الخصم %s جنيه (خصم %d%%)' % ('{:,}'.format(was), pct)
            new = re.sub(
                r'<p class="psrc">[^<]*(?:<span[^>]*>[^<]*</span>[^<]*)*',
                '<p class="psrc">%s · %s جنيه%s%s · %s · مقروء %s الساعة %s %s بتوقيت القاهرة، '
                % (who, price, disc, by, state, date, r['clock'], r['half']),
                new, count=1)
        if new != t:
            done += 1
            if APPLY:
                open(p, 'w', encoding='utf-8').write(new)
    print('reads applied: %d of %d pages%s' % (done, len(reads), '' if APPLY else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
