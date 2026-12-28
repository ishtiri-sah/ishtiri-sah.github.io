#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One definition of «a difference between two prices on this page».

The writer (sync-price-differences.py) and the gate (preference-claims.py) both ask this module,
so a value the writer computed can never be called typed by the gate. main, 27 Dec.
"""
import re

CARD = re.compile(r'<section class="model">(.*?)</section>', re.S)
NAME = re.compile(r'<h3>(.*?)</h3>', re.S)
PRICE = re.compile(r'<div class="priceline"><b>([\d,٠-٩]+)')
CLAIM = re.compile(r'(أغلى|أرخص)\s+(?:بـ)?([\d,٠-٩]+)\s*جنيه(?:\s*من\s+([^<،.]{2,40}))?')
# «أرخص من بوش بـ15,540 جنيه»: the referent comes before the number, so CLAIM never saw it and
# the number went unread on a page whose prices had moved (c95, 28 Dec).
CLAIM2 = re.compile(r'(أغلى|أرخص)\s+من\s+([^<،.]{2,40}?)\s+بـ([\d,٠-٩]+)\s*جنيه')
# «أرخص التلاتة بـ260 جنيه»: a group, not a name. The reader's reading is «cheapest against
# the next one up», so that is what the writer computes; there is nothing to guess.
CLAIM3 = re.compile(r'(أغلى|أرخص)\s+(التلاتة|الاتنين|التلات|الباقي|منهم|التاني|التانية|التانين)'
                    r'\s+بـ([\d,٠-٩]+)\s*جنيه')


def claims(text):
    """Every difference the text states, in the order it states them.

    One list for the writer and the gate: a number the writer computed cannot be called typed
    by the gate, and a shape the writer fixes cannot be invisible to the gate.
    """
    out = []
    for m in CLAIM.finditer(text):
        out.append({'m': m, 'dir': m.group(1), 'amt': m.group(2), 'ref': m.group(3), 'group': False})
    for m in CLAIM2.finditer(text):
        out.append({'m': m, 'dir': m.group(1), 'amt': m.group(3), 'ref': m.group(2), 'group': False})
    for m in CLAIM3.finditer(text):
        out.append({'m': m, 'dir': m.group(1), 'amt': m.group(3), 'ref': None, 'group': True})
    out.sort(key=lambda d: d['m'].start())
    return out


def num(s):
    return int(s.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')).replace(',', ''))


def fmt(n):
    return '{:,}'.format(n)


def norm(s):
    s = re.sub(r'<[^>]+>', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


def cards_of(t):
    out = []
    for m in CARD.finditer(t):
        b = m.group(1)
        n = NAME.search(b)
        p = PRICE.search(b)
        out.append({'span': (m.start(1), m.end(1)), 'body': b,
                    'name': norm(n.group(1)) if n else '',
                    'price': num(p.group(1)) if p else None})
    return out


def resolve(cards, me, ref):
    """The one other priced card the sentence names, or None when it is not certain."""
    if not ref:
        return None

    def bare(w):
        return w[2:] if w.startswith('ال') and len(w) > 4 else w
    words = [bare(w) for w in re.split(r'\s+', norm(ref)) if len(w) > 2]
    # «أرخص من لوجيتك M240»: the brand word sits in every sibling's name, so matching on ANY
    # word found two cards and the difference came out as unresolvable (c10, 28 Dec). The card
    # matching the most words wins, and only when it wins alone.
    scored = []
    for c in cards:
        if c is me or not c['price']:
            continue
        hits = sum(1 for w in words[:3] if w in c['name'])
        if hits:
            scored.append((hits, c))
    if not scored:
        return None
    top = max(h for h, _ in scored)
    best = [c for h, c in scored if h == top]
    return best[0] if len(best) == 1 else None
