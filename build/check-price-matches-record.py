#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every price on a page is the price its record holds, and the record is what the page says it read.

A section is built by cloning the price-page template, and the template carries another product's
numbers. Copy the template and forget the state writer, and the page publishes a price no store
ever said — and the meta-versus-box gate cannot see it, because both carry the same wrong number.
The only place that can catch it is the record: the page's price has to be a price that was read.

Three faults:
  1. a page shows a price and the record has no row for it: the number came from somewhere else.
  2. the price in the box is not the price of the newest read for that page.
  3. the read date printed on the page is not the date of that newest read.

    python3 build/check-price-matches-record.py
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
PNUM = re.compile(r'<p class="pnum"([^>]*)>\s*([\d,]+)\s*جنيه')
PSRC = re.compile(r'class="psrc">([^<]*)')
DATE = re.compile(r'مقروء\s*(\d{1,2})\s+(\S+)\s+(\d{4})')
MONTH = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
         'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}


def main():
    rows = {}
    for line in open(LOG, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        page = r.get('page') or ''
        if not page or r.get('price') in (None, ''):
            continue
        rows.setdefault(page, []).append(r)

    faults = []
    checked = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        text = open(path, encoding='utf-8', errors='replace').read()
        if 'http-equiv="refresh"' in text or 'data-delisted="1"' in text:
            continue
        pn = PNUM.search(text)
        if not pn or 'data-stale' in pn.group(1):
            continue
        checked += 1
        box = int(pn.group(2).replace(',', ''))
        mine = rows.get(rel)
        if not mine:
            faults.append('%s: shows %s جنيه and the record has no read for this page'
                          % (rel, pn.group(2)))
            continue
        newest = max(mine, key=lambda r: str(r.get('read_at') or ''))
        try:
            rec = int(float(newest.get('price')))
        except (TypeError, ValueError):
            continue
        if rec != box:
            faults.append('%s: the box says %d جنيه, the newest read (%s) says %d'
                          % (rel, box, newest.get('read_at'), rec))
            continue
        psrc = PSRC.search(text)
        d = DATE.search(psrc.group(1)) if psrc else None
        if d:
            try:
                page_day = (int(d.group(3)), MONTH[d.group(2)], int(d.group(1)))
            except KeyError:
                continue
            ra = str(newest.get('read_at') or '')
            m = re.match(r'(\d{4})-(\d{2})-(\d{2})', ra)
            if m:
                rec_day = (int(m.group(1)), int(m.group(2)), int(m.group(3)))
                if page_day != rec_day:
                    faults.append('%s: the page says مقروء %s %s %s, the newest read is %s'
                                  % (rel, d.group(1), d.group(2), d.group(3), ra))
    print('price matches record: %d page(s) with a price · %d fault(s)' % (checked, len(faults)))
    for f in faults[:25]:
        print('  ' + f)
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
