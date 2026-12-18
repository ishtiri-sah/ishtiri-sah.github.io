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
<<<<<<< HEAD
    """The price text the page itself prints, and its read stamp.

    A page with no price prints «السعر بيتغير — راجع المتجر»; the hub row must say the
    same thing rather than keep an old number.
    """
    s = open(path, encoding='utf-8').read()
    m = re.search(r'<p class="pnum">(.*?)</p>', s, re.S)
    cell = None
    if m:
        raw = m.group(1)
        raw = raw.split('<span class="pold">')[0]
        cell = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', raw)).strip()
    d = re.search(r'مقروء (\d{1,2} [^\s<]+ \d{4}) الساعة (\d{1,2}:\d{2}:\d{2} (?:صباحًا|مساءً))', s)
    stamp = '%s، %s' % (d.group(1), d.group(2)) if d else None
    return cell, stamp
=======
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
        out = re.sub(r'(class="num">\s*)[\d,]+', lambda m: m.group(1) + f['price'], out, count=1)
    if f['date']:
        want = '%s %s %s' % f['date']
        out = DATE.sub(lambda m: want, out, count=1)
    return out
>>>>>>> 5c2f0929 (wip)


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
<<<<<<< HEAD
            price, date = facts(tgt)
            if not price:
                continue
            new = row
            if '<td class="num">' in row:
                new = re.sub(r'(<td class="num">).*?(</td>)', lambda m: m.group(1) + price + m.group(2), new, count=1)
            if date:
                new = re.sub(r'(<td>)\d{1,2} [^<]*?(?:يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر)[^<]*?(</td>)',
                             r'\g<1>%s\g<2>' % date, new)
            if new != row:
                s = s.replace(row, new)
                changed += 1
                print('%s: %s -> %s / %s' % (rel, m.group(1), price, date))
        if s != orig and a.apply:
            open(hub, 'w', encoding='utf-8').write(s)
    print('%d rows %s' % (changed, 'written' if a.apply else 'would change'))
=======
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
>>>>>>> 5c2f0929 (wip)


if __name__ == '__main__':
    sys.exit(main())
