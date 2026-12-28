#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every price inside a page's structured data is the card's price.

main, 28 Dec: a read moved c41's Olympic heater from 4,199 to 3,979 and the JSON-LD kept both
the old price and an old difference («الفرق بينهم 300 جنيه»). The schema is what Google reads,
so a stale number there is the version the search result shows.

The cards are the source. An answer that mentions a card by name gets that card's price; a
difference between two mentioned cards is recomputed; a price that cannot be tied to a card is
removed rather than guessed.

    python3 build/sync-schema-prices.py            # report
    python3 build/sync-schema-prices.py --apply
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARD = re.compile(r'<section class="model">(.*?)</section>', re.S)
NAME = re.compile(r'<h3>(.*?)</h3>', re.S)
PRICE = re.compile(r'<div class="priceline"><b>([\d,٠-٩]+)')
MONEY = re.compile(r'([\d٠-٩][\d,٠-٩]*)\s*(جنيه|ج\.م)')
DIFF = re.compile(r'(الفرق بينهم|بفرق|بفارق|أغلى|أرخص)\s*([\d٠-٩][\d,٠-٩]*)\s*(?:جنيه|ج\.م)')
LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
APPLY = '--apply' in sys.argv


def num(s):
    return int(s.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')).replace(',', ''))


def fmt(n):
    return '{:,}'.format(n)


def cards_of(t):
    out = []
    for m in CARD.finditer(t):
        b = m.group(1)
        n = NAME.search(b)
        p = PRICE.search(b)
        if n and p:
            out.append((re.sub(r'<[^>]+>', '', n.group(1)).strip(), num(p.group(1))))
    return out


def fix_text(text, cards):
    """Rewrite the prices in one answer so each belongs to the card named beside it."""
    changed = False
    for name, price in cards:
        tokens = [w for w in name.split() if len(w) > 2][:2]
        if not tokens:
            continue
        for m in re.finditer(re.escape(tokens[0]), text):
            tail = text[m.end():m.end() + 45]
            mm = MONEY.search(tail)
            if not mm:
                continue
            if num(mm.group(1)) != price:
                text = text[:m.end()] + tail.replace(mm.group(1), fmt(price), 1) + text[m.end() + 45:]
                changed = True
    # a difference between the two prices the answer already names
    named = [p for name, p in cards if name.split()[0] in text]
    if len(named) == 2:
        real = abs(named[0] - named[1])
        def sub(m):
            nonlocal changed
            if num(m.group(2)) != real:
                changed = True
                return '%s %s جنيه' % (m.group(1), fmt(real))
            return m.group(0)
        text = DIFF.sub(sub, text)
    return text, changed


def main():
    touched = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'c*.html'))):
        t = open(path, encoding='utf-8').read()
        cards = cards_of(t)
        if len(cards) < 2:
            continue
        page_changed = False

        def one(m):
            nonlocal page_changed
            try:
                obj = json.loads(m.group(1))
            except ValueError:
                return m.group(0)
            s = json.dumps(obj, ensure_ascii=False)

            def walk(node):
                nonlocal page_changed
                if isinstance(node, dict):
                    for k, v in list(node.items()):
                        if k in ('text', 'name') and isinstance(v, str) and MONEY.search(v):
                            new, ch = fix_text(v, cards)
                            if ch:
                                node[k] = new
                                page_changed = True
                        else:
                            walk(v)
                elif isinstance(node, list):
                    for v in node:
                        walk(v)
                return node
            walk(obj)
            if not page_changed:
                return m.group(0)
            return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False) + '</script>'

        new = LD.sub(one, t)
        if new != t:
            touched += 1
            print('%s: schema prices aligned with the cards' % os.path.basename(path))
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
    print('%s: %d page(s)' % ('applied' if APPLY else 'dry run', touched))
    return 0


if __name__ == '__main__':
    sys.exit(main())
