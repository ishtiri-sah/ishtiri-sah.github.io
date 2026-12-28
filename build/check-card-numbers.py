#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""كل رقم سعر في صفحة مقارنة لازم يطلع من سجل الكارت، والكارت نفسه يبقى رقم واحد.

main, 27 Dec: السعر بيتكتب في تمانية أماكن مستقلة، فالمشكلة مش رقم غلط في مكان — المشكلة إن
كل مكان بيحمل رقمه. البوابة دي بتقيس حاجتين على نفس المصدر (`pricetruth`، اللي بيحل السجل بلينك
المتجر):

 ١) رقم في كارت ومش هو رقم سجله = خطأ (سعر مكتوب بإيد أو قديم).
 ٢) رقم في وصف الصفحة أو السكيما أو نص المقارنة ومش رقم أي كارت فيها = خطأ.

    python3 build/check-card-numbers.py
"""
import glob
import importlib.util
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location('pt', os.path.join(ROOT, 'build', 'pricetruth.py'))
pt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pt)

CARD = re.compile(r'<section class="model">(.*?)</section>', re.S)
LINK = re.compile(r'<div class="priceline">.*?href="(https?://[^"]+)"', re.S)
MONEY = re.compile(r'([\d,]+(?:\.\d+)?)\s*(?:ج\.م|جنيه)')


def nums(text):
    out = []
    for m in MONEY.findall(text):
        try:
            out.append(int(round(float(m.replace(',', '')))))
        except ValueError:
            pass
    return out


def main():
    recs = pt.load()
    faults = cards = 0
    bare = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'c*.html'))):
        rel = os.path.basename(path)
        t = open(path, encoding='utf-8').read()
        expect = {}
        for m in CARD.finditer(t):
            block = m.group(1)
            h = re.search(r'<h3>(.*?)</h3>', block, re.S)
            name = re.sub(r'<[^>]+>', '', h.group(1)).strip() if h else '?'
            link = LINK.search(block)
            if not link:
                # a card with no price block that still prints a number in its spec strip is
                # a price with nothing behind it: listed, not failed, until the card gets a read
                sp = re.search(r'<div><b>السعر</b>([^<]*)</div>', block)
                if sp and nums(sp.group(1)):
                    # main, 27 Dec: a number with no source behind it stops the publish, it is
                    # not kept in a list to look at later
                    faults += 1
                    bare.append('%s / %s: %s with no price block and no record'
                                % (rel, name[:34], sp.group(1).strip()))
                    print('  %s / %s: a price with no record and no price block' % (rel, name[:34]))
                continue
            rec = pt.newest_by_url(recs, link.group(1))
            if not rec:
                # a price on a card with no record behind it is the worst case: nothing can
                # check it, and the next build cannot tell whether it is a day or a year old
                if re.search(r'<b>\s*[\d,]{3,}\s*ج\.م', block):
                    faults += 1
                    print('  %s / %s: a price with no record behind its store link' % (rel, name[:34]))
                continue
            cards += 1
            # the card rounds a decimal store price (8,318.69 -> 8,319); int() truncated it to
            # 8,318 and the gate then called a correct card a fault (c91, 28 Dec)
            want = int(round(float(rec['price'])))
            expect[name[:40]] = want
            # the card's own places must all carry the record's number
            for label, frag in (('priceline', re.search(r'<div class="priceline">(.*?)</div>', block, re.S)),
                                ('spec', re.search(r'<div><b>السعر</b>([^<]*)</div>', block)),
                                ('score card', re.search(r'<span class="mk[^"]*">([^<]*)</span>', block))):
                if not frag:
                    continue
                got = nums(frag.group(1) if label != 'spec' else frag.group(1))
                got = [g for g in got if g >= 100]
                # the card prints a rounded store price and the record may hold the rounded or
                # the exact one (8,319.5 -> 8,320 against 8,319): one pound apart is rounding,
                # not a price the reader is charged differently
                if got and not any(abs(g - want) <= 1 for g in got):
                    faults += 1
                    print('  %s / %s: %s says %s, the record says %s'
                          % (rel, name[:34], label, '{:,}'.format(got[0]), '{:,}'.format(want)))
        known = set(expect.values())
        if not known:
            continue
        # page-level places: any number that belongs to no card on the page is hand-written
        for label, pat in (('description', r'<meta name="description" content="([^"]*)"'),
                           ('og:description', r'property="og:description" content="([^"]*)"'),
                           ('twitter:description', r'name="twitter:description" content="([^"]*)"'),
                           ('schema', r'<script type="application/ld\+json">(.*?)</script>')):
            for m in re.finditer(pat, t, re.S):
                for hit in MONEY.finditer(m.group(1)):
                    n = int(hit.group(1).replace(',', ''))
                    if n < 100:
                        continue
                    # two legitimate numbers that are not card prices: a difference the page
                    # computed (4,499 − 4,199 = 300) and a figure the page calls approximate
                    # («في حدود 4,450»). Anything else has to be a card's record.
                    diffs = {abs(a - b) for a in known for b in known if a != b}
                    before = m.group(1)[max(0, hit.start() - 14):hit.start()]
                    if n in diffs or 'في حدود' in before:
                        continue
                    if n not in known:
                        faults += 1
                        print('  %s: %s carries %s, which no card on the page carries (cards: %s)'
                              % (rel, label, '{:,}'.format(n),
                                 ', '.join('{:,}'.format(x) for x in sorted(known))))
    print('card numbers: %d card(s) with a record checked · %d fault(s) · %d card(s) print a '
          'price with no record behind it' % (cards, faults, len(bare)))
    if bare:
        with open(os.path.join(ROOT, 'build', 'data', 'cards-without-record.txt'), 'w',
                  encoding='utf-8') as f:
            f.write('\n'.join(bare) + '\n')
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
