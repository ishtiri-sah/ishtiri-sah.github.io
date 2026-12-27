#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Keep the home hero facts line true: real page count and the real newest price read.

The line used to be a fixed number plus a script that counted <loc> in sitemap.xml — which
became a sitemap index, so the hero started saying "2 صفحة". This writes the real numbers
into index.html and removes that script. Idempotent.

    python3 build/fix-hero-facts.py [--apply]
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
          'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}


def main():
    import pages as page_mod
    pages = page_mod.page_list()
    count = page_mod.page_count()
    best = None
    for p in pages:
        try:
            t = open(p, encoding='utf-8').read()
        except OSError:
            continue
        for m in re.finditer(r'مقروء[^<]{0,20}?(\d{1,2})\s+(' + '|'.join(MONTHS) + r')\s+(\d{4})', t):
            d = (int(m.group(3)), MONTHS[m.group(2)], int(m.group(1)))
            if not best or d > best[0]:
                best = (d, m.group(2), int(m.group(1)), int(m.group(3)))
    if not best:
        sys.exit('no price read date found')
    _, month, day, year = best
    date_txt = f'{day} {month} {year}'

    path = os.path.join(ROOT, 'index.html')
    h = open(path, encoding='utf-8').read()
    before = h
    h = re.sub(r'(<span id="pagecount">)\d+(</span>)', lambda m: m.group(1) + str(count) + m.group(2), h)
    h = re.sub(r'آخر قراءة سعر [^<]*', 'آخر قراءة سعر ' + date_txt, h, count=1)
    h = re.sub(r'(</span>\s*صفحة\s*·\s*)[\d٠-٩]+(\s*قسم)',
               lambda m: m.group(1) + str(page_mod.section_count()) + m.group(2), h)
    h = re.sub(r'<script>\(function\(\)\{var el=document\.getElementById\("pagecount"\).*?</script>', '', h, flags=re.S)
    print(f'pages={count} · latest price read={date_txt} · changed={h != before}')
    if APPLY and h != before:
        open(path, 'w', encoding='utf-8').write(h)
        print('index.html written')


if __name__ == '__main__':
    main()
