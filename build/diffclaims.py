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
    hits = [c for c in cards
            if c is not me and c['price'] and any(w in c['name'] for w in words[:2])]
    return hits[0] if len(hits) == 1 else None
