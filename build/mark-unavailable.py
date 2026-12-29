#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A product the merchant has stopped stocking stays published.

The page still answers the search that finds it ("is this still sold?"), so it keeps its
last read price with its date, stays in the sitemap, and carries a plain notice at the
top saying it is not available right now. Removal is a decision for 30 days out, not for
the day the stock runs out.

Data: build/data/unavailable-now.json  — {"slug": {"since": "2026-12-17", "note": "..."}}
Run from the repo root: python3 build/mark-unavailable.py [--apply]
"""
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# the wording and the schema rewrite live in one module: a card in a guide and a prices/ page
# must say the same thing about the same state
from availability import (MARK, delisted_schema, neutral_box,  # noqa: E402
                          notice, out_of_stock_schema)

import importlib.util
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location('price_source', os.path.join(ROOT, 'build', 'price-source.py'))
_ps = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_ps)
NEWEST = _ps.newest_by_page()   # the price record: the one place a read is recorded
DATA = os.path.join(ROOT, 'build', 'data', 'unavailable-now.json')
APPLY = '--apply' in sys.argv
# The page's own read is the other half of the truth: a page whose structured data says
# OutOfStock is not available, whether or not anyone typed it into the JSON. Before this,
# the JSON alone decided, so 56 pages whose schema said OutOfStock had their notice
# stripped by this pass and were left claiming a price with no notice (main, 25 Dec).
OOS = re.compile(r'"availability"\s*:\s*"https://schema\.org/OutOfStock"')
# the other half of the same fact: the page's own read line
OOS_READ = re.compile(r'مش متوفر وقت القراءة')


def strip(path):
    """Take a notice out when the JSON no longer lists the page: the JSON is the one source.

    Until 19 Dec this pass only added notices, so a page whose mark was withdrawn kept the
    notice in its HTML for ever and the next build copied it forward. A pass that writes a
    state has to be able to un-write it.
    """
    s = open(path, encoding='utf-8').read()
    i = s.find(MARK)
    if i < 0:
        return False
    j = s.find('</div>', i) + len('</div>')
    if APPLY:
        open(path, 'w', encoding='utf-8').write(s[:i] + s[j:].lstrip('\n'))
    return True


def main():
    if not os.path.exists(DATA):
        print('no data file:', os.path.relpath(DATA, ROOT))
        return
    data = json.load(open(DATA, encoding='utf-8'))
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        slug = rel[len('prices/'):-len('.html')]
        if slug in data or rel.endswith('index.html'):
            continue
        s = open(path, encoding='utf-8').read()
        if MARK in s:
            if OOS.search(s):
                continue          # the page's own read says out of stock: the notice stays
            if strip(path):
                print('notice removed:', slug)
            continue
        if OOS.search(s):
            box = s.find('<div class="pbx"')
            if box < 0:
                print('no price box:', slug)
                continue
            if APPLY:
                open(path, 'w', encoding='utf-8').write(s[:box] + notice({}) + '\n' + s[box:])
            print(('notice added from the read: ' if APPLY else 'would add: ') + slug)
    for slug, meta in data.items():
        path = os.path.join(ROOT, 'prices', slug + '.html')
        if not os.path.exists(path):
            print('missing page:', slug)
            continue
        # a newer read that found the product in stock outranks this list: the list carries the
        # day the store stopped stocking it, not the last thing we saw (main, 25 Dec)
        hit = NEWEST.get('prices/' + slug + '.html')
        if (hit and not meta.get('headline')
                and str(hit.get('available', '')).lower() in ('in', 'in_stock', 'instock', 'available')):
            print('record says it is back, list not applied:', slug, hit.get('read_at'))
            continue
        s = open(path, encoding='utf-8').read()
        i = s.find(MARK)
        if i >= 0:
            j = s.find('</div>', i) + len('</div>')
            # drop the newline that came with the notice, so a re-run does not pile up blank lines
            k = i - 1 if i and s[i - 1] == '\n' else i
            s = s[:k] + s[j:]
        box = s.find('<div class="pbx"')
        if box < 0:
            # a delisted page often has no price box left. The structured data still has to
            # say what happened, or the page reads as a live offer with no price (25 Dec)
            if meta.get('headline'):
                fixed = delisted_schema(s)
                if fixed != s:
                    if APPLY:
                        open(path, 'w', encoding='utf-8').write(fixed)
                    print('schema marked discontinued:', slug)
            print('no price box:', slug)
            continue
        # no newline after the notice: the box below already starts its own line, and an
        # inserted newline is a blank line the page did not have before (29 Dec — the blank
        # line gate compares against the published build)
        s = s[:box] + notice(meta) + s[box:]
        if meta.get('headline'):
            s = delisted_schema(s)
        else:
            s = out_of_stock_schema(s)
            s = neutral_box(s)
        if APPLY:
            open(path, 'w', encoding='utf-8').write(s)
        print(('marked ' if APPLY else 'would mark ') + slug)


if __name__ == '__main__':
    main()
