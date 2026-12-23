#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""«أقدم قراية» on an index page is computed, never typed.

A hand-written date is either stale or, worse, lower than the truth: the index says «أقدم قراية
11 ديسمبر» while the section still holds a live product read on 11 December. So the number is
the oldest read among the products the page actually lists, and a product that is not for sale
is left out — a delisted product's last read is frozen by design and would hold the index at
that date forever.

    python3 build/hub-oldest-read.py [--apply]
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
     'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
NAME = {v: k for k, v in M.items()}
PH = re.compile(r'أقدم قراية: <b>[^<]*</b>')
# the same number, said in words: «آخر مراجعة كاملة للأسعار» is the oldest read among the
# products the page shows, not the generator's saved date — main, 23 Dec
REVIEW = re.compile(r'(آخر مراجعة(?: كاملة)? للأسعار:)\s*\d{1,2}\s+\S+\s+\d{4}')
READ = re.compile(r'مقروء\s*(\d{1,2})\s+(\S+)\s+(\d{4})')
PNUM = re.compile(r'class="pnum"[^>]*>\s*([^<]*)')


def read_date(t):
    m = READ.search(t.translate(AR))
    if not m or m.group(2) not in M:
        return None
    return (int(m.group(3)), M[m.group(2)], int(m.group(1)))


def live_product(t):
    m = PNUM.search(t)
    if not m or not re.search(r'\d', m.group(1)):
        return False
    if '<div class="unavail"' in t:
        return False
    st = re.search(r'<th>التوفر</th><td>\s*([^<]+?)\s*</td>', t)
    return bool(st) and 'متوفر' in st.group(1)


def main():
    products = {}
    for path in glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True):
        if os.path.basename(path) == 'index.html':
            continue
        t = open(path, encoding='utf-8').read()
        if not live_product(t):
            continue
        d = read_date(t)
        if d:
            products[path] = d
    pages = 0
    changed = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        if '/.git/' in path:
            continue
        t = open(path, encoding='utf-8').read()
        if not (PH.search(t) or REVIEW.search(t)):
            continue
        pages += 1
        # the products the page itself lists, resolved through its own links: a section index
        # that lists only its direct children must not inherit a date from a deeper folder
        base = os.path.dirname(path)
        scope = []
        for href in re.findall(r'href="([^"#]+)"', t):
            if not href.endswith('.html') or href.startswith(('http', '//')):
                continue
            target = os.path.normpath(os.path.join(base, href))
            if target in products:
                scope.append(target)
        if not scope:                      # the site-wide indexes cover every section
            scope = list(products)
        if not scope:
            print('%s: no live product to date it from' % os.path.relpath(path, ROOT))
            continue
        oldest = min(products[p] for p in scope)
        label = '%d %s %d' % (oldest[2], NAME[oldest[1]], oldest[0])
        new = PH.sub('أقدم قراية: <b>%s</b>' % label, t, count=1)
        new = REVIEW.sub(lambda m: '%s %s' % (m.group(1), label), new)
        if new != t:
            changed += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
    print('oldest read: %d index pages carry a date line · %d changed · %d live products dated'
          % (pages, changed, len(products)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
