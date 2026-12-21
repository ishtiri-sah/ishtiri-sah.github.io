#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A row under a price-band heading must be inside that band.

On 21 Dec the baby hub said «أقل من 500 جنيه» over 183 rows reaching 25,839 EGP, and the cases
hub said «أقل من 100» over 134 rows reaching 3,599. The cause was a filler that appended every
missing row to the first table; the cause is fixed, this is the check that it stays fixed.

    python3 build/check-hub-bands.py
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
H2 = re.compile(r'<h2[^>]*>(.*?)</h2>', re.S)
TABLE = re.compile(r'<table class="cmp".*?</table>', re.S)
NUM = re.compile(r'([\d,]+)\s*(ألف)?')
ROW = re.compile(r'<tr\b[^>]*data-p="(\d+)"[^>]*>(.*?)</tr>', re.S)


def plain(s):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', s)).strip()


def bounds(label):
    t = label.translate(AR)
    nums = []
    t = t.replace('٬', ',')
    thousand = 'ألف' in t.replace('\u066c', ',')
    for m in NUM.finditer(t):
        digits = m.group(1).replace(',', '')
        if not digits:
            continue
        v = float(digits)
        if m.group(2) or 'ألف' in t:
            v *= 1000
        nums.append(v)
    if not nums:
        return None
    if re.search(r'أقل من|تحت|أرخص من', t):
        return 0, nums[0]
    if re.search(r'فوق|أكثر من|أعلى من', t):
        return nums[0], float('inf')
    if re.search(r'من|لـ|إلى', t) and len(nums) > 1:
        return nums[0], nums[1]
    return None


def main():
    faults = 0
    pages = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', 'index.html'), recursive=True)):
        text = open(path, encoding='utf-8').read()
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        seen_bands = 0
        heads = [(m.start(), plain(m.group(1))) for m in H2.finditer(text)]
        for i, (pos, label) in enumerate(heads):
            end = heads[i + 1][0] if i + 1 < len(heads) else len(text)
            seg = text[pos:end]
            tm = TABLE.search(seg)
            b = bounds(label)
            if not b or not tm:
                continue
            seen_bands += 1
            lo, hi = b
            for r in ROW.finditer(tm.group(0)):
                price = int(r.group(1))
                if not (lo <= price < hi):
                    faults += 1
                    name = plain(r.group(2))[:60]
                    print('FAIL %s: row %s (%s جنيه) sits under «%s»'
                          % (rel, name, '{:,}'.format(price), label))
        if seen_bands:
            pages += 1
    if faults:
        print('hub price bands: %d band pages checked, %d rows outside their band' % (pages, faults))
        return 1
    print('hub price bands: %d band pages checked, every row inside its band' % pages)
    return 0


if __name__ == '__main__':
    sys.exit(main())
