#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رقم في العنوان أو الوصف لازم يكون عنده تاريخ، أو قراية حديثة تسمح بيه.

قاعدة الموقع: السعر يفضل على الصفحة لحد ٧ أيام، والعنوان بياخد الرقم لو القراية ٣ أيام أو أقل.
العنوان اللي فيه رقم من قراية قديمة بيكدب في نتيجة البحث، والوصف اللي فيه رقم من غير تاريخ
بيكدب برضه. البوابة دي بتمنع الاتنين.

    python3 build/check-title-price-age.py
"""
import datetime
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
TITLE_DAYS = 3
PRICE = re.compile(r'([\d,]{3,})\s*جنيه')
DAY = re.compile(r'\d{1,2}\s+(?:يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر)\s+\d{4}')
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6, 'يوليو': 7,
     'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}


def newest():
    out = {}
    for line in open(LOG, encoding='utf-8'):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        p = o.get('page') or ''
        if not p.startswith('prices/') or o.get('price') in (None, ''):
            continue
        if p not in out or o['read_at'] > out[p]['read_at']:
            out[p] = o
    return out


def main():
    reads = newest()
    today = datetime.date.today()
    faults = checked = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        o = reads.get(rel)
        if not o:
            continue
        checked += 1
        t = open(path, encoding='utf-8').read()
        title = re.search(r'<title>([^<]*)</title>', t)
        desc = re.search(r'<meta name="description" content="([^"]*)"', t)
        try:
            d = datetime.date.fromisoformat(o['read_at'][:10])
        except ValueError:
            continue
        age = (today - d).days
        if title and PRICE.search(title.group(1)):
            if age > TITLE_DAYS and not DAY.search(title.group(1)):
                faults += 1
                print('  %s: title carries a price from a %d-day-old read' % (rel, age))
        if desc and PRICE.search(desc.group(1)) and not DAY.search(desc.group(1)):
            faults += 1
            print('  %s: description carries a price with no date' % rel)
    print('title price age: %d pages checked · %d faults' % (checked, faults))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
