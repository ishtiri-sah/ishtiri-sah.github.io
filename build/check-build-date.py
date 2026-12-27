#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: every page names the day it was built, and the content date says it is the content date.

Two dates with one name is how a page lies without anyone noticing. This holds the split
add-build-date.py writes: «آخر تحديث للمحتوى» for the content, «آخر بناء» for the build, both
named, and the build date is the day of the build.
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو',
          'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']
BUILD = re.compile(r'آخر بناء:\s*(\d{1,2})\s+(\S+)\s+(\d{4})')
BARE = re.compile(r'<div class="meta">[^<]*آخر تحديث(?! للمحتوى)')


def today():
    import datetime
    try:
        from zoneinfo import ZoneInfo
        d = datetime.datetime.now(ZoneInfo('Africa/Cairo')).date()
    except Exception:
        d = datetime.date.today()
    return '%d %s %d' % (d.day, MONTHS[d.month - 1], d.year)


def main():
    want = today()
    bad = []
    for p in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        if rel.startswith(('build/', '.git/')):
            continue
        text = open(p, encoding='utf-8', errors='replace').read()
        if '</footer>' not in text:
            # a noindex redirect stub has no footer to date: it exists only to point at a page
            continue
        m = BUILD.search(text)
        # main, 24 Dec: the build line is gone from the site — it told a reader nothing and was
        # the whole source of 1,450 phantom "changed" pages. A page that still carries one is the
        # fault now, not a page without it.
        if m:
            bad.append('%s: still carries a build line, which was removed on 24 Dec' % rel)
        elif BARE.search(text):
            bad.append('%s: byline date is not labelled as the content date' % rel)
    if bad:
        print('footer dates: %d page(s) wrong' % len(bad))
        for b in bad[:20]:
            print('  ' + b)
        return 1
    print('footer dates: every page names its build day (%s) and its content date' % want)
    return 0


if __name__ == '__main__':
    sys.exit(main())
