#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""An unavailable product has no price anywhere on its page.

main, 28 Dec: c21's mophie card said «المنتج مش متاح حاليًا» and the page still showed 2,039
in four places — the pick list, the marks row, the specs table and the summary sentence. A
number with no card behind it is the worst kind: it looks read.

The rule, shared by the writer and the gate so they cannot disagree:
  * a card with no price is one whose .priceline has no <b>
  * its pick-list entry, its marks «السعر» row, its specs-table price cell and the summary
    enumeration may hold no number at all
"""
import re

CARD = re.compile(r'<section class="model">(.*?)</section>', re.S)
NAME = re.compile(r'<h3>(.*?)</h3>', re.S)
PRICE_B = re.compile(r'<div class="priceline"><b>([\d,٠-٩]+)')
# a card is only "unavailable" when it says so. A phones page has no .priceline at all and
# carries «الفئة السعرية: 9,270 جنيه (سامسونج مصر)» — a price band, not a store price (c22).
UNAVAIL = re.compile(r'مش متاح|غير متاح|مش موجود')
MONEY = re.compile(r'[\d٠-٩][\d,٠-٩]{2,}\s*(?:ج\.م|جنيه)')
MODEL = re.compile(r'<span class="mdl"[^>]*>(.*?)</span>', re.S)
PRICE_ROW = re.compile(r'<tr><td data-label="المواصفة">السعر[^<]*</td>(.*?)</tr>', re.S)
CELL = re.compile(r'<td>(.*?)</td>', re.S)
SUM = re.compile(r'(السعر:\s*)([\d٠-٩][\d,٠-٩]*(?:\s*و\s*[\d٠-٩][\d,٠-٩]*)+)')


def text(s):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', s)).strip()


def cards_of(t):
    out = []
    for m in CARD.finditer(t):
        b = m.group(1)
        n = NAME.search(b)
        mo = MODEL.search(b)
        p = PRICE_B.search(b)
        out.append({'span': (m.start(1), m.end(1)), 'body': b,
                    'name': text(n.group(1)) if n else '',
                    'model': text(mo.group(1)) if mo else '',
                    'price': p.group(1) if p else None})
    return out


def unavailable(t):
    return [c for c in cards_of(t) if c['price'] is None and UNAVAIL.search(c['body'])]


def price_row_cells(t):
    m = PRICE_ROW.search(t)
    return m, (CELL.findall(m.group(1)) if m else [])
