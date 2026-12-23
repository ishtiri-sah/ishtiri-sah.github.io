#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The one definition of «what date may this page claim for its prices».

A page may claim the day by which every price it quotes had been read at least once: the oldest
of the newest reads of the store pages it links. Two writers needed it — the guide sentences
(apply-article-reads.py) and the search snippet, which is the same sentence in the <meta> — and
one of them had a copy of the rule, so the snippet kept saying 15 December while the page said
23 December. The rule lives here once.

Main, 23 Dec: the description is generated from a source that does not follow the reads. It does
now: both the body sentence and the description take their date from this module, and the gate
runs the same code in --check mode.
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
AR = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر',
      'أكتوبر', 'نوفمبر', 'ديسمبر']
MONTH = {m: i + 1 for i, m in enumerate(AR)}
AR_DIGITS = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
# the shops whose prices we read; an amazon /s?k= search link carries no price of ours and can
# never have a read, so it is not part of the claim
SHOP = re.compile(r'https://(?:www\.)?(?:2b\.com\.eg|samsung\.com|raneen\.com)/[^"\s<]+')
# «مقروءة 23 ديسمبر 2026», «بأسعار 2B يوم 15 ديسمبر 2026», and a comparison table's
# «السعر 15 ديسمبر 2026» row label, which is the same claim in a cell
DATE = re.compile(r'((?:مقروءة?|بأسعار|أسعار|السعر)[^.<]{0,60}?)'
                  r'([0-9\u0660-\u0669]{1,2})\s+(' + '|'.join(AR) + r')\s+([0-9\u0660-\u0669]{4})')


def newest_by_source(log=LOG):
    best = {}
    with open(log, encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            try:
                o = json.loads(line)
            except ValueError:
                continue
            src = (o.get('source') or '').strip()
            if not src.startswith('http'):
                continue
            if (o.get('read_at') or '') > (best.get(src, {}).get('read_at') or ''):
                best[src] = o
    return best


def claim(html, best=None):
    """(claim, missing): the date the page may claim, and the quoted pages never read.

    claim is 'YYYY-MM-DD' or None when a quoted product has no read at all — then the page
    cannot claim a date, and guessing one is worse than leaving it alone.
    """
    best = best if best is not None else newest_by_source()
    urls = sorted(set(SHOP.findall(html)))
    if not urls:
        return None, []
    missing = [u for u in urls if u not in best]
    if missing:
        return None, missing
    return min(best[u]['read_at'] for u in urls)[:10], []


def claim_text(claim_date):
    y, m, d = claim_date.split('-')
    return '%d %s %s' % (int(d), AR[int(m) - 1], y)


def as_tuple(y, month_name, d):
    return (int(y), MONTH[month_name], int(d))
