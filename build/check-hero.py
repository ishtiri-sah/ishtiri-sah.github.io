#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fault when the home hero's facts line is not true: a page count under 100 or a stale read date.

    python3 build/check-hero.py
"""
import glob, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pages as page_mod

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
          'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}


def main():
    h = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    faults = []
    m = re.search(r'<span id="pagecount">(\d+)</span>', h)
    if not m:
        faults.append('hero has no page count')
    elif int(m.group(1)) != page_mod.page_count():
        faults.append('hero says %s pages, the build counts %d' % (m.group(1), page_mod.page_count()))
    elif int(m.group(1)) < 100:
        faults.append(f'hero page count is {m.group(1)} (under 100)')
    if 'getElementById("pagecount")' in h:
        faults.append('hero page count is still overwritten by the sitemap-count script')

    # main, 31 Dec: the human sitemap carried its own count, from its own glob, and said 1586
    # while the hero said 1584 and the sitemaps promised 1577. Every number the site prints
    # about itself comes from build/pages.py, and this is where that is enforced.
    sp = os.path.join(ROOT, 'sitemap.html')
    if os.path.exists(sp):
        m = re.search(r'كل صفحات الموقع \((\d+) صفحة\)', open(sp, encoding='utf-8').read())
        if not m:
            faults.append('sitemap.html has no page count')
        elif int(m.group(1)) != page_mod.page_count():
            faults.append('sitemap.html says %s pages, the build counts %d'
                          % (m.group(1), page_mod.page_count()))

    pages = page_mod.page_list()
    best = None
    for p in pages:
        t = open(p, encoding='utf-8').read()
        for mm in re.finditer(r'مقروء[^<]{0,20}?(\d{1,2})\s+(' + '|'.join(MONTHS) + r')\s+(\d{4})', t):
            d = (int(mm.group(3)), MONTHS[mm.group(2)], int(mm.group(1)))
            if not best or d > best:
                best = d
    hm = re.search(r'آخر قراءة سعر (\d{1,2})\s+(' + '|'.join(MONTHS) + r')\s+(\d{4})', h)
    if not hm:
        faults.append('hero has no price read date')
    elif best and (int(hm.group(3)), MONTHS[hm.group(2)], int(hm.group(1))) < best:
        faults.append('hero says %s %s %s but the newest read is %d %d %d' % (hm.group(1), hm.group(2), hm.group(3), best[2], best[1], best[0]))

    for f in faults:
        print('HERO FAULT: ' + f)
    print(f'{len(faults)} hero faults')
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
