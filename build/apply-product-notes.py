#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Insert the editorial note for a product page, once.

The note is the 150 words a reader needs that the shop's own page never says: who the
product is for, who should skip it, and what to compare it against. It lives in
build/data/product-notes.json keyed by page path, and this script writes it into the page
between two markers so a second run replaces it instead of adding a second copy.

    python3 build/apply-product-notes.py
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import sys as _sys
_sys.path.insert(0, os.path.join(ROOT, 'build'))
from numfmt import normalize_number  # one definition of a number: build/numfmt.py
NOTES = os.path.join(ROOT, 'build', 'data', 'product-notes.json')
START = '<!-- note:start -->'
END = '<!-- note:end -->'


def main():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        'ps', os.path.join(ROOT, 'build', 'price-source.py'))
    ps = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ps)
    prices = ps.newest_by_page()
    notes = json.load(open(NOTES, encoding='utf-8'))
    # A mojibake character means the Arabic was damaged in transit: refuse to publish it.
    broken = [k for k, v in notes.items() if '\ufffd' in v]
    if broken:
        for k in broken:
            print('MOJIBAKE (U+FFFD) in', k)
        print('%d note(s) contain a replacement character; nothing was applied.' % len(broken))
        return 1
    done = 0
    APPLY_WRITE = True
    for rel, html_block in notes.items():
        # the whole note in one number system, not just the price paragraph: the note also
        # carries a second price line («أرخص … في الصفحة: ١٬1,199 جنيه») that the paragraph
        # substitution never saw, and 46 pages came out with half a number in each system
        html_block = normalize_number(html_block)
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            print('missing page:', rel)
            continue
        page = open(path, encoding='utf-8').read()
        # The note's "who is this for" line ends with the price. A note written on the day of an
        # old read must not keep that number when the page carries a newer one.
        hit = prices.get(rel)
        if hit:
            # The "who is this for" line always describes this page's own product, so the first
            # price in it is this product's price: take the newest read, whatever separator or
            # wording the note was written with ("أرخص سخان 50 لتر في القسم: 2,675 جنيه").
            def fix(m):
                para = m.group(0)
                return re.sub(r'[\d,]+\.?\d*(\s*جنيه)', '{:,}'.format(hit['price']) + r'\1', para, count=1)
            html_block = re.sub(r'<b>لمين الجهاز ده:</b>(?:(?!</p>).)*?</p>', fix, html_block, count=1)
        # A page that is not showing a price right now must not carry one in its note either:
        # a number with no read date next to it is exactly what the site's own rule forbids.
        mp = re.search(r'class="pnum">\s*([\d,]+)', page)
        if not mp:
            # The note is built on this page's price: who it is for at that number, what to
            # compare it with at that number. With no price on the page every figure in it is
            # an undated number, so the note comes out instead of sitting there unsourced.
            if START in page:
                page = re.sub(re.escape(START) + '.*?' + re.escape(END), '', page, flags=re.S)
                if APPLY_WRITE:
                    open(path, 'w', encoding='utf-8').write(page)
                done += 1
                print('%s: note removed, the page shows no price' % rel)
            continue
        block = START + html_block + END
        if START in page:
            page = re.sub(re.escape(START) + '.*?' + re.escape(END), block, page, flags=re.S)
        else:
            m = re.search(r'<div class="sec-h"><h2>قبل ما تحسم</h2></div>', page)
            if not m:
                print('no anchor in', rel)
                continue
            page = page[:m.start()] + block + page[m.start():]
        open(path, 'w', encoding='utf-8').write(page)
        done += 1
    print('notes applied:', done)


if __name__ == '__main__':
    import sys
    sys.exit(main() or 0)
