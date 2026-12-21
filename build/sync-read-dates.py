#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One product page, one read: every «مقروء» on it carries the date of the price it sits next to.

A prose paragraph written when the page was made keeps the date of that reading for ever, so a page
re-read this morning ends up saying 19 December in one line and 21 December in another. On a
single-product page there is only one read that matters, the newest, and every date follows it.

    python3 build/sync-read-dates.py [--apply]
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
     'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
DATE = re.compile(r'(مقروء(?:ة)?\s*)(\d{1,2})\s+(\S+)\s+(\d{4})')
PNUM = re.compile(r'<p class="pnum"')
# the clock of the newest read, taken from the source line the price sits on
SRC_CLOCK = re.compile(r'<p class="psrc">[^<]*الساعة\s*(\d{1,2}:\d{2}(?::\d{2})?)\s*'
                       r'(صباحاً|صباحًا|مساءً|مساء)')
CLOCK = re.compile(r'(مقروء[^<]{0,60}?الساعة\s*)\d{1,2}:\d{2}(?::\d{2})?\s*'
                   r'(صباحاً|صباحًا|مساءً|مساء)')


def main():
    apply = '--apply' in sys.argv
    changed = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.endswith('/index.html'):
            continue
        t = open(path, encoding='utf-8').read()
        if len(PNUM.findall(t)) != 1:
            continue          # a comparison page can honestly cite several reads
        flat = t.translate(AR)
        found = [(int(d), M[m], int(y)) for _, d, m, y in DATE.findall(flat) if m in M]
        if not found:
            continue
        newest = max(found)
        out = t
        for m in DATE.finditer(t.translate(AR)):
            d, mon, y = int(m.group(2)), m.group(3), int(m.group(4))
            if mon not in M or (d, M[mon], y) == newest:
                continue
            # rewrite in the original text, using the Arabic date of the newest read
            old = '%s %s %s' % (m.group(2), m.group(3), m.group(4))
            new = '%d %s %d' % (newest[0], m.group(3), newest[2])
            out = out.replace(old, new)
        sc = SRC_CLOCK.search(t)
        if sc:
            out = CLOCK.sub(lambda m: m.group(1) + sc.group(1) + ' ' + sc.group(2), out)
        if out != t:
            changed += 1
            if apply:
                open(path, 'w', encoding='utf-8').write(out)
    print('read dates: %d pages had a date that disagreed with their newest read%s'
          % (changed, '' if apply else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
