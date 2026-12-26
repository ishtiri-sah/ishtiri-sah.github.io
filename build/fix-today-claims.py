#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""«النهاردة» is a claim about the day the page is read, and it goes stale overnight.

A description written while a price was read the same day says «مقروء … النهاردة 22 ديسمبر». Three
days later the page still says «today» about a read that is not today. The word is dropped unless
the date that follows it is today.

    python3 build/fix-today-claims.py [--apply]
"""
import datetime
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس',
          'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
TODAY = re.compile(r'النهاردة\s+(\d{1,2})\s+(\S+)\s+(\d{4})')
today = datetime.date.today()


def main():
    fixed = 0
    for path in sorted(glob.glob('**/*.html', recursive=True)):
        if path.startswith(('build/', '.git/')):
            continue
        s = open(path, encoding='utf-8', errors='replace').read()
        if 'النهاردة' not in s:
            continue

        def rep(m):
            d = m.group(1).translate(AR)
            try:
                when = datetime.date(int(m.group(3)), MONTHS.index(m.group(2)) + 1, int(d))
            except (ValueError, IndexError):
                return m.group(0)
            if when == today:
                return m.group(0)
            return '%s %s %s' % (m.group(1), m.group(2), m.group(3))

        new = TODAY.sub(rep, s)
        if new != s:
            fixed += 1
            print('stale «النهاردة» removed: %s' % path)
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
    print('today claims: %d page(s) fixed%s' % (fixed, '' if APPLY else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
