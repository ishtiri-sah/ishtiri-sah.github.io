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
DATE = re.compile(r'(\d{1,2}\s+\S+\s+\d{4})(?:،\s*[\d:]+\s*(?:صباحًا|مساءً))?')


def _record_date(path):
    """The row's date is the product's newest logged read, not a copy of its printed line."""
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from read_date import page_read_date, arabic_date
    rel = _os.path.relpath(path, ROOT).replace(_os.sep, '/')
    return arabic_date(page_read_date(rel))


def facts(path):
    try:
        if not os.path.exists(path):
            return None
        flat = open(path, encoding='utf-8', errors='replace').read().translate(AR)
    except OSError:
        return None
    price = re.search(r'class="pnum">\s*([\d,]+)', flat)
    date = re.search(r'مقروء\s*(\d{1,2})\s+(\S+)\s+(\d{4})', flat)
    clock = re.search(r'الساعة\s*([\d:]+)\s*(صباحًا|مساءً)', flat)
    rec = _record_date(path)
    return dict(price=price.group(1) if price else None,
                date=date.groups() if date else None,
                record_date=rec,
                clock=clock.groups() if clock else None)


MONTHS = ('يناير', 'فبراير', 'مارس', 'أبريل', 'ابريل', 'مايو', 'يونيو', 'يوليو',
          'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر')
CELL = re.compile(r'(<td[^>]*>)(.*?)(</td>)', re.S)


def sync_row(row, f):
    """The price in the price cell, the date in the date cell — nowhere else.

    A row-wide date substitution is what put «الدقة 1916 ديسمبر 2026» on a TV page: the pattern
    matched «20 x 1080» inside the spec cell and wrote the read date over it. The date goes into
    the one cell that already carries a month name, and the price into the cell that already
    carries a price, and neither touches a cell that holds a specification.
    """
    out = row
    if f['price']:
        # the row's own data-p is what the hub's range line and the price gates read: leaving it
        # behind keeps the old number in the sentence above the table after the cell moved
        out = re.sub(r'data-p="\d+"', 'data-p="%s"' % f['price'].replace(',', ''), out, count=1)
        out = re.sub(r'(class="num"[^>]*>\s*)[\d,]+', lambda m: m.group(1) + f['price'], out, count=1)
        if out == row:
            out = re.sub(r'(data-label="السعر"[^>]*>\s*)[\d,]+', lambda m: m.group(1) + f['price'], out, count=1)
    if not f['date']:
        return out
    want = '%s %s %s' % f['date']
    if f.get('clock'):
        want += '، %s %s' % f['clock']
    cells = list(CELL.finditer(out))
    for i, m in enumerate(cells):
        body = m.group(2)
        if not any(mo in body for mo in MONTHS):
            continue
        # main, 1 Jan: the mobiles table keeps its date in the fourth of five cells with no
        # «مقروء» in it, so the old rule skipped it and the hub showed 28 December beside a
        # price read on 31 December. A cell whose whole text is one date is a date cell.
        bare = re.sub(r'<[^>]+>', '', body).strip()
        if re.fullmatch(r'\d{1,2}\s+(?:%s)\s+20\d\d' % '|'.join(MONTHS), bare):
            new_body = DATE.sub(lambda x: want, body, count=1)
            if new_body != body:
                return out[:m.start(2)] + new_body + out[m.end(2):]
            continue
        if 'مقروء' not in body and i != len(cells) - 1:
            continue  # a date cell is the read-date one, or the last cell of the row
        new_body = DATE.sub(lambda x: want, body, count=1)
        if new_body != body:
            return out[:m.start(2)] + new_body + out[m.end(2):]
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
        if not os.path.exists(path):
            continue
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
                # atomic: a killed run must never leave a half-written hub behind
                tmp = path + '.tmp'
                with open(tmp, 'w', encoding='utf-8') as fh:
                    fh.write(new)
                os.replace(tmp, path)
    for rel, n in changed:
        print('%s: %d rows synced%s' % (rel, n, '' if APPLY else ' [dry]'))
    print('hub rows synced: %d rows across %d indexes' % (sum(n for _, n in changed), len(changed)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
