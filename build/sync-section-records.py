#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The section data is the record the pages are built from: it must carry the newest read.

A page gets read again and its price moves, but the record behind it keeps the old number, so the
page and its own record disagree and every hub quoting that record is wrong too. This takes the
newest read from build/data/price-history.jsonl and writes it back into build/data/section-*.json.

    python3 build/sync-section-records.py [--apply]
"""
import datetime
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
M = {1: 'يناير', 2: 'فبراير', 3: 'مارس', 4: 'أبريل', 5: 'مايو', 6: 'يونيو',
     7: 'يوليو', 8: 'أغسطس', 9: 'سبتمبر', 10: 'أكتوبر', 11: 'نوفمبر', 12: 'ديسمبر'}


def main():
    apply = '--apply' in sys.argv
    newest = {}
    for line in open(DATA, encoding='utf-8'):
        d = json.loads(line)
        p = d.get('page')
        if not p:
            continue
        if p not in newest or (d.get('read_at') or '') > (newest[p].get('read_at') or ''):
            newest[p] = d
    changed = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'build', 'data', 'section-*.json'))):
        section = os.path.basename(path)[len('section-'):-len('.json')]
        recs = json.load(open(path, encoding='utf-8'))
        dirty = False
        for r in recs:
            if not isinstance(r, dict) or not r.get('slug'):
                continue
            page = 'prices/%s/%s.html' % (section, r['slug'])
            path_page = os.path.join(ROOT, page)
            if not os.path.exists(path_page):
                continue
            # the page is the record of the read: the generator built it from the newest number
            txt = open(path_page, encoding='utf-8').read()
            m = re.search(r'class="pnum"[^>]*>\s*([\d,]+)\s*جنيه', txt)
            if not m:
                continue
            price = int(m.group(1).replace(',', ''))
            d = newest.get(page) or {}
            stamp = (d.get('read_at') or '')[:19]
            want = None
            if stamp:
                dt = datetime.datetime.fromisoformat(stamp)
                want = '%d %s %d' % (dt.day, M[dt.month], dt.year)
            # main, 2 Jan: a read that leaves the price alone still moves the date. Skipping every
            # unchanged price left the old date in the section record, sync-price-places wrote it
            # back onto the page, and 105 pages printed a date older than their own newest read.
            if int(r.get('price') or 0) == price and (want is None or r.get('date') == want):
                continue
            if stamp:
                r['date'] = want
                r['clock'] = '%d:%02d' % (dt.hour % 12 or 12, dt.minute)
                r['half'] = 'صباحاً' if dt.hour < 12 else 'مساءً'
            print('%-52s %s -> %s' % (page, r.get('price'), price))
            r['price'] = price
            changed += 1
            dirty = True
        if dirty and apply:
            json.dump(recs, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('section records synced: %d%s' % (changed, '' if apply else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
