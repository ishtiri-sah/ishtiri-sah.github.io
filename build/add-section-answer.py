#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The answer a section page never had.

main, 26 Dec: Google crawled /prices/baby/, /prices/cases/, /prices/chargers/ and /prices/120hz.html
and refused to index them. Three of the four are section pages that were a list of prices with a
template above it. A section page has to answer the question it is named after, in its own words,
with numbers that are on the page and dated, and point at the pages a reader needs next.

Input: build/data/section-answers.json
  {"prices/baby/index.html": {"answer": "...", "links": [["/prices/kitchen/", "أدوات المطبخ"], ...]}}

Idempotent: a page that already carries the block is left alone.

    python3 build/add-section-answer.py [--apply]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
DATA = 'build/data/section-answers.json'
MARK = '<!--section-answer-->'


def main():
    if not os.path.exists(DATA):
        print('section answer: no data file')
        return 0
    data = json.load(open(DATA, encoding='utf-8'))
    placed = 0
    for page, d in sorted(data.items()):
        if not os.path.exists(page):
            print('missing page: %s' % page)
            continue
        s = open(page, encoding='utf-8').read()
        if MARK in s:
            # the sentence is placed once; its numbers change as the price list changes, so a
            # page that already carries the block gets the current text, not the old one
            i = s.find(MARK)
            j = s.find('</div>', i)
            if j < 0:
                continue
            block = s[i:j + 6]
            links = ' · '.join('<a href="%s">%s</a>' % (u, t) for u, t in d['links'])
            want = (MARK + '<div class="sans" style="border-right:3px solid #0f766e;padding:2px 12px;'
                    'margin:10px 0 16px"><p>%s</p><p style="font-size:15px">اقرأ كمان: %s</p></div>'
                    % (d['answer'], links))
            if want != block:
                placed += 1
                if APPLY:
                    open(page, 'w', encoding='utf-8').write(s[:i] + want + s[j + 6:])
            continue
        m = s.find('</h1>')
        if m < 0:
            print('no h1, skipped: %s' % page)
            continue
        links = ' · '.join('<a href="%s">%s</a>' % (u, t) for u, t in d['links'])
        block = (MARK + '<div class="sans" style="border-right:3px solid #0f766e;padding:2px 12px;'
                 'margin:10px 0 16px"><p>%s</p><p style="font-size:15px">اقرأ كمان: %s</p></div>'
                 % (d['answer'], links))
        s = s[:m + 5] + block + s[m + 5:]
        placed += 1
        print('section answer placed: %s' % page)
        if APPLY:
            open(page, 'w', encoding='utf-8').write(s)
    print('section answer: %d page(s)%s' % (placed, '' if APPLY else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
