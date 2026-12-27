#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The four facts a section page's answer states, computed from the page itself.

A section answer says: how many prices the page carries, the cheapest, the dearest, and the newest
read date. Those are facts of the page, so they are computed here once and both the writer
(sync-section-answers.py) and the gate (check-section-answer.py) ask this module — two
implementations of "how many prices are on this page" always drift apart.

    from section_facts import facts
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DATE = r'(\d{1,2} (?:يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر) 20\d\d)'
ORDER = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر',
         'أكتوبر', 'نوفمبر', 'ديسمبر']


def fmt(n):
    return '{:,}'.format(n)


def facts(path):
    """(count, cheapest, dearest, newest read date or None) — None when the page has no prices."""
    s = open(os.path.join(ROOT, path), encoding='utf-8').read()
    # a price on these pages is a price cell, not every "N جنيه" in a heading such as
    # "أقل من 500 جنيه" — the bands would inflate the count and fake the cheapest price.
    prices = [int(x.replace(',', ''))
              for x in re.findall(r'<td class="num"[^>]*>\s*([\d,]{2,})\s*جنيه', s)]
    if not prices:
        prices = [int(x.replace(',', '')) for x in re.findall(r'<b>([\d,]{2,}) جنيه</b>', s)]
    # one price cell is not a price list: 120hz.html renders its phones another way and a single
    # stray cell made the answer say "1 موبايل" (27 Dec). A page this definition cannot read
    # returns None, and both the writer and the gate leave it alone instead of inventing a count.
    if len(prices) < 2:
        return None
    dates = re.findall(DATE, s)
    newest = None
    if dates:
        def key(d):
            day, month = d.split(' ')[0], d.split(' ')[1]
            return (ORDER.index(month), int(day))
        newest = max(dates, key=key)
    return len(prices), min(prices), max(prices), newest
