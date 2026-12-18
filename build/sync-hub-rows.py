#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Make every index row repeat exactly what the page it links to says.

A section index row is a summary of a product page: this model, this price, read on this day.
When the product page was re-read and the index was not rebuilt, the row kept the old date —
13 rows across the washers, refrigerators and TVs indexes were still saying 8 December while
the pages said 16 December. The price matched, so nothing looked broken; only the date lied.

Idempotent: a row already saying what its page says is left untouched.

    python3 build/sync-hub-rows.py [--apply]
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
ROW = re.compile(r'<tr[^>]*>.*?</tr>', re.S)
LINK = re.compile(r'<a href="([^"#]+\.html)"')
DATE = re.compile(r'(\d{1,2})\s+(\S+)\s+(\d{4})')


def facts(path):
    try:
        flat = open(path, encoding='utf-8', errors='replace').read().translate(AR)
    except OSError:
        return None
    price = re.search(r'class="pnum">\s*([\d,]+)', flat)
    date = re.search(r'مقروء\s*(\d{1,2})\s+(\S+)\s+(\d{4})', flat)
    return dict(price=price.group(1) if price else None,
                date=date.groups() if date else None)


def sync_row(row, f):
    out = row
    if f['price']:
        out = re.sub(r'(class="num"[^>]*>\s*)[\d,]+', lambda m: m.group(1) + f['price'], out, count=1)
        if out == row:
            out = re.sub(r'(data-label="السعر"[^>]*>\s*)[\d,]+', lambda m: m.group(1) + f['price'], out, count=1)
    if f['date']:
        want = '%s %s %s' % f['date']
        out = DATE.sub(lambda m: want, out, count=1)
    return out


def row_price_cell(row):
    """The price cell in a table row: class="num" on some indexes, data-label="السعر" on others."""
    m = re.search(r'class="num"[^>]*>\s*([\d,]+)', row)
    if m:
        return m
    m = re.search(r'data-label="السعر"[^>]*>\s*([\d,]+)', row)
    if m:
        return m
    return re.search(r'>\s*([\d,]{3,})\s*(?:جنيه|ج\.م)', row)


def main():
    changed = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', 'index.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        t = open(path, encoding='utf-8').read()
        new = t
        n = 0
        for row in ROW.findall(t):
            link = LINK.search(row)
            if not link:
                continue
            target = os.path.normpath(os.path.join(os.path.dirname(path), link.group(1)))
            f = facts(target)
            if not f:
                continue
            fixed = sync_row(row, f)
            if fixed != row:
                new = new.replace(row, fixed, 1)
                n += 1
        if new != t:
            changed.append((rel, n))
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
    for rel, n in changed:
        print('%s: %d rows synced%s' % (rel, n, '' if APPLY else ' [dry]'))
    print('hub rows synced: %d rows across %d indexes' % (sum(n for _, n in changed), len(changed)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
