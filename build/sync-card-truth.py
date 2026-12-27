#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every price a page prints comes from the newest record for that product's store URL.

main, 26 Dec: «سطر «السعر:» والكارت والوصف والسكيما لازم كلهم يتولّدوا من نفس سجل القراءة الواحد
لنفس المنتج في نفس البناء».

A comparison page prints one product's price in six places - the pick line, the priceline, the
«السعر» mark, the bullets above the cards, the table row, and the description/schema - and each
price-update pass rewrote only the spots it knew about. c01 read 6,999 on 23 Dec: its pick and
priceline moved, its pros bullet, the table and the description kept 6,299.

So this pass does not list the spots. It takes every past recorded price of every product on the
page and replaces it with the newest price, everywhere on the page, except where a past price is
deliberate: inside a struck «كان» span, or right after «كان» / «بدل».

    python3 build/sync-card-truth.py            report
    python3 build/sync-card-truth.py --apply    rewrite
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
import pricetruth as pt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
CARD = re.compile(r'<section class="model">.*?</section>', re.S)
HREF = re.compile(r'<div class="priceline">.*?href="(https?://[^"]+)"', re.S)
PL = re.compile(r'(<div class="priceline">\s*<b>)([\d,]+)( ج\.م</b>)')
WAS = re.compile(r'(<span class="was">)([\d,]+)( ج\.م</span>)')
DISC = re.compile(r'(<span class="disc-ar">خصم )(\d+)(%)')
MARK = re.compile(r'(<span>السعر</span><span[^>]*>)([\d,]+)( ج\.م)')
STAMP = re.compile(r'(السعر مقروء )(\d{1,2})\s+(\S+)\s+(\d{4})،\s*([\d:]+)\s*(ص|م)')
LD = re.compile(r'<script type="application/ld\+json">.*?</script>', re.S)
LDPRICE = re.compile(r'("price":\s*"?)(\d[\d,]*)(.?)')
MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']
NUM = re.compile(r'(?<![\d,])([\d,]{3,})(?![\d,])')


def fmt(n):
    return '{:,}'.format(n)


def stamp_date(read):
    y, m, d = int(read[0:4]), int(read[5:7]), int(read[8:10])
    hh, mi = int(read[11:13]), int(read[14:16])
    return '%d %s %d، %d:%02d %s' % (d, MONTHS[m - 1], y, hh % 12 or 12, mi, 'م' if hh >= 12 else 'ص')


def replace_pagewide(text, mapping, comma=True):
    """Replace every old price in the page, except a deliberate one."""
    if not mapping:
        return text, 0
    protected = [(m.start(), m.end()) for m in WAS.finditer(text)]
    protected += [(m.start(), m.end()) for m in LD.finditer(text)]
    out, last, n = [], 0, 0
    for m in NUM.finditer(text):
        if any(a <= m.start() < b for a, b in protected):
            continue
        v = int(m.group(1).replace(',', ''))
        if v not in mapping:
            continue
        ctx = text[max(0, m.start() - 10):m.start()]
        if 'كان' in ctx or 'بدل' in ctx:
            continue
        if any(mo in ctx for mo in MONTHS):
            continue                      # a year in a read date, not a price
        out.append(text[last:m.start()])
        out.append(fmt(mapping[v]) if comma else str(mapping[v]))
        last = m.end()
        n += 1
    if not out:
        return text, 0
    out.append(text[last:])
    return ''.join(out), n


def main():
    recs = pt.load()
    pages = cards_touched = spots = 0
    unresolved = []
    for path in sorted(glob.glob('c*.html')):
        text = open(path, encoding='utf-8').read()
        if 'class="model"' not in text:
            continue
        out = text
        mapping = {}
        conflicts = set()
        # a number that is a current price of any card on this page is never "an old price":
        # on c91 one heater's old price (8,319) was the next heater's current price.
        current = set()
        for card in CARD.findall(text):
            pl = PL.search(card)
            if pl:
                current.add(int(pl.group(2).replace(',', '')))
        for card in CARD.findall(text):
            href = HREF.search(card)
            if not href:
                continue
            url = href.group(1)
            rec = pt.newest_by_url(recs, url)
            if not rec:
                unresolved.append('%s: %s' % (path, url))
                continue
            price = int(rec['price'])
            olds = {p for p, _ in pt.history_for_url(recs, url) if p != price and p not in current}
            for p in olds:
                if mapping.get(p, price) != price:
                    conflicts.add(p)
                mapping[p] = price
            new = card
            new = PL.sub(lambda m: m.group(1) + fmt(price) + m.group(3), new, count=1)
            try:
                was = int(str(rec.get('was') or 0).replace(',', ''))
            except ValueError:
                was = 0
            if was:
                new = WAS.sub(lambda m: m.group(1) + fmt(was) + m.group(3), new, count=1)
                if was > price:
                    new = DISC.sub(lambda m: m.group(1) + str(round((1 - price / was) * 100)) + m.group(3), new, count=1)
            new = MARK.sub(lambda m: m.group(1) + fmt(price) + m.group(3), new, count=1)

            def stamp_sub(m):
                cur = '%d %s %d' % (int(m.group(2)), m.group(3), int(m.group(4)))
                if cur == stamp_date(rec['_read']).split('،')[0]:
                    return m.group(0)
                return m.group(1) + stamp_date(rec['_read'])
            new = STAMP.sub(stamp_sub, new, count=1)
            if new != card:
                cards_touched += 1
                out = out.replace(card, new, 1)
        for p in conflicts:
            mapping.pop(p, None)          # two products shared this old price: leave it to a human
        out, k = replace_pagewide(out, mapping)
        spots += k
        # the schema's own price field carries the newest number too, without a thousands comma
        def ld_sub(m):
            block = m.group(0)
            def one(mm):
                v = int(mm.group(2).replace(',', ''))
                if v in mapping:
                    return mm.group(1) + str(mapping[v]) + mm.group(3)
                return mm.group(0)
            return LDPRICE.sub(one, block)
        out = LD.sub(ld_sub, out)
        if out != text:
            pages += 1
            print('page rewritten: %s' % path)
            if APPLY:
                open(path, 'w', encoding='utf-8').write(out)
    for u in unresolved:
        print('no record: %s' % u)
    print('card truth: %d page(s) rewritten, %d card(s) touched, %d price(s) moved, %d card(s) with no record%s'
          % (pages, cards_touched, spots, len(unresolved), '' if APPLY else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
