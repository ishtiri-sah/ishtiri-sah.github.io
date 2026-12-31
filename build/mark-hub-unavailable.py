#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A hub row whose product is out of stock says so, and the available ones come first.

main, 31 Dec: «خلّي الحالة على الصف (غير متوفر) والترتيب يبقى على المتوفر». The product page
already carries the notice (add-stock-notice / mark-unavailable); the hub that lists it kept
showing a bare price, so a reader met «أرخص 5G بـ20,140» on a row whose product nobody can buy.

The row keeps its dated price — an unavailable product keeps the price it was last read at —
and gains a «غير متوفر» tag in its price cell. Rows are then ordered inside their <tbody>:
available first, unavailable last, each group keeping the order it already had.

    python3 build/mark-hub-unavailable.py [--apply] [--only prices/5g.html]
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
ONLY = [sys.argv[i + 1] for i, a in enumerate(sys.argv) if a == '--only' and i + 1 < len(sys.argv)]
TAG = ' <span class="oos" style="color:#b45309;font-weight:700">غير متوفر</span>'
ROW = re.compile(r'<tr[^>]*>.*?</tr>', re.S)
HREF = re.compile(r'href="([^"#]+\.html)"')


def unavailable():
    d = json.load(open(os.path.join(ROOT, 'build', 'data', 'unavailable-now.json'), encoding='utf-8'))
    return {'prices/%s.html' % k for k in d}


def main():
    oos = unavailable()
    changed = 0
    pages = [p for p in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True))
             if not p.endswith('/index.html')]
    for path in pages:
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if ONLY and rel not in ONLY:
            continue
        text = open(path, encoding='utf-8').read()
        new = text
        for m in ROW.finditer(text):
            row = m.group(0)
            h = HREF.search(row)
            if not h:
                continue
            target = h.group(1)
            if target.startswith('/'):
                target = target.lstrip('/')
            elif not target.startswith('prices/'):
                target = os.path.normpath(os.path.join(os.path.dirname(rel), target)).replace(os.sep, '/')
            if target not in oos:
                continue
            if '<th' in row:                      # header cell rows are not products
                continue
            if 'غير متوفر</span>' in row:
                continue
            cells = list(re.finditer(r'<td[^>]*>.*?</td>', row, re.S))
            if not cells:
                continue
            price_cell = None
            for c in cells:
                if 'جنيه' in c.group(0):
                    price_cell = c
                    break
            if not price_cell:
                continue
            marked = row[:price_cell.end() - 5] + TAG + row[price_cell.end() - 5:]
            new = new.replace(row, marked, 1)
        # the available ones come first: an unavailable row at the top of a price table reads as
        # the cheapest thing you can buy today
        def order(tb):
            body = tb.group(1)
            rows = ROW.findall(body)
            if not rows or not any('غير متوفر</span>' in r for r in rows):
                return tb.group(0)
            keep = [r for r in rows if 'غير متوفر</span>' not in r]
            late = [r for r in rows if 'غير متوفر</span>' in r]
            if rows == keep + late:
                return tb.group(0)
            return tb.group(0).replace(body, ''.join(keep + late), 1)
        new = re.sub(r'<tbody>(.*?)</tbody>', order, new, flags=re.S)

        if new != text:
            changed += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
            print('%s%s' % (rel, '' if APPLY else ' [dry]'))
    print('hub rows marked: %d page(s)' % changed)


if __name__ == '__main__':
    main()
