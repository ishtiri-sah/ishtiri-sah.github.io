#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page that shows a price may not tell Google the price is not published.

Twenty-eight pages carried a description written the day their price was withdrawn — «مش منشور
دلوقتي» — and kept it after the price came back: the reader sees 449 in the box and Google reads
"not published". The description is rebuilt here from the page's own price block and read line,
with the same sentence the section builders write, so the two cannot disagree.

    python3 build/sync-meta-price.py [--apply]
"""
import glob
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
PNUM = re.compile(r'<p class="pnum"([^>]*)>\s*([\d,]+)\s*جنيه')
PLAB = re.compile(r'class="plab">(?:السعر على |سعر )([^<]+)')
PSRC = re.compile(r'class="psrc">([^<]*)')
DATE = re.compile(r'مقروء\s*(\d{1,2})\s+(\S+)\s+(\d{4})')
H1 = re.compile(r'<h1[^>]*>(.*?)</h1>', re.S)
DESC = re.compile(r'(<meta name="description" content=")([^"]*)(")')
OGD = re.compile(r'(<meta property="og:description" content=")([^"]*)(")')
TWD = re.compile(r'(<meta name="twitter:description" content=")([^"]*)(")')
STALE = ('مش منشور', 'السعر بيتحدّث', 'السعر غير معروض')


def clean(t):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', t)).strip()


def main():
    apply = APPLY
    fixed = looked = 0
    for path in sorted(glob.glob(os.path.join('prices', '**', '*.html'), recursive=True)):
        text = open(path, encoding='utf-8', errors='replace').read()
        if 'http-equiv="refresh"' in text or 'data-delisted="1"' in text:
            continue
        m = DESC.search(text)
        if not m:
            continue
        desc = m.group(2)
        if not any(w in desc for w in STALE):
            continue
        looked += 1
        pn = PNUM.search(text)
        if not pn or 'data-stale' in pn.group(1):
            continue  # the page really has no price; the description is telling the truth
        price = pn.group(2)
        psrc = PSRC.search(text)
        date = DATE.search(psrc.group(1)) if psrc else None
        lab = PLAB.search(text)
        if not date or not lab:
            print('cannot rebuild (no read date or store label): %s' % path)
            continue
        name = ''
        h1 = H1.search(text)
        if h1:
            name = clean(h1.group(1))
            name = re.sub(r'^سعر\s+', '', name)
            name = re.sub(r'\s+في مصر$', '', name)
        if not name:
            continue
        new = 'سعر %s على %s %s جنيه، مقروء %s %s %s مع حالة التوفر وتاريخ قراءة السعر.' % (
            name, html.unescape(lab.group(1)).strip(), price, date.group(1), date.group(2), date.group(3))
        out = text
        for rx in (DESC, OGD, TWD):
            out = rx.sub(lambda mm: mm.group(1) + html.escape(new, quote=True) + mm.group(3), out, count=1)
        if out != text:
            fixed += 1
            print('description rebuilt: %s' % path)
            if apply:
                open(path, 'w', encoding='utf-8').write(out)
    print('meta price: %d page(s) said «not published» with a price in the box · %d rebuilt%s'
          % (looked, fixed, '' if apply else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
