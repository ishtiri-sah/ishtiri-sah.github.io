#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Name the two dates on every page: when the content changed, and when the page was built.

Main, 23 Dec: the footer date came from the generator's content date, so 1,134 pages said
«آخر تحديث 22 ديسمبر» on a day the site was rebuilt. Stamping the build date onto that same
line would have made every page claim it changed today, every day — and build-sitemaps.py reads
that line for each page's lastmod, so the sitemap would have promised Google a change that did
not happen. The two facts are separate, so they get separate, named lines:

  «آخر تحديث للمحتوى: 22 ديسمبر 2026»   the day the content last changed (the sitemap's lastmod)
  «آخر بناء: 23 ديسمبر 2026»            the day this file was generated

The availability line («آخر فحص للتوفر: …») is untouched: it is a third, different fact.

    python3 build/add-build-date.py            # report only
    python3 build/add-build-date.py --apply    # rewrite the pages
"""
import datetime
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو',
          'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']
BUILD = re.compile(r'آخر بناء:?\s*\d{1,2}\s+\S+\s+\d{4}')
META = re.compile(r'(<div class="meta">)(.*?)(</div>)', re.S)


def build_date():
    try:
        from zoneinfo import ZoneInfo
        today = datetime.datetime.now(ZoneInfo('Africa/Cairo')).date()
    except Exception:
        today = datetime.date.today()
    return '%d %s %d' % (today.day, MONTHS[today.month - 1], today.year)


def pages():
    for p in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        if rel.startswith(('build/', '.git/')):
            continue
        yield rel, p


def relabel(text):
    """«آخر تحديث» inside the byline means the content; say so."""
    def fix(m):
        body = m.group(2)
        body = re.sub(r'آخر تحديث(?! للمحتوى)(\s*:?\s*)', r'آخر تحديث للمحتوى: ', body)
        return m.group(1) + body + m.group(3)
    return META.sub(fix, text)


def stamp(text, date):
    line = '<div class="wrap"><p class="buildline">آخر بناء: %s</p></div>' % date
    if BUILD.search(text):
        return BUILD.sub('آخر بناء: %s' % date, text, count=1)
    if '</footer>' not in text:
        return text
    return text.replace('</footer>', line + '</footer>', 1)


def main():
    apply = '--apply' in sys.argv
    date = build_date()
    relabelled = added = 0
    for rel, path in pages():
        text = open(path, encoding='utf-8').read()
        new = stamp(relabel(text), date)
        if new != text:
            if apply:
                open(path, 'w', encoding='utf-8').write(new)
            relabelled += 1
        if 'class="buildline"' in new:
            added += 1
    print('%s: %d pages carry a build line, %d rewritten for %s'
          % ('applied' if apply else 'dry run', added, relabelled, date))
    return 0


if __name__ == '__main__':
    sys.exit(main())
