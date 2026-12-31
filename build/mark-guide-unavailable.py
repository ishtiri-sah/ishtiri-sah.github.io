#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A guide card for a product the store stopped selling says so, in the same box as everywhere.

Main, 23 Dec: c55 still offered a fridge that 2B had stopped selling — live link, struck-through
price, «خصم 29%» badge. The read said out of stock, the page did not. prices/ pages get that state
from build/data/unavailable-now.json through mark-unavailable.py; a guide quotes the same store
page inside a card and had no path to it at all, so the same defect sat on c41, c57 and c07.

The state comes from the newest read in price-history, the same source the price pages use. The
card is found by the store URL it carries; a guide that links only to Amazon (the phone guides do)
is matched on the model in the URL slug and the price of the read, and an ambiguous match is
reported instead of guessed.

Idempotent both ways: a card whose product is back in stock loses the box again.

    python3 build/mark-guide-unavailable.py [--apply]
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from availability import (MARK, SHOP, neutral_priceline, notice,  # noqa: E402
                          out_of_stock)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
# any store a guide quotes, not just the two it started with: a btech or fresh.com.eg card that
# went out of stock was invisible to this script and kept offering the product.
CARD = re.compile(r'<section class="model">.*?</section>', re.S)
BOX = re.compile(r'<div class="unavail"[^>]*data-src="([^"]*)"[^>]*>.*?</div>', re.S)
PICK = '<p class="pick">'
PRICELINE = '<div class="priceline">'
SKIP = {'404.html', 'index.html', 'sitemap.html'}
# a slug segment that is a model code, not a capacity: a07 and a16 are models, 4gb and 64gb are not
UNIT = re.compile(r'^\d+(gb|tb|mb|ml|l|w|mah|mm|cm|in|hz|kg|v|btu|inch|inch)$')


def guide_pages():
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
        name = os.path.basename(p)
        if name in SKIP or name.startswith('prices-'):
            continue
        out.append(p)
    return out


def model_tokens(src):
    """Model codes in a store URL slug: samsung-galaxy-a07-4gb-ram-64gb-black -> {'a07'}."""
    slug = src.rstrip('/').rsplit('/', 1)[-1].replace('.html', '')
    out = set()
    for part in re.split(r'[-_]', slug.lower()):
        if not part or UNIT.match(part) or not re.search(r'\d', part) or not re.search(r'[a-z]', part):
            continue
        if len(part) > 6:
            continue
        out.add(part)
    return out


class _Window(object):
    """A block of the page that stands in for a card when the page has no <section class="model">.

    main, 31 Dec: c48 quotes a product the store stopped selling, and the page has no card
    structure at all — only a heading and a priceline per product. The gate asked for a notice the
    writer could never place there. The writer now reads the page it is given: when there are no
    cards, the product's own block is the text from the heading before its link to the heading
    after it, and the notice goes at the top of that.
    """

    def __init__(self, text, start, end):
        self._text, self._start, self._end = text, start, end

    def group(self, n=0):
        return self._text

    def start(self):
        return self._start

    def end(self):
        return self._end


def window_for(html, src):
    """The block around a product link on a page that has no cards."""
    i = html.find(src)
    if i < 0:
        return None
    head = html.rfind('<div class="sec-h">', 0, i)
    start = head if head >= 0 else max(0, i - 1500)
    nxt = html.find('<div class="sec-h">', i)
    end = nxt if nxt >= 0 else min(len(html), i + 2000)
    return _Window(html[start:end], start, end)


def card_for(html, src, rec):
    """The one card that carries this read, or (None, why)."""
    cards = list(CARD.finditer(html))
    if not cards:
        # a guide with no card structure: the product's own block is the unit, and it is found by
        # its store link rather than by a section the page does not have
        w = window_for(html, src)
        if w is not None:
            return w, ''
        return None, 'the product link is not on the page' 
    by_url = [m for m in cards if src in m.group(0)]
    if len(by_url) == 1:
        return by_url[0], ''
    if len(by_url) > 1:
        return None, '%d cards carry the URL' % len(by_url)
    price = rec.get('price')
    tokens = model_tokens(src)
    if not price or not tokens:
        return None, 'no card carries the URL and the read has no model+price to match on'
    want = '{:,}'.format(int(price))
    hits = []
    for m in cards:
        text = re.sub('<[^>]+>', ' ', m.group(0)).lower()
        if want in m.group(0) and any(t in text.split() or t in text for t in tokens):
            hits.append(m)
    if len(hits) == 1:
        return hits[0], ''
    return None, '%d cards match %s at %s' % (len(hits), '/'.join(sorted(tokens)), want)


def put_box(card, src):
    """The notice goes at the top of the card, above the first claim about the product."""
    for anchor in (PICK, PRICELINE, '<div class="specstrip">'):
        i = card.find(anchor)
        if i >= 0:
            return card[:i] + notice({}, src=src) + '\n' + card[i:]
    return None


def main():
    dead = out_of_stock()
    marked = cleared = 0
    problems = []
    for path in guide_pages():
        rel = os.path.basename(path)
        html = open(path, encoding='utf-8').read()
        before = html
        want = {u for u in SHOP.findall(html) if u in dead}
        # take away a box whose product is back on sale: the log is the one source
        for m in list(BOX.finditer(html)):
            if m.group(1) not in want:
                html = html[:m.start()] + html[m.end():]
                cleared += 1
        for src in sorted(want):
            if 'data-src="%s"' % src in html:
                continue
            card, why = card_for(html, src, dead[src])
            if card is None:
                problems.append('%s: %s (%s)' % (rel, why, src))
                continue
            new = put_box(card.group(0), src)
            if new is None:
                problems.append('%s: the card has no price block to put the box above' % rel)
                continue
            if PRICELINE in new:
                new = neutral_priceline(new)
            html = html[:card.start()] + new + html[card.end():]
            marked += 1
        if html != before:
            if APPLY:
                open(path, 'w', encoding='utf-8').write(html)
            print(('%s ' % ('marked' if APPLY else 'would mark')) + rel)
    print('guide availability: %d box(es) %s, %d stale box(es) removed, %d problem(s)'
          % (marked, 'written' if APPLY else '[dry]', cleared, len(problems)))
    for p in problems:
        print('  PROBLEM ' + p)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
