#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A price table shows the whole truth: the number, the day, and whether you can buy it.

main, 29 Dec: «سعر لمنتج مش متوفر بيبقى كذبة على الزائر». The row stays — it is data, and the
date next to the number is what makes it honest — but it has to say the product is gone.

Only rows that carry both a link to the product page and a price are touched: a list of links with
no numbers has nothing to qualify.

    python3 build/mark-table-unavailable.py [--apply]
"""
import glob
import importlib.util
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
MARK = '<span class="na">غير متوفر</span>'
spec = importlib.util.spec_from_file_location(
    'prune', os.path.join(ROOT, 'build', 'prune-related-unavailable.py'))
prune = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prune)

TR = re.compile(r'(<tr[^>]*>)(.*?)(</tr>)', re.S)
HREF = re.compile(r'href="(/[^"]+\.html)"')
PRICE = re.compile(r'[\d,]{3,}\s*(?:جنيه|ج\.م)')
CELL = re.compile(r'(<td[^>]*>)(.*?)(</td>)', re.S)


def rows(text):
    for m in TR.finditer(text):
        row = m.group(2)
        h = HREF.search(row)
        if not h:
            continue
        st = prune.state(os.path.join(ROOT, h.group(1).lstrip('/')))
        if st not in ('unavailable', 'no price'):
            continue
        if not PRICE.search(row):
            continue
        yield m, st


def main():
    changed = marked = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        if '/build/' in path or '/assets/' in path:
            continue
        text = open(path, encoding='utf-8').read()
        if '<tr' not in text:
            continue
        out = text
        hits = list(rows(text))
        for m, st in reversed(hits):
            row = m.group(2)
            if 'غير متوفر' in row or 'غير متاح' in row:
                continue
            cells = list(CELL.finditer(row))
            if not cells:
                continue
            target = None
            for c in cells:
                if PRICE.search(c.group(2)):
                    target = c
                    break
            if target is None:
                continue
            new_row = row[:target.end(2)] + ' ' + MARK + row[target.end(2):]
            out = out[:m.start(2)] + new_row + out[m.end(2):]
            marked += 1
        if out != text:
            changed += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(out)
    print('table rows %s: %d row(s) marked · %d page(s) changed'
          % ('marked' if APPLY else 'would mark', marked, changed))
    return 0


if __name__ == '__main__':
    sys.exit(main())
