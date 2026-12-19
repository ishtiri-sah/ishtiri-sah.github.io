#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Put a section row's name back from the record, matched by the row's own price.

On 19 Dec five indexes showed «فريش برومو 15 ديسمبر 2026 وات» where the record says «فريش برومو
5 لتر 1600 وات»: a row-wide date substitution had written the read date over the capacity. The row
links to the product page, and that slug is what identifies the record: two Hyundais differ by 3
litres/1800 W and 5 litres/2400 W, and a price is not a unique key — two records can share one.

    python3 build/repair-hub-names.py [--apply]
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
ROW = re.compile(r'<tr[^>]*>.*?</tr>', re.S)
NAME_CELL = re.compile(r'(<td[^>]*>\s*<a href="[^"]+\.html"[^>]*>)(.*?)(</a>)', re.S)
PRICE = re.compile(r'class="num"[^>]*>\s*([\d,]+)')
DATE = re.compile(r'\d{1,2}\s+(?:يناير|فبراير|مارس|أبريل|ابريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر)\s+\d{4}')


def records():
    out = {}
    for p in glob.glob(os.path.join(ROOT, 'build', 'data', 'section-*.json')):
        sec = os.path.basename(p)[len('section-'):-len('.json')]
        try:
            for r in json.load(open(p, encoding='utf-8')):
                out.setdefault(sec, {})[r['slug']] = r['name']
        except Exception:
            continue
    return out


def main():
    recs = records()
    fixed = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', 'index.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        sec = rel.split('/')[1] if rel.count('/') >= 2 else None
        table = recs.get(sec)
        t = open(path, encoding='utf-8').read()
        out = t
        for row in ROW.findall(t):
            nm = NAME_CELL.search(row)
            if not nm or not DATE.search(nm.group(2)):
                continue
            link = re.search(r'href="([^"#/]+\.html)"', row)
            if not link or not table:
                continue
            slug = link.group(1)[:-len('.html')]
            good = table.get(slug)
            if not good:
                continue
            out = out.replace(row, row.replace(nm.group(2), good), 1)
            fixed += 1
            print('%s: %s → %s' % (rel, DATE.sub('…', nm.group(2))[:40], good))
        # the depth summary repeats the name; take it from the repaired table
        for m in re.finditer(r'(أرخص موديل: |أغلى موديل: )([^<]{0,60})', out):
            if DATE.search(m.group(2)):
                seg = m.group(2)
                head = DATE.sub('', seg).strip()
                for name in set(table.values()) if table else []:
                    if name.split()[0] == head.split()[0]:
                        out = out.replace(seg, name, 1)
                        print('%s: depth name → %s' % (rel, name))
                        break
        if out != t and APPLY:
            open(path, 'w', encoding='utf-8').write(out)
    print('hub names repaired: %d %s' % (fixed, 'written' if APPLY else '[dry]'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
