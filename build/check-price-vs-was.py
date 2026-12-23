#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: the current price may never be the struck-through price.

Main, 23 Dec, after a 2b page handed back the old price where the live price was asked for: a
page that prints «قبل الخصم 13,399» and «13,399» as the current price shows the reader a number
that is not for sale. Two shapes are faults:

  * a price box whose number equals the «قبل الخصم» on the same page,
  * a price box whose number equals the `old` price its section's data records.

A page with no struck-through price and no `old` in its data has nothing to compare and is not
judged here.

    python3 build/check-price-vs-was.py
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
BOX = re.compile(r'class="pnum"[^>]*>\s*([\d,]+)\s*جنيه')
WAS = re.compile(r'class="(?:was|old)"[^>]*>\s*([\d,]+)\s*جنيه')
LINE = re.compile(r'<div class="priceline"><b>([\d,]+) ج\.م</b><span class="was">([\d,]+) ج\.م</span>')


def num(s):
    return int(float(str(s).replace(',', '')))


def main():
    old_by_slug = {}
    for f in glob.glob(os.path.join(ROOT, 'build', 'data', 'section-*.json')):
        try:
            recs = json.load(open(f, encoding='utf-8'))
        except (ValueError, OSError):
            continue
        for r in recs if isinstance(recs, list) else []:
            if r.get('old') and r.get('slug'):
                old_by_slug[r['slug']] = num(r['old'])
    faults = []
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.startswith(('build/', '.git/')):
            continue
        text = open(path, encoding='utf-8', errors='replace').read().translate(AR)
        box = BOX.search(text)
        was = WAS.search(text)
        if box and was and num(box.group(1)) == num(was.group(1)):
            faults.append('%s: current price %s is its own struck-through price' % (rel, box.group(1)))
            continue
        slug = os.path.basename(rel)[:-5]
        if box and slug in old_by_slug and num(box.group(1)) == old_by_slug[slug]:
            faults.append('%s: current price %s equals the old price in its section data'
                          % (rel, box.group(1)))
        for cur, was_v in LINE.findall(text):
            if num(cur) == num(was_v):
                faults.append('%s: priceline shows %s as both the price and the old price' % (rel, cur))
    if faults:
        print('price vs struck-through: %d fault(s)' % len(faults))
        for f in faults[:15]:
            print('  ' + f)
        return 1
    print('price vs struck-through: no page shows its old price as the current one')
    return 0


if __name__ == "__main__":
    sys.exit(main())
