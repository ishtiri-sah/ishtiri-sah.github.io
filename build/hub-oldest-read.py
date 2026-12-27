#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""«أقدم قراية» and «آخر مراجعة للأسعار» on an index page are computed, never typed.

Main, 23 Dec: both lines carry the same number and both come from one function —
priceread.hub_date(), the oldest read among the products a visitor can reach from the page
(shown + linked, with the page's own folder as a wider net, older of the two). The gate
check-hub-dates.py calls the same function, so a writer and a gate can no longer disagree.

A page that lists no priced product gets no price-review line at all: a date on a page with no
price is a claim about nothing.

    python3 build/hub-oldest-read.py [--apply]
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import priceread

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
PH = re.compile(r'أقدم قراية: <b>[^<]*</b>')
REVIEW = re.compile(r'(آخر مراجعة(?: كاملة)? للأسعار:)\s*\d{1,2}\s+\S+\s+\d{4}(?:\s*\([^)]*\))?')
NOTE = ' (أقدم قراءة بين المنتجات المعروضة)'


def main():
    products = priceread.all_products()
    pages = changed = dropped = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.startswith(('build/', '.git/')):
            continue
        text = open(path, encoding='utf-8').read()
        if not (PH.search(text) or REVIEW.search(text)):
            # The site-wide indexes reach every priced product, so they must carry the line;
            # a page that never had it was invisible to this writer while the gate demanded
            # one (sitemap.html). Only those three: a product page's date lives in its cards.
            if rel in priceread.SITEWIDE:
                date = priceread.hub_date(rel, text, products, sitewide=True)
                if date is not None and '</h1>' in text:
                    line = ('<p class="sub">الأسعار المعروضة هنا مقروءة من صفحات المنتجات · '
                            'أقدم قراية: <b>%s</b>.</p>' % priceread.label(date))
                    new = text.replace('</h1>', '</h1>\n' + line, 1)
                    changed += 1
                    if APPLY:
                        open(path, 'w', encoding='utf-8').write(new)
            continue
        pages += 1
        date = priceread.hub_date(rel, text, products, sitewide=(rel in priceread.SITEWIDE))
        if date is None:
            # no priced product a visitor can reach: the line has nothing to describe
            new = PH.sub('', text)
            new = REVIEW.sub('', new)
            if new != text:
                dropped += 1
                if APPLY:
                    open(path, 'w', encoding='utf-8').write(new)
            continue
        label = priceread.label(date)
        new = PH.sub('أقدم قراية: <b>%s</b>' % label, text, count=1)
        is_hub = rel.endswith('index.html')
        new = REVIEW.sub(lambda m: '%s %s%s' % (m.group(1), label, NOTE if is_hub else ''), new)
        if new != text:
            changed += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
    print('%s: %d index pages carry a date line · %d rewritten · %d dropped (no priced product)'
          % ('applied' if APPLY else 'dry run', pages, changed, dropped))
    return 0


if __name__ == '__main__':
    sys.exit(main())
