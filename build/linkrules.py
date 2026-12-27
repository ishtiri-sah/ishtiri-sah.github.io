#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One definition of "this page is the product the card names", for the refresher and the gate.

The refresher records what the store's page said (status, title, og:title); the verdict is computed
here from that record and the card's CURRENT name, so a corrected card is re-judged without another
fetch, and the two sides can never disagree.
"""
import re

BLOCKED = ('401', '403', '429')
SEARCH_PAGE = re.compile(r'نتائج البحث عن|search results|Search results')


def tokens(name):
    """The words that identify a product: model codes first, then long Arabic words."""
    latin = [t for t in re.findall(r'[A-Za-z0-9][A-Za-z0-9\-+/\.]{1,}', name)]
    arabic = re.findall(r'[\u0600-\u06FF]{4,}', name)
    return [t.lower() for t in latin[:6]] + arabic[:4]


def verdict(name, status, title, ogt):
    """(ok, why): ok is True, False, or None when the store refused or showed nothing."""
    if status in BLOCKED:
        return None, 'blocked %s' % status
    if status != '200':
        return False, 'status %s' % status
    if not title and not ogt:
        return None, 'empty title'
    # main, 27 Dec: a 200 that lands on the store's search results is as bad as a 404 - the reader
    # asked for a product and got a list. A category page has the same shape.
    if SEARCH_PAGE.search(title) or SEARCH_PAGE.search(ogt):
        return False, 'lands on a search or category page'
    blob = (title + ' ' + ogt).lower()
    toks = tokens(name)
    if not toks:
        return True, 'no token to compare'
    hit = [t for t in toks if t in blob]
    if hit:
        return True, 'matched %s' % ','.join(hit[:2])
    return False, 'title "%s" holds none of %s' % (title[:60], ','.join(toks[:3]))
