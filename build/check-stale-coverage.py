#!/usr/bin/env python3
"""Gate: the stale check must have looked at every page that shows a price.

Main, 22 Dec: stale-soon said "0 at six days or more" at 20:00 while 27 pages were past six days.
It was counting prices/**/*.html with a price box and skipping the 62 guide pages that print a
price and a read date. A gate that reports zero because it never looked is worse than no gate.

This one counts the pages that display a price by its own method and compares that with the number
stale-soon says it examined. They must be equal.
"""
import glob
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GUIDE_DATE = re.compile(r'مقروء \d{1,2} (يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر) \d{4}')


NUM = re.compile(r'class="pnum"(?![^>]*data-stale)[^>]*>\s*[\d,]+\s*جنيه')


def shows_price(html):
    return bool(NUM.search(html)) or ('class="priceline"' in html and bool(GUIDE_DATE.search(html)))


def main():
    counted = 0
    for p in glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True):
        rel = os.path.relpath(p, ROOT)
        if rel.startswith('build' + os.sep) or rel.startswith('.'):
            continue
        s = open(p, encoding='utf-8').read()
        if 'data-delisted="1"' in s:
            continue
        if shows_price(s):
            counted += 1

    out = subprocess.run([sys.executable, os.path.join(ROOT, 'build', 'stale-soon.py'), '--limit', '0'],
                         capture_output=True, text=True, cwd=ROOT).stdout
    m = re.search(r'stale soon: (\d+) pages show a price', out)
    if not m:
        print('stale coverage: cannot read the stale check output')
        print(out[:400])
        return 1
    examined = int(m.group(1))
    if examined != counted:
        print('stale coverage: %d page(s) show a price, the stale check examined %d' % (counted, examined))
        return 1
    print('stale coverage: %d page(s) show a price, every one examined by the stale check' % counted)
    return 0


if __name__ == '__main__':
    sys.exit(main())
