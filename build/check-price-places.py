#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One price, one place: every price a page states must be the price in its own record.

A page states its price in the price block, in the structured data, in the title and the
description, in the sentence under the heading, in the note at the bottom and in the history
block. Writers each knew two or three of them, so a page could print 5,999 in the prose and
6,299 in its own price block. This asks the page for every price it states and compares them
all with the record.

The history block is history and is read by its own gate; mentions of a past move
(«نزل من», «أعلى سعر», «أقل سعر») are history too.

    python3 build/check-price-places.py [--verbose]
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIST = re.compile(r'<!--history:start-->.*?<!--history:end-->', re.S)
PRICE = re.compile(r'([\d]{1,3}(?:,\d{3})*)\s*جنيه')
PAST = ('نزل من', 'طلع لـ', 'أعلى سعر', 'أقل سعر', 'كان', 'بدل', 'وفر', 'قبل')


def records(section):
    path = os.path.join(ROOT, 'build', 'data', 'section-%s.json' % section)
    if not os.path.exists(path):
        return {}
    data = json.load(open(path, encoding='utf-8'))
    return {r.get('slug'): r for r in data if isinstance(r, dict) and r.get('slug')}


def main():
    verbose = '--verbose' in sys.argv
    faults, checked = [], 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        if path.endswith('index.html'):
            continue
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        parts = rel.split('/')
        if len(parts) < 3:
            continue
        section, slug = parts[1], parts[-1][:-5]
        rec = records(section).get(slug)
        if not rec or not rec.get('price'):
            continue
        want = int(rec['price'])
        text = open(path, encoding='utf-8').read()
        body = HIST.sub(' ', text)
        seen = set()
        for m in PRICE.finditer(body):
            val = int(m.group(1).replace(',', ''))
            if val == want:
                continue
            ctx = body[max(0, m.start() - 30):m.start()]
            if any(p in ctx for p in PAST):
                continue
            seen.add(val)
        checked += 1
        if seen:
            faults.append('%s: states %s but its record says %s'
                          % (rel, ', '.join(str(v) for v in sorted(seen)), want))
    for f in faults[:5 if not verbose else len(faults)]:
        print('FAULT ' + f)
    print('price places: %d section pages checked · %d fault(s)' % (checked, len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
