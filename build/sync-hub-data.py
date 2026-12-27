#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A hub's data file is the record its sentences are computed from: it must carry the newest read.

The pages are read again every morning and their prices move, but build/data/<hub>.json keeps the
numbers it was first built with, so the hub's «الفرق بين أرخص واحد وأغلى واحد» is arithmetic on
prices nobody read today. This writes the page's own price, its strikethrough price and its read
time back into the row, and drops a row whose page no longer publishes a price.

    python3 build/sync-hub-data.py [--apply]
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'ابريل': 4, 'مايو': 5, 'يونيو': 6,
          'يوليو': 7, 'أغسطس': 8, 'اغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'اكتوبر': 10,
          'نوفمبر': 11, 'ديسمبر': 12}
PNUM = re.compile(r'class="pnum"[^>]*>\s*([\d,]+)\s*جنيه')
OLD = re.compile(r'قبل الخصم\s*([\d,]+)\s*جنيه')
SRC = re.compile(r'مقروء\s*(\d{1,2})\s+(\S+)\s+(\d{4})،?\s*(?:الساعة\s*(\d{1,2}):(\d{2})(?::(\d{2}))?\s*'
                 r'(صباحاً|صباحًا|مساءً|مساء))?')


def main():
    apply = '--apply' in sys.argv
    pages = {}
    for p in glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True):
        pages.setdefault(os.path.basename(p)[:-5], p)
    changed = files = dropped = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'build', 'data', '*.json'))):
        try:
            doc = json.load(open(path, encoding='utf-8'))
        except Exception:
            continue
        if not isinstance(doc, dict) or not isinstance(doc.get('rows'), list):
            continue
        rows, keep = doc['rows'], []
        dirty = False
        for r in rows:
            if not isinstance(r, dict):
                keep.append(r)
                continue
            slug = r.get('slug') or ''
            page = pages.get(slug)
            if not page:
                keep.append(r)
                continue
            t = open(page, encoding='utf-8').read()
            m = PNUM.search(t)
            if not m:
                dropped += 1
                dirty = True
                continue          # the page publishes no price: the hub must not count it
            price = int(m.group(1).replace(',', ''))
            if r.get('price') != price:
                r['price'] = price
                changed += 1
                dirty = True
            o = OLD.search(t)
            was = int(o.group(1).replace(',', '')) if o else None
            if was and r.get('was') != was:
                r['was'] = was
                changed += 1
                dirty = True
            s = SRC.search(t)
            if s and s.group(2) in MONTHS:
                hh = int(s.group(4) or 0)
                if (s.group(7) or '').startswith('مساء') and hh < 12:
                    hh += 12
                ts = '%s-%02d-%02dT%02d:%s:%s+02:00' % (
                    s.group(3), MONTHS[s.group(2)], int(s.group(1)), hh, s.group(5) or '00', s.group(6) or '00')
                if r.get('ts') != ts:
                    r['ts'] = ts
                    dirty = True
            keep.append(r)
        if dirty:
            files += 1
            doc['rows'] = keep
            if apply:
                json.dump(doc, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('hub data: %d files, %d prices updated, %d rows dropped%s'
          % (files, changed, dropped, '' if apply else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
