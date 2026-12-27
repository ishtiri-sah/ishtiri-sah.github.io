#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One record per product per build: the resolver every price writer and every gate calls.

main, 26 Dec: «سطر «السعر:» والكارت والوصف والسكيما لازم كلهم يتولّدوا من نفس سجل القراءة الواحد
لنفس المنتج في نفس البناء».

Why a resolver and not a lookup by name: build/data/price-history.jsonl holds two shapes for the
same product - an old row keyed page "c01.html" with the card's short name, and a newer row keyed
page "c01" with the store's full title. Joining on the name finds the old row and reports a price
that was replaced two reads ago. The only stable identifier on both shapes is the store URL in
`source`, and every card carries that URL in its priceline link. So: join on the URL.
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HISTORY = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')


def norm_url(u):
    if not u:
        return ''
    u = u.strip().split('#')[0].split('?')[0]
    return u.rstrip('/').lower()


def norm_page(p):
    return (p or '').strip().lower().replace('.html', '')


def load():
    """Every record, newest first, with normalised keys."""
    out = []
    if not os.path.exists(HISTORY):
        return out
    for line in open(HISTORY, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
        except Exception:
            continue
        d['_url'] = norm_url(d.get('source'))
        d['_page'] = norm_page(d.get('page'))
        d['_read'] = (d.get('read_at') or '')[:19]
        out.append(d)
    out.sort(key=lambda d: d['_read'], reverse=True)
    return out


def newest_by_url(recs, url):
    u = norm_url(url)
    if not u:
        return None
    for d in recs:               # newest first
        if d['_url'] == u and d.get('price'):
            return d
    return None


def history_for_url(recs, url):
    """Every price this product has carried, newest first."""
    u = norm_url(url)
    seen, out = set(), []
    for d in recs:
        if d['_url'] != u or not d.get('price'):
            continue
        p = int(d['price'])
        if p in seen:
            continue
        seen.add(p)
        out.append((p, d['_read']))
    return out


PRICE_NEAR = re.compile(r'([\d,]{3,})\s*(?:ج\.م|جنيه)')


def price_numbers(text):
    return [int(m.replace(',', '')) for m in PRICE_NEAR.findall(text)]
