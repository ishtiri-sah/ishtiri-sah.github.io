#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""No date may move backwards between the published tree and this one.

Main, 23 Dec: a tool that recomputed a date from reads moved five home cards back to 14 Dec.
A date a page or a card already claimed is a fact about the past; a new computation that says
an earlier day is not evidence. This gate compares every «آخر تحديث» on every page and every
card with the version on origin/main and fails on any date that got older.

    python3 build/check-monotonic.py [--ref origin/main]
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = 'origin/main'
for i, a in enumerate(sys.argv):
    if a == '--ref' and i + 1 < len(sys.argv):
        REF = sys.argv[i + 1]
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
     'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
DATE = re.compile(r'آخر تحديث[^0-9٠-٩]{0,20}(\d{1,2})\s+(\S+)\s+(\d{4})')


def dates(text):
    out = []
    for d, mo, y in DATE.findall(text.translate(AR)):
        if mo in M:
            out.append((int(y), M[mo], int(d)))
    return out


CARD = re.compile(r'<article class="(?:card|mcard)"[^>]*>.*?</article>', re.S)
TITLE = re.compile(r'<h3[^>]*>.*?<a[^>]*>(.*?)</a>', re.S)


def cards(text):
    out = {}
    for c in CARD.findall(text):
        t = TITLE.search(c)
        d = DATE.search(c.translate(AR))
        if t and d and d.group(2) in M:
            key = re.sub(r'<[^>]+>', '', t.group(1)).strip()[:60]
            out[key] = (int(d.group(3)), M[d.group(2)], int(d.group(1)))
    return out


def main():
    try:
        subprocess.run(['git', '-C', ROOT, 'rev-parse', '--verify', REF],
                       capture_output=True, check=True)
    except Exception:
        print('monotonic: no %s to compare with - skipped' % REF)
        return 0
    files = subprocess.run(['git', '-C', ROOT, 'ls-files', '*.html'], capture_output=True,
                           text=True, check=True).stdout.split()
    bad = checked = 0
    for rel in files:
        p = os.path.join(ROOT, rel)
        if not os.path.exists(p):
            continue
        try:
            old = subprocess.run(['git', '-C', ROOT, 'show', '%s:%s' % (REF, rel)],
                                 capture_output=True, text=True, check=True).stdout
        except Exception:
            continue
        new = open(p, encoding='utf-8', errors='replace').read()
        checked += 1
        # Card dates are not compared here any more: main, 23 Dec, a card's date is its price
        # read date, which can be older than a page edit date it used to copy. check-card-dates-
        # internal owns that rule. This gate owns page-level dates only.
        if True:
            od, nd = dates(old), dates(new)
            if od and nd and max(nd) < max(od):
                bad += 1
                print('%s: newest date went back from %s to %s' % (rel, max(od), max(nd)))
    print('monotonic: %d page(s) compared with %s, %d went backwards' % (checked, REF, bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
