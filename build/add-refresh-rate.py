#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""«معدل تحديث s26» سؤال بيتسأل، والصفحة كانت بتحط الرقم في جدول المواصفات بس.

البلوك ده بيقرا معدل التحديث من سطر الشاشة في الصفحة نفسها، وبيشرحه في سطرين. لو الصفحة
مش ناشرة الرقم، مفيش بلوك ومفيش تخمين.

    python3 build/add-refresh-rate.py [--apply]
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
OPEN, CLOSE = '<!--refresh-rate-->', '<!--/refresh-rate-->'
PAGES = ['prices/mobiles/samsung-galaxy-s26.html',
         'prices/mobiles/samsung-galaxy-s26-plus.html',
         'prices/mobiles/samsung-galaxy-s26-ultra.html',
         'prices/mobiles/samsung-galaxy-s26-fe.html']


def block(hz, panel):
    return (OPEN + '<div class="sec-h"><h2>معدل تحديث الشاشة</h2></div>'
            '<p>معدل التحديث <b>%s هرتز</b>، والشاشة %s. يعني الشاشة بتتحدث %s مرة في الثانية، '
            'وده اللي بيخلي السكرول والحركة أنعم من شاشة ٦٠ هرتز. الرقم ده منقول من جدول المواصفات '
            'اللي فوق، اللي هو منقول من صفحة المنتج نفسها.</p>' % (hz, panel, hz) + CLOSE)


def main():
    changed = 0
    for rel in PAGES:
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            continue
        t = open(path, encoding='utf-8').read()
        screen = re.search(r'<td>الشاشة</td><td>([^<]*)</td>', t)
        if not screen:
            continue
        cell = screen.group(1)
        hz = re.search(r'(\d{2,3})\s*Hz', cell, re.I)
        if not hz:
            continue
        panel = 'Dynamic AMOLED 2X' if 'Dynamic AMOLED' in cell else cell.split('·')[0].strip()
        body = block(hz.group(1), panel)
        out = re.sub(re.escape(OPEN) + '.*?' + re.escape(CLOSE), lambda _: body, t, flags=re.S)
        if OPEN not in t:
            i = out.find('<div class="sec-h"><h2>قبل ما تحسم</h2></div>')
            if i < 0:
                i = out.find('<footer')
            out = out[:i] + body + out[i:]
        if out != t:
            if APPLY:
                open(path, 'w', encoding='utf-8').write(out)
            changed += 1
    print('refresh rate: %d pages%s' % (changed, '' if APPLY else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
