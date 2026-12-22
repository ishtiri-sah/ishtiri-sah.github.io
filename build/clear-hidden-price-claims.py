#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page whose price is not shown must not advertise a price or a read date.

Main's rule (22 Dec): a price with its date is honest information; a page that hides the price
and still promises «سعر ... مقروء 14 ديسمبر» in its snippet is not. This clears the promise in the
two fields a reader sees before the page: the meta description and the source line under the
price box. The body prose keeps its own dated sentence.

    python3 build/clear-hidden-price-claims.py [--apply]
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
DATE = r'\d{1,2}\s+\S+\s+\d{4}'
SRC = '<p class="psrc">السعر مش منشور دلوقتي · بنراجعه على صفحة المنتج على <span class="mdl" dir="ltr" style="unicode-bidi:isolate;white-space:nowrap">{host}</span>.</p>'


def host_of(s):
    m = re.search(r'white-space:nowrap">([^<]+)</span>', s)
    return m.group(1) if m else 'المتجر'


def main():
    changed = []
    for p in glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True):
        s = open(p, encoding='utf-8').read()
        if 'data-stale="1"' not in s or 'class="pnum"' not in s:
            continue
        rel = os.path.relpath(p, ROOT)
        new = s
        host = host_of(s)
        # the source line under the price box: no read date when there is no price to have read
        new = re.sub(r'<p class="psrc">.*?</p>', SRC.format(host=host), new, count=1, flags=re.S)
        # the meta description: drop the number and the date, keep the product and the store
        def fix_desc(m):
            body = m.group(1)
            body = re.sub(r'([\d,]+)\s*جنيه\s*', '', body)
            body = re.sub(r'مقروء\s*' + DATE + r'\s*،?\s*', 'مش منشور دلوقتي، ', body)
            body = re.sub(r'سعر\s+', 'سعر ', body)
            body = re.sub(r'وتاريخ قراءة السعر', 'والمواصفات المنشورة', body)
            body = re.sub(r'\s{2,}', ' ', body)
            return '<meta name="description" content="%s">' % body
        new = re.sub(r'<meta name="description" content="([^"]*)">', fix_desc, new, count=1)
        if new != s:
            changed.append(rel)
            if APPLY:
                open(p, 'w', encoding='utf-8').write(new)
    print('hidden price claims: %d pages %s' % (len(changed), 'cleared' if APPLY else 'to clear'))
    for c in changed[:20]:
        print(' ', c)


if __name__ == '__main__':
    main()
