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
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'build', 'data', 'unavailable-now.json')
APPLY = '--apply' in sys.argv
MARK = '<!--unavailable-notice-->'


def notice(note):
    return (MARK + '<div class="unavail" style="border:2px solid #b45309;background:#fff7ed;'
            'border-radius:12px;padding:12px 14px;margin:10px 0 14px">'
            '<b style="color:#b45309">غير متوفر حاليًا</b> — '
            + note +
            '. السعر اللي تحت هو آخر سعر مقروء من صفحة المنتج بتاريخه، مش سعر بيع دلوقتي.</div>')


def main():
    if not os.path.exists(DATA):
        print('no data file:', os.path.relpath(DATA, ROOT))
        return
    data = json.load(open(DATA, encoding='utf-8'))
    for slug, meta in data.items():
        path = os.path.join(ROOT, 'prices', slug + '.html')
        if not os.path.exists(path):
            print('missing page:', slug)
            continue
        s = open(path, encoding='utf-8').read()
        i = s.find(MARK)
        if i >= 0:
            j = s.find('</div>', i) + len('</div>')
            # drop the newline that came with the notice, so a re-run does not pile up blank lines
            k = i - 1 if i and s[i - 1] == '\n' else i
            s = s[:k] + s[j:]
        box = s.find('<div class="pbx">')
        if box < 0:
            print('no price box:', slug)
            continue
        s = s[:box] + notice(meta.get('note', 'المتجر مش عارضه للبيع')) + '\n' + s[box:]
        if APPLY:
            open(path, 'w', encoding='utf-8').write(s)
        print(('marked ' if APPLY else 'would mark ') + slug)


if __name__ == '__main__':
    main()
