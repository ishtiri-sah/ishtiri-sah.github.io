#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A struck price older than the price beside it comes off the page.

main, 31 Dec: «المشطوب والنسخة لازم يجوا من نفس القراية بالظبط». 240 pages print a «قبل الخصم»
that a read from an earlier day supplied while the price beside it is from a newer read — the page
mixes two days and promises a discount nobody saw that day. c43 said 20,449 next to «كان 27,249»
because the newest row for the page carried no `was` and the writer fell back to a 30 Dec one.

A page without a discount line is honest; a page with a discount from another day is not. So the
struck price goes until a read gives both numbers at once.

    python3 build/drop-stale-was.py [--apply]
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
APPLY = '--apply' in sys.argv
WAS = re.compile(r'\s*<span class="was">[^<]*</span>')
DISC = re.compile(r'\s*<span class="disc-ar">[^<]*</span>')
POLD = re.compile(r'\s*<span class="pold">.*?</span>', re.S)


def newest_without_was():
    newest = {}
    for line in open(LOG, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        page = r.get('page')
        if not page or not isinstance(r.get('price'), (int, float)):
            continue
        cur = newest.get(page)
        if cur is None or str(r.get('read_at') or '') >= str(cur.get('read_at') or ''):
            newest[page] = r
    return {p for p, r in newest.items() if not r.get('was')}


def main():
    stale = newest_without_was()
    changed = 0
    for rel in sorted(stale):
        p = os.path.join(ROOT, rel)
        if not os.path.exists(p):
            continue
        s = open(p, encoding='utf-8').read()
        new = DISC.sub('', WAS.sub('', POLD.sub('', s)))
        if new != s:
            changed += 1
            if APPLY:
                open(p, 'w', encoding='utf-8').write(new)
    print('stale struck prices: %d page(s) %s (their newest read has no old price)'
          % (changed, 'cleared' if APPLY else 'to clear'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
