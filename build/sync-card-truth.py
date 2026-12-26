#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every price a comparison card prints, and the description of the page it sits on, come from
the newest record for that product's store URL.

main, 26 Dec: «سطر «السعر:» والكارت والوصف والسكيما لازم كلهم يتولّدوا من نفس سجل القراءة الواحد
لنفس المنتج في نفس البناء».

The card prints its price in five places - the pick line, the priceline, the «السعر» mark, the
pros/cons prose, and the page description - and each price-update pass rewrote only the spots it
knew about. c01 read 6,999 on 23 Dec; its pick and priceline moved, its pros bullet and the
description kept 6,299.

Rule for prose: a number is replaced only when it is a *past recorded price* of that same product.
Specs (1700 وات, 8 لتر) are never in the history, so they cannot be touched.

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
PROSE = [re.compile(r'(<p class="(?:pick|why)">)(.*?)(</p>)', re.S),
         re.compile(r'(<div class="(?:pros|cons)">)(.*?)(</div>)', re.S)]
SUMMARY = re.compile(r'(<p>السعر:\s*)([^<]*?)(</p>)')
# the schema block carries the same description: main, 26 Dec - «والسكيما» is on the list too
LDDESC = re.compile(r'("description":\s*")((?:[^"\\]|\\.)*)(")')
DESCS = [re.compile(r'(<meta name="description" content=")([^"]*)(")'),
         re.compile(r'(<meta property="og:description" content=")([^"]*)(")'),
         re.compile(r'(<meta name="twitter:description" content=")([^"]*)(")')]
MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']


def fmt(n):
    return '{:,}'.format(n)


def stamp_date(read):
    y, m, d = int(read[0:4]), int(read[5:7]), int(read[8:10])
    hh, mi = int(read[11:13]), int(read[14:16])
    ap = 'م' if hh >= 12 else 'ص'
    h12 = hh % 12 or 12
    return '%d %s %d، %d:%02d %s' % (d, MONTHS[m - 1], y, h12, mi, ap)


def replace_old_prices(text, olds, new):
    """Replace only numbers that are past recorded prices of this product."""
    if not olds:
        return text, 0
    n = 0

    def sub(m):
        nonlocal n
        v = int(m.group(1).replace(',', ''))
        if v in olds:
            n += 1
            return fmt(new) + m.group(2)
        return m.group(0)

    out = re.sub(r'([\d,]{3,})(\s*(?:ج\.م|جنيه))', sub, text)
    return out, n


def main():
    recs = pt.load()
    changed_pages = 0
    fixed_spots = 0
    unresolved = []
    for path in sorted(glob.glob('c*.html')):
        text = open(path, encoding='utf-8').read()
        if 'class="model"' not in text:
            continue
        out = text
        page_old_to_new = {}
        conflicts = set()
        for card in CARD.findall(text):
            href = HREF.search(card)
            if not href:
                continue
            rec = pt.newest_by_url(recs, href.group(1))
            if not rec:
                unresolved.append('%s: no record for %s' % (path, href.group(1)))
                continue
            price = int(rec['price'])
            hist = pt.history_for_url(recs, href.group(1))
            olds = {p for p, _ in hist if p != price}
            for p in olds:
                if page_old_to_new.get(p, price) != price:
                    conflicts.add(p)
                page_old_to_new[p] = price
            new_card = card
            new_card = PL.sub(lambda m: m.group(1) + fmt(price) + m.group(3), new_card, count=1)
            try:
                was = int(str(rec.get('was') or 0).replace(',', ''))
            except ValueError:
                was = 0
            if was:
                new_card = WAS.sub(lambda m: m.group(1) + fmt(was) + m.group(3), new_card, count=1)
                if was > price:
                    new_card = DISC.sub(lambda m: m.group(1) + str(round((1 - price / was) * 100)) + m.group(3), new_card, count=1)
            new_card = MARK.sub(lambda m: m.group(1) + fmt(price) + m.group(3), new_card, count=1)
            def stamp_sub(m):
                cur = '%d %s %d' % (int(m.group(2)), m.group(3), int(m.group(4)))
                want = stamp_date(rec['_read']).split('،')[0]
                if cur == want:
                    return m.group(0)          # same day: leave the hand-written time alone
                return m.group(1) + stamp_date(rec['_read'])
            new_card = STAMP.sub(stamp_sub, new_card, count=1)

            def prose_sub(m):
                body, k = replace_old_prices(m.group(2), olds, price)
                return m.group(1) + body + m.group(3)

            for rx in PROSE:
                new_card = rx.sub(prose_sub, new_card)
            if new_card != card:
                fixed_spots += 1
                out = out.replace(card, new_card, 1)
        for p in conflicts:
            page_old_to_new.pop(p, None)
        if page_old_to_new:
            def desc_sub(m):
                body = m.group(2)
                out_bits = []
                last = 0
                for mm in re.finditer(r'([\d,]{3,})', body):
                    val = int(mm.group(1).replace(',', ''))
                    if val not in page_old_to_new:
                        continue
                    ctx = body[max(0, mm.start() - 12):mm.start()]
                    if any(mo in ctx for mo in MONTHS):
                        continue          # a year in the read date, not a price
                    out_bits.append(body[last:mm.start()])
                    out_bits.append(fmt(page_old_to_new[val]))
                    last = mm.end()
                if not out_bits:
                    return m.group(0)
                out_bits.append(body[last:])
                return m.group(1) + ''.join(out_bits) + m.group(3)
            for rx in DESCS + [SUMMARY, LDDESC]:
                out = rx.sub(desc_sub, out)
        if out != text:
            changed_pages += 1
            print('page rewritten: %s' % path)
            if APPLY:
                open(path, 'w', encoding='utf-8').write(out)
    for u in unresolved:
        print('no record: %s' % u)
    print('card truth: %d page(s) rewritten, %d card(s) touched, %d card(s) with no record%s'
          % (changed_pages, fixed_spots, len(unresolved), '' if APPLY else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
