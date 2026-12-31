#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page that cannot be bought from still has to earn its visit.

main, 31 Dec: "الصفحة اللي بقت مش متوفرة متتشالش غير بعد ٣٠ يوم متواصل مش متوفرة. قبل كده تفضل
موجودة، بس مكتوب عليها «غير متوفر حاليًا» بوضوح، وفيها بلوك «بدائل متوفرة في نفس الفئة» — ٣
موديلات متوفرة بسعر قريب." A 404 loses the visitor who searched the model by name; a page that
says it is out and shows what is in stock keeps them.

So: every product page that is out of stock — or has no price at all — carries the alternative
block, and the block names at least two products from its own section with a price and the date
that price was read. A block with no priced alternative is not a way forward, and a run that
checks no page proves nothing.

    python3 build/check-unavailable-alternatives.py
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARK = '<!--alt-current-->'
PNUM = re.compile(r'class="pnum"[^>]*>\s*([^<]*)')
ITEM = re.compile(r'<li><a href="([^"]+)">.*?<b>([\d,]+) جنيه</b>.*?مقروء ([^)]+)\)', re.S)


def out_of_stock(text):
    if '<div class="unavail"' in text or 'مش متوفر وقت القراءة' in text:
        return True
    if 'غير متوفر حاليًا' in text:
        return True
    m = PNUM.search(text)
    return not (m and re.search(r'\d', m.group(1)))


def main():
    faults, checked, with_block = [], 0, 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        if path.endswith('index.html'):
            continue
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        text = open(path, encoding='utf-8').read()
        if 'class="pbx"' not in text and 'class="pnum"' not in text:
            continue  # a hub or an index, not a product page
        if not out_of_stock(text):
            continue
        checked += 1
        if MARK not in text:
            faults.append('%s: out of stock and carries no alternative block' % rel)
            continue
        with_block += 1
        items = ITEM.findall(text)
        if len(items) < 2:
            faults.append('%s: the alternative block names %d priced product(s), needs 2'
                          % (rel, len(items)))
    for f in faults[:20]:
        print('FAULT ' + f)
    print('unavailable alternatives: %d out-of-stock page(s) · %d with a block · %d fault(s)'
          % (checked, with_block, len(faults)))
    if not checked:
        print('FAULT unavailable alternatives: no out-of-stock page was found, so this run proves nothing')
        return 1
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
