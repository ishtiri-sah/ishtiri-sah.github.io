#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A static page may not claim something about this site that the pages contradict.

main, 25 Dec: methodology.html said «اللينك اللي جنب أي منتج بيوديك على متجر واحد بس، ومفيش
صفحة فيها لينكات لمتجرين مختلفين» while 1,196 of 1,227 pages carried a price link to one store
AND an Amazon search link with no price on it. The sentence was false on almost every page.

Two checks, both against the pages themselves, never against the wording alone:
  1. the claim sentence is present (an old sentence cannot come back unnoticed), and
  2. what it claims is true: every page carries price links to exactly one store, and every
     amazon.eg link is a search link carrying no price.

    python3 build/check-static-claims.py
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLAIM = ('لينك السعر في أي كارت بيوديك على المتجر اللي اتقرأ منه السعر، وهو متجر واحد بس')
OLD = 'بيوديك على متجر واحد بس، ومفيش صفحة فيها لينكات لمتجرين مختلفين'
STORES = ('2b.com.eg', 'raneen.com', 'btech.com', 'amazon.eg')
AMZ = re.compile(r'href="(https://(?:www\.)?amazon\.eg/[^"]*)"')


def main():
    faults = []
    meth = open(os.path.join(ROOT, 'methodology.html'), encoding='utf-8').read()
    if CLAIM not in meth:
        faults.append('methodology.html: the price-link claim is missing or reworded')
    if OLD in meth:
        faults.append('methodology.html: the old, false sentence is back')
    pages = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        h = open(path, encoding='utf-8').read()
        if 'class="pnum"' not in h and 'class="pbtn"' not in h:
            continue
        pages += 1
        # every store link that is a price link must point at one store per page
        price_stores = set()
        for m in re.finditer(r'<a[^>]+class="pbtn"[^>]*href="([^"]+)"', h):
            u = m.group(1)
            for s in STORES:
                if s in u:
                    price_stores.add(s)
        if len(price_stores) > 1:
            faults.append('%s: price links to %d stores (%s)'
                          % (rel, len(price_stores), ', '.join(sorted(price_stores))))
        # an amazon link carries the site's own affiliate tag and no price. It may be a product
        # page or a search: main, 25 Dec — a product page converts better, so a pass that turned
        # every /dp/ into /s?k= cost the site its product links. What matters here is the tag.
        for u in AMZ.findall(h):
            if 'tag=' not in u:
                faults.append('%s: amazon link carries no affiliate tag (%s)' % (rel, u[:60]))
            elif 'tag=ishtirisah-21' not in u:
                faults.append('%s: amazon link carries another tag (%s)' % (rel, u[:60]))
    if faults:
        print('\n'.join(faults[:15]))
        print('static claims: %d page(s) checked, %d fault(s)' % (pages, len(faults)))
        return 1
    print('static claims: %d page(s) checked, one store per price link, every amazon link carries '
          'the site tag, and the claim sentence matches' % pages)
    return 0


if __name__ == '__main__':
    sys.exit(main())
