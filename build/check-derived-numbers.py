#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a number the page works out from its prices must equal the prices on the page.

main, 29 Dec: two prices were corrected and the gate run was green, while two sentences that
subtract those prices kept the old results — «أرخص بـ4,371» when the difference was 5,756, and
«الفرق بين أول واحد والتاني 11,901» when it was 11,801. Every gate read the prices; none read the
sentences built from them, so the page contradicted itself on the live site.

Each sentence is recomputed from the prices in the same section, never from a typed number:

  «أرخص من X بـN»  /  «أرخص N جنيه من X»   ->  |price(subject) - price(X)|
  «أغلى من X بـN»  /  «أغلى N جنيه من X»   ->  |price(subject) - price(X)|
  «الفرق بين أول واحد والتاني N»            ->  price(second) - price(first)
  «الفرق في السعر N»                        ->  highest - lowest

A sentence that names a product the page does not price, or a difference with no prices to
recompute from, is a fault too: a gate that cannot check a claim must not pass it.

    python3 build/check-derived-numbers.py
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARD = re.compile(r'<section class="model">(.*?)</section>', re.S)
H3 = re.compile(r'<h3>(.*?)</h3>', re.S)
MONEY = re.compile(r'<b>([\d,]+) ج\.م</b>')
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')

# A label is matched by finding which product name the sentence actually names at that spot,
# not by capturing free text: «أغلى 1,499 جنيه من كينوود بملحقات ماركة…» names كينوود, and a
# greedy capture ran on into the next clause (29 Dec, first run of this gate).
CHEAPER = re.compile(r'أرخص\s+من\s+')
CHEAPER_AFTER = re.compile(r'أرخص\s+([\d,]+)\s*جنيه\s*من\s+')
PRICIER = re.compile(r'أغلى\s+من\s+')
PRICIER_AFTER = re.compile(r'أغلى\s+([\d,]+)\s*جنيه\s*من\s+')
AFTER = re.compile(r'\s*بـ\s*([\d,]+)')
FIRST_SECOND = re.compile(r'الفرق بين أول واحد والتاني\s*([\d,]+)')
SPREAD = re.compile(r'الفرق في السعر\s*([\d,]+)')


def clean(t):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', t)).strip()


def num(t):
    return int(t.replace(',', '').translate(AR))


def money(n):
    return '{:,}'.format(int(n))


def match_name(text, cards):
    """The product a sentence names at this spot, by the longest run of words they share.

    Card names carry the store's own wording («يونيون اير 205 لتر نوفروست») while the sentence
    says «يونيون اير 205 لتر», so the tie is the longest shared opening run of words, at least two.
    """
    strip = '،.,؛:()«»"'
    words = [w.strip(strip) for w in text.split()]
    best = None
    for name, price, _ in cards:
        cw = [w.strip(strip) for w in name.split()]
        n = 0
        while n < len(cw) and n < len(words) and cw[n] == words[n]:
            n += 1
        if n >= 2 and (best is None or n > best[2]):
            best = ((name, price), ' '.join(words[:n]), n)
    if not best:
        # the sentence may lead with the model («S26 Ultra») while the card leads with the brand
        # («سامسونج S26 Ultra»): look for the sentence's opening words anywhere in a card name
        for k in (3, 2):
            if len(words) >= k:
                probe = ' '.join(words[:k])
                bare = ' '.join(w.lstrip('ال') for w in words[:k])
                hits = [c for c in cards if probe in c[0] or bare in c[0]]
                if len(hits) > 1:
                    # «الباند 11» fits both «هواوي باند 11» and «هواوي باند 11 Pro»: the shorter
                    # name is the one it names, and if two are equally short it stays unresolved
                    shortest = min(len(c[0].split()) for c in hits)
                    hits = [c for c in hits if len(c[0].split()) == shortest]
                if len(hits) == 1:
                    return (hits[0][0], hits[0][1]), probe
    if not best and words:
        # a sentence may name the brand alone («أغلى 400 جنيه من السامسونج»). That is a tie only
        # when exactly one card on the page carries that word; two cards sharing it stay unresolved
        # and are left alone rather than guessed at.
        w = words[0]
        if len(w) >= 3:
            hits = [c for c in cards if w in c[0].split() or w.lstrip('ال') in c[0]]
            if len(hits) == 1:
                return (hits[0][0], hits[0][1]), w
    if not best:
        return None, ''
    return best[0], ' '.join(words[:best[2]])


def main():
    faults = pages = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'c*.html'))):
        text = open(path, encoding='utf-8').read()
        cards = []
        for m in CARD.finditer(text):
            block = m.group(1)
            name = clean(H3.search(block).group(1)) if H3.search(block) else ''
            price = MONEY.search(block)
            if name and price:
                cards.append((name, num(price.group(1)), block))
        if len(cards) < 2:
            continue
        pages += 1
        rel = os.path.basename(path)
        prices = [c[1] for c in cards]

        def find_card(label):
            label = clean(label)
            best = None
            for name, price, _ in cards:
                if label and (label in name or name in label):
                    best = (name, price)
            if best:
                return best
            # the sentence may name only the model («H50 Pro») while the card says «شاومي H50 Pro»
            tail = label.split()[-2:]
            for name, price, _ in cards:
                if all(w in name for w in tail):
                    return (name, price)
            return None

        for name, price, block in cards:
            flat = clean(block).translate(AR)
            for marker, after, want_kind in ((CHEAPER, CHEAPER_AFTER, 'cheaper'),
                                             (PRICIER, PRICIER_AFTER, 'pricier')):
                for m in marker.finditer(flat):
                    rest = flat[m.start():]
                    got = AFTER.match(rest[len(m.group(0)):])
                    if not got:
                        continue        # no figure here («أرخص من باقة التلات قطع»): nothing to check
                    rest = flat[m.end():]
                    other, tail = match_name(rest, cards)
                    if not other:
                        faults += 1
                        print(' %s: «%s» names a product the page does not price'
                              % (rel, flat[m.start():m.start() + 60]))
                        continue
                    tail = rest[len(tail):]
                    claimed = num(got.group(1))
                    want = abs(price - other[1])
                    if want != claimed:
                        faults += 1
                        print(' %s: %s says %s %s, the prices say %s (%s %s vs %s %s)'
                              % (rel, name[:22], want_kind, money(claimed), money(want),
                                 name[:16], money(price), other[0][:16], money(other[1])))
                for m in after.finditer(flat):
                    rest = flat[m.end():]
                    other, tail = match_name(rest, cards)
                    if not other:
                        faults += 1
                        print(' %s: «%s» names a product the page does not price'
                              % (rel, flat[m.start():m.start() + 60]))
                        continue
                    claimed = num(m.group(1))
                    want = abs(price - other[1])
                    if want != claimed:
                        faults += 1
                        print(' %s: %s says %s %s, the prices say %s (%s %s vs %s %s)'
                              % (rel, name[:22], want_kind, money(claimed), money(want),
                                 name[:16], money(price), other[0][:16], money(other[1])))
            for m in FIRST_SECOND.finditer(flat):
                claimed = num(m.group(1))
                want = prices[1] - prices[0]
                if claimed != want:
                    faults += 1
                    print(' %s: «الفرق بين أول واحد والتاني» says %s, the prices say %s'
                          % (rel, money(claimed), money(want)))
            for m in SPREAD.finditer(flat):
                claimed = num(m.group(1))
                want = max(prices) - min(prices)
                if claimed != want:
                    faults += 1
                    print(' %s: «الفرق في السعر» says %s, the prices say %s'
                          % (rel, money(claimed), money(want)))
        # a summary sentence can sit outside every card: scan the page as a whole too
        flat_page = clean(text).translate(AR)
        for m in FIRST_SECOND.finditer(flat_page):
            claimed = num(m.group(1))
            want = prices[1] - prices[0]
            if claimed != want:
                faults += 1
                print(' %s: «الفرق بين أول واحد والتاني» says %s, the prices say %s'
                      % (rel, money(claimed), money(want)))
        for m in SPREAD.finditer(flat_page):
            claimed = num(m.group(1))
            want = max(prices) - min(prices)
            if claimed != want:
                faults += 1
                print(' %s: «الفرق في السعر» says %s, the prices say %s'
                      % (rel, money(claimed), money(want)))
    if pages == 0:
        print('derived numbers: 0 comparison page(s) read — the gate compared nothing')
        return 1
    if faults:
        print('derived numbers: %d fault(s) across %d comparison page(s)' % (faults, pages))
        return 1
    print('derived numbers: %d comparison page(s), every worked-out number equals its prices'
          % pages)
    return 0


if __name__ == '__main__':
    sys.exit(main())
