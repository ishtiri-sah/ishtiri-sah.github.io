#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One answer to one question: when was this page's price last read?

Five writers and five gates each answered it their own way — the page's own line, the section
record, the price history, the tile, the quote — and they disagreed on 32 tiles, 3 price dates
and 2 quotes in the same hour. This is the only place that answers it now.

    from read_date import page_read_date
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_CACHE = {}


def _newest():
    if _CACHE:
        return _CACHE['newest']
    newest = {}
    path = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        try:
            o = json.loads(line)
        except Exception:
            continue
        page, ra = o.get('page'), str(o.get('read_at') or '')
        if not page or not ra:
            continue
        if ra > newest.get(page, ('', None))[0]:
            newest[page] = (ra, o)
    _CACHE['newest'] = newest
    return newest


def page_read_date(page):
    """'YYYY-MM-DDTHH:MM' of the newest read for this page, or None when there is no read."""
    row = _newest().get(page)
    return row[0] if row else None


def page_read_row(page):
    row = _newest().get(page)
    return row[1] if row else None


AR = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر',
      'أكتوبر', 'نوفمبر', 'ديسمبر']


def arabic_date(iso):
    """'2026-12-25T07:26' -> '25 ديسمبر 2026'"""
    if not iso:
        return None
    y, m, d = iso[0:4], int(iso[5:7]), int(iso[8:10])
    return '%d %s %s' % (d, AR[m - 1], y)
