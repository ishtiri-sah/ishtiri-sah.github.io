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



UNIT = re.compile(r'^(?:\d+(?:\.\d+)?|سم|بوصة|لتر|وات|كجم|مل|جيجا|تيرا|بوصه)$')


def name_words(h3_text):
    """The words that name a model in Arabic, when the card carries no latin code.

    c95 slipped through this gate: its summary said «فريش باريس 90 سم بـ8,900 جنيه» and the
    card under it said 9,089, and neither carried a latin model code for the pairing to use.
    """
    text = re.sub(r'<[^>]+>', ' ', h3_text)
    return {w for w in re.split(r'[\s,،/]+', text) if len(w) >= 2 and not UNIT.match(w)}


def summary_pairs_by_name(s, cards):
    """Summary bullets with no latin code, paired to the one card whose name they repeat."""
    i = s.find('الخلاصة السريعة')
    if i < 0:
        return []
    j = s.find('</ul>', i)
    if j < 0:
        return []
    out = []
    for li in re.findall(r'<li>(.*?)</li>', s[i:j], re.S):
        if models_of(li):
            continue
        p = PRICE.search(li)
        if not p:
            continue
        plain = re.sub(r'<[^>]+>', ' ', li)
        hits = []
        for card in cards:
            h3 = H3.search(card)
            if not h3:
                continue
            words = name_words(h3.group(1))
            if words and all(w in plain for w in words):
                hits.append(card)
        if len(hits) == 1:
            pr = card_price(hits[0])
            if pr:
                out.append((pr, p.group(1), plain.strip()[:70]))
    return out


def card_self_claims(card):
    """Prices a card states about itself: its pick line, its price mark, its cheapest bullet."""
    out = []
    m = re.search(r'<p class="pick">(.*?)</p>', card, re.S)
    if m:
        p = PRICE.search(m.group(1))
        if p:
            out.append((p.group(1), 'pick'))
    m = re.search(r'<div class="mrow"><span>السعر</span><span class="mk[^"]*">\s*([\d,]{3,})', card)
    if m:
        out.append((m.group(1), 'marks'))
    for li in re.findall(r'<li>(.*?)</li>', card, re.S):
        plain = re.sub(r'<[^>]+>', ' ', li)
        if 'الأرخص' in plain or 'أرخص سعر' in plain:
            p = PRICE.search(plain)
            if p:
                out.append((p.group(1), 'pros'))
    return out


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
        for price, quoted, where in summary_pairs_by_name(s, cards):
            if price != quoted and (price, quoted) not in seen:
                seen.add((price, quoted))
                faults.append((path, 'summary-name', '-', price, quoted, where))
        for c in cards:
            own = card_price(c)
            if not own:
                continue
            for quoted, where in card_self_claims(c):
                if quoted != own and (own, quoted) not in seen:
                    seen.add((own, quoted))
                    faults.append((path, where, '-', own, quoted, ''))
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
