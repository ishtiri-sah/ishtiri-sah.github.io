#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""وصف فيه سعر من غير تاريخ = وعد من غير مصدر.

الصفحة اللي في نتائج جوجل بتبان بوصفها، والسعر من غير تاريخ جنبه بيقرا كأنه سعر النهاردة.
السكربت ده بيلاقي أي وصف فيه رقم سعر من غير تاريخ، وبيحط تاريخ القراية اللي على الصفحة نفسها
جنب الرقم — من غير ما يغيّر الرقم ولا الترتيب.

    python3 build/fix-description-dates.py [--apply]
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
PRICE = re.compile(r'[\d,]{3,}\s*جنيه')
DAY = re.compile(r'\d{1,2}\s+(?:يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر)\s+\d{4}')
READ = re.compile(r'مقروء\s*(\d{1,2}\s+\S+\s+\d{4})')
META = re.compile(r'(<meta name="description" content=")([^"]*)(")')


def main():
    fixed = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.startswith(('build/', 'img/')):
            continue
        t = open(path, encoding='utf-8').read()
        m = META.search(t)
        if not m or not PRICE.search(m.group(2)) or DAY.search(m.group(2)):
            continue
        day = READ.search(t)
        if not day:
            continue
        desc = m.group(2).rstrip()
        if not desc.endswith(('.', '۔')):
            desc += '.'
        desc = desc + ' مقروء %s.' % day.group(1)
        out = t[:m.start(2)] + desc + t[m.end(2):]
        fixed += 1
        if APPLY:
            open(path, 'w', encoding='utf-8').write(out)
    print('description dates: %d pages%s' % (fixed, '' if APPLY else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
