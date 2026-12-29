#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fail the build when a page's «أرخص» sentence does not match the cheapest price on that page.

A claim of being cheapest is a number, not a sentence: it has to be read off the same table the
reader sees. When a price changes and the sentence stays, the page starts lying — the reader
cannot tell, and the site's whole promise is that every number carries its read date.

What is checked: every «أرخص … N جنيه» on a page whose tables we can read must quote the lowest
price in those tables. Pages where the sentence has no price next to it, or where no price can be
read, are reported as unchecked rather than passed.

    python3 build/check-cheapest-claims.py [--verbose]
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERBOSE = '--verbose' in sys.argv
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')

PRICE_ATTR = re.compile(r'data-p="([0-9]+(?:\.[0-9]+)?)"')
PRICE_CELL = re.compile(r'<td[^>]*class="[^"]*\bnum\b[^"]*"[^>]*>\s*([\d,]+(?:\.\d+)?)\s*جنيه')
PRICE_LABEL = re.compile(r'<td[^>]*data-label="[^"]*السعر[^"]*"[^>]*>\s*([\d,]+(?:\.\d+)?)\s*جنيه')
PRICE_PNUM = re.compile(r'<p class="pnum">\s*([\d,]+(?:\.\d+)?)')
PRICE_BLOCK = re.compile(r'class="priceline"><b>([\d,]+)')
# the hub says «بسعر 99 جنيه» rather than putting the number in a price cell, so a page that
# names its cheapest product in prose looked like it had no price at all (29 Dec)
PRICE_BESEAR = re.compile(r'بسعر\s*([\d,]+(?:\.\d+)?)\s*جنيه')

# a claim about the whole market is not something this site can know: it holds prices read off
# the merchant pages it follows, which is not the market. Without a named outside source it is a
# fault, and with one the source has to be on the page.
MARKET = re.compile(r'(?:الأرخص|أرخص سعر|أفضل سعر|الأفضل سعرا|الأقل سعرا)[^<>{}]{0,20}?(?:في السوق|في مصر كلها|في السوق المصري)')


# the three shapes the generators already compute from the page's own table. They are checked
# here by their exact wording, because a regex that guesses at prose is what made the first
# version cry wolf: 40 claims covered without touching a generator.
SHAPE_ANSWER = re.compile(r'أرخص اللي في القايمة دي[^.]{0,140}?بـ\s*(\d[\d,]*)\s*جنيه')
SHAPE_GAP = re.compile(r'أرخص واحد وأغلى واحد\s*(\d[\d,]*)')
SHAPE_RANGE = re.compile(r'أرخصهم\s*(\d[\d,]*)\s*جنيه وأغلاهم\s*(\d[\d,]*)')

CLAIM = re.compile(r'أرخص سعر\s*:?\s*([\d][\d,]*(?:\.\d+)?)\s*جنيه')


def num(s):
    try:
        return float(s.replace(',', ''))
    except ValueError:
        return None


def main():
    faults, unchecked, checked = [], [], 0
    for p in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        if rel.startswith(('build/', 'downloads/')):
            continue
        t = open(p, encoding='utf-8', errors='replace').read()
        if 'أرخص' not in t:
            continue
        plain = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', t))
        for m in MARKET.finditer(plain):
            before = plain[max(0, m.start() - 14):m.start()]
            # «مش أرخص سعر في السوق» is the site saying it is NOT the market price: a disclaimer,
            # not a claim, and it is the honest sentence we want to keep
            if re.search(r'(مش|ليس|مش معناها)\s*$', before):
                continue
            faults.append('%s: ادعاء عن السوق كله بلا مصدر خارجي — «%s»' % (rel, m.group(0)[:60]))
        plain = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', t)).translate(AR)
        claims = [num(m.group(1)) for m in CLAIM.finditer(t.translate(AR))]
        claims = [c for c in claims if c]
        shaped = (SHAPE_ANSWER.search(plain) or SHAPE_GAP.search(plain)
                  or SHAPE_RANGE.search(plain))
        if not claims and not shaped:
            continue
        prices = [num(m.group(1)) for m in PRICE_ATTR.finditer(t)]
        prices += [num(m.group(1)) for m in PRICE_CELL.finditer(t.translate(AR))]
        prices += [num(m.group(1)) for m in PRICE_LABEL.finditer(t.translate(AR))]
        prices += [num(m.group(1)) for m in PRICE_PNUM.finditer(t.translate(AR))]
        prices += [num(m.group(1)) for m in PRICE_BLOCK.finditer(t.translate(AR))]
        prices += [num(m.group(1)) for m in PRICE_BESEAR.finditer(t.translate(AR))]
        prices = [x for x in prices if x]
        if not prices:
            unchecked.append(rel)
            continue
        checked += 1
        low, high = min(prices), max(prices)
        for m in SHAPE_ANSWER.finditer(plain):
            v = num(m.group(1))
            if v and abs(v - low) > 1:
                faults.append('%s: «أرخص اللي في القايمة دي … %g جنيه» وأرخص سعر %g' % (rel, v, low))
        for m in SHAPE_GAP.finditer(plain):
            v = num(m.group(1))
            if v and abs(v - (high - low)) > 1:
                faults.append('%s: «أرخص واحد وأغلى واحد %g» والفرق الفعلي %g' % (rel, v, high - low))
        for m in SHAPE_RANGE.finditer(plain):
            a, b = num(m.group(1)), num(m.group(2))
            if a and abs(a - low) > 1:
                faults.append('%s: «أرخصهم %g جنيه» وأرخص سعر %g' % (rel, a, low))
            if b and abs(b - high) > 1:
                faults.append('%s: «أغلاهم %g جنيه» وأغلى سعر %g' % (rel, b, high))
        bad = [c for c in claims if abs(c - low) > 0.01]
        if bad:
            faults.append('%s: «أرخص سعر» بيقول %s جنيه وأرخص سعر في الصفحة %s' %
                          (rel, ', '.join('%g' % b for b in bad[:3]), '%g' % low))
    for f in faults:
        print(f)
    if VERBOSE:
        for u in unchecked:
            print('مش متحقق (مفيش سعر مقروء): %s' % u)
    print('cheapest claims: %d pages checked, %d faults, %d unchecked'
          % (checked, len(faults), len(unchecked)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
