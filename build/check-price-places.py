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
# the alternatives block on an out-of-stock page names other products' prices on purpose, with
# their own read dates (main, 31 Dec). They are not this page's price and are checked against
# those products' records by check-unavailable-alternatives.py, so they are read out of the body
# here instead of being excused number by number.
ALT = re.compile(r'<!--alt-current-->.*?</div>', re.S)
# the note block compares this page with the models beside it, and every number in it is checked
# against the newest read of the product it names by check-note-numbers.py — one owner per rule
NOTE = re.compile(r'<!-- note:start -->.*?<!-- note:end -->', re.S)
PRICE = re.compile(r'([\d]{1,3}(?:,\d{3})*)\s*جنيه')
PAST = ('نزل من', 'طلع لـ', 'أعلى سعر', 'أقل سعر', 'كان', 'بدل', 'وفر', 'قبل')
# A page compares itself with the models beside it and names their prices, and it says how much
# cheaper or dearer one of them is. Those numbers are not this page's price: a delta is a
# difference, and another model's price is that model's record, not this one's. Both are only
# excused when they are provably about something else: a delta carries أرخص/أغلى/فرق right
# before the number, and another model's price must equal that model's own record in the same
# section. Anything else is still a fault, so a stale comparison number still fails.
DELTA_BEFORE = re.compile(r'(?:أرخص|أغلى|فرق)\s*(?:منه\s*)?(?:بـ?)?$')
DELTA_AFTER = re.compile(r'^\s*(?:جنيه\s*)?(?:زيادة|أقل|أرخص|أغلى|فرق)')
CUE = ('موديل مختلف', 'قارنه', 'بديل', 'في الصفحة أرخص', 'مقارنة')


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
        section_recs = records(section)
        rec = section_recs.get(slug)
        if not rec or not rec.get('price'):
            continue
        want = int(rec['price'])
        others = {int(r['price']) for k, r in section_recs.items()
                  if k != slug and r.get('price') and str(r['price']).isdigit()}
        text = open(path, encoding='utf-8').read()
        body = NOTE.sub(' ', ALT.sub(' ', HIST.sub(' ', text)))
        seen = set()
        for m in PRICE.finditer(body):
            val = int(m.group(1).replace(',', ''))
            if val == want:
                continue
            ctx = body[max(0, m.start() - 30):m.start()]
            if any(p in ctx for p in PAST):
                continue
            if DELTA_BEFORE.search(ctx) or DELTA_AFTER.match(body[m.end():m.end() + 30]):
                continue
            wide = body[max(0, m.start() - 200):m.end() + 40]
            if val in others and any(c in wide for c in CUE):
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
