#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: one product, one price, on one page.

Main, 23 Dec: c47's summary said the Mienta blender cost 2,599 while the card
under it said 2,499. A page that quotes the same product at two prices is worse
than a page with an old price, because the reader stops trusting the page.

Only places where a product and its price are explicitly paired are compared -
a summary bullet that names one model and quotes one price, and a comparison
table whose price row sits under a column headed by that model. Prose that lists
several prices in a row is not a pairing, so it is not judged.

    python3 build/check-price-conflicts.py           # the gate
    python3 build/check-price-conflicts.py --list    # one line per conflict
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
LIST = '--list' in sys.argv

CARD = re.compile(r'<section class="model">(.*?)</section>', re.S)
H3 = re.compile(r'<h3>(.*?)</h3>', re.S)
PRICE = re.compile(r'([\d,]{3,})\s*(?:ج\.م|جنيه)')
CODE = re.compile(r'[A-Z]{1,5}[- ]?\d{2,5}[A-Z0-9]*')


def models_of(html):
    text = re.sub(r'<[^>]+>', ' ', html)
    return [c.replace(' ', '') for c in CODE.findall(text) if len(c.replace(' ', '')) >= 4]


def card_price(card):
    """The card's own price - never the first number in the card.

    c87 showed why: its cards carry no price, and the first figure inside one is
    the difference to the other TV. Reading that as the price invented a
    conflict that was not there.
    """
    m = re.search(r'<b>السعر</b>\s*([\d,]+)', card)
    if m:
        return m.group(1)
    m = re.search(r'<div class="priceline">\s*<b>([\d,]+) ج\.م</b>', card)
    return m.group(1) if m else None


def summary_bullets(s):
    i = s.find('الخلاصة السريعة')
    if i < 0:
        return []
    j = s.find('</ul>', i)
    if j < 0:
        return []
    block = s[i:j]
    out = []
    for li in re.findall(r'<li>(.*?)</li>', block, re.S):
        codes = models_of(li)
        p = PRICE.search(li)
        if codes and p:
            out.append((codes[0], p.group(1), re.sub(r'<[^>]+>', ' ', li)[:70]))
    return out


def table_pairs(s):
    t = re.search(r'<table class="cmp">.*?</table>', s, re.S)
    if not t:
        return []
    t = t.group(0)
    head = re.search(r'<thead>(.*?)</thead>', t, re.S)
    if not head:
        return []
    cols = re.findall(r'<th[^>]*>(.*?)</th>', head.group(1), re.S)[1:]
    codes = [models_of(c) for c in cols]
    pairs = []
    for row in re.findall(r'<tr>(.*?)</tr>', t, re.S):
        if 'السعر' not in row:
            continue
        cells = re.findall(r'<td[^>]*>(.*?)</td>', row, re.S)
        prices = [PRICE.search(c) for c in cells[1:]]
        for code, pr in zip(codes, prices):
            if code and pr:
                pairs.append((code[0], pr.group(1)))
    return pairs


def main():
    faults = []
    checked = 0
    for path in sorted(glob.glob('c*.html')) + sorted(glob.glob('prices/**/*.html', recursive=True)):
        s = open(path, encoding='utf-8').read()
        cards = CARD.findall(s)
        if not cards:
            continue
        checked += 1
        cardmap = {}
        for c in cards:
            h3 = H3.search(c)
            pr = card_price(c)
            if not h3 or not pr:
                continue
            for code in models_of(h3.group(1)):
                cardmap[code] = pr
        if not cardmap:
            continue
        seen = set()
        for code, price, where in [(c, p, w) for c, p, w in summary_bullets(s)]:
            if code in cardmap and cardmap[code] != price and (code, price) not in seen:
                seen.add((code, price))
                faults.append((path, 'summary', code, cardmap[code], price, where))
        for code, price in table_pairs(s):
            if code in cardmap and cardmap[code] != price and (code, price) not in seen:
                seen.add((code, price))
                faults.append((path, 'table', code, cardmap[code], price, ''))
    print('price conflicts: %d page(s) checked, %d conflict(s)' % (checked, len(faults)))
    for f in faults:
        if LIST:
            print('  %s | %s | %s card=%s quoted=%s | %s' % f)
    if faults:
        print('  pages: %s' % ', '.join(sorted({f[0] for f in faults})))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
