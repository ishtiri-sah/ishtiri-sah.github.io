#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A date on the site reads «23 ديسمبر 2026», never «2026 ديسمبر 23».

page-dates.py found two pages whose «آخر تحديث للمحتوى» line read «2026 ديسمبر 23» and could not
parse it. The same shape sits on 25 pages, and every one of them shows a date that reads as a
typo to an Arabic reader. Nothing here guesses a date: the three parts are already there, so the
fix is a reorder, and a line that does not parse is reported instead of touched.

    python3 build/fix-year-first-dates.py [--apply | --check]
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
CHECK = '--check' in sys.argv
MONTHS = 'يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر'
# year first, then the month name, then the day: the order no Arabic date uses
YEAR_FIRST = re.compile(r'\b(20\d{2})\s+(' + MONTHS + r')\s+([0-9٠-٩]{1,2})\b')


def pages():
    for p in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        if rel.startswith(('build/', '.git/')):
            continue
        yield rel, p


def main():
    fixed = pages_changed = 0
    for rel, path in pages():
        text = open(path, encoding='utf-8').read()
        hits = YEAR_FIRST.findall(text)
        if not hits:
            continue
        new = YEAR_FIRST.sub(lambda m: '%s %s %s' % (m.group(3), m.group(2), m.group(1)), text)
        if new != text:
            fixed += len(hits)
            pages_changed += 1
            print(('fixed ' if APPLY else 'would fix ') + rel + ': %d date(s)' % len(hits))
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
    print('year-first dates: %d date(s) on %d page(s)%s'
          % (fixed, pages_changed, '' if APPLY else ' (dry run)'))
    if CHECK:
        return 1 if fixed else 0
    return 0


if __name__ == '__main__':
    sys.exit(main())
