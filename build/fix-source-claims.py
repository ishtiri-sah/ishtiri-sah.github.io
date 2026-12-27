#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""جملة «السعر من متجر الشركة نفسه» كانت بتوصف حاجة مش حقيقية.

الأسعار بتتقرا من المتجر اللي معروض عليه المنتج: رنين أو 2B أو متجر الماركة. أغلب الصفحات
من رنين و2B، فالجملة القديمة كانت بتكدّب نفسها. المولّد اللي بيكتبها (build-prices.py)
مش بيتعدّل من هنا، فالتصحيح بيتم على المخرَج بعد البناء.

    python3 build/fix-source-claims.py [--apply]
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv

OLD_DESC = 'من متجر الشركة نفسه'
NEW_DESC = 'من المتجر اللي بنقرأ منه'
OLD_OPEN = ('<p>كل سعر في القسم ده متقرؤ من صفحة المنتج على متجر الشركة نفسها، ومكتوب جنبه المتجر '
            'والتاريخ والوقت.')
NEW_OPEN = ('<p>كل سعر في القسم ده متقرؤ من صفحة المنتج على المتجر اللي مكتوب جنبه، رنين أو 2B أو '
            'متجر الماركة زي سامسونج، ومكتوب معاه التاريخ والوقت.')
OLD_READ = 'بنفتح صفحة المنتج على متجر الشركة'
NEW_READ = 'بنفتح صفحة المنتج على المتجر اللي بنقرأ منه'

FILES = ['prices/index.html', 'prices/all.html', 'prices/appliances/index.html']


def main():
    fixed = 0
    for rel in FILES:
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            continue
        t = open(path, encoding='utf-8').read()
        out = t
        out = out.replace(OLD_OPEN, NEW_OPEN)
        out = out.replace(OLD_READ, NEW_READ)
        out = out.replace(OLD_DESC, NEW_DESC)
        if out != t:
            fixed += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(out)
    left = 0
    for rel in FILES:
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            continue
        s = open(path, encoding='utf-8').read()
        # the Samsung section says its prices come from the maker's own store, and that is true
        left += s.count('متجر الشركة')
    print('source claims: %d pages rewritten · %d mentions left (the Samsung section keeps its own)'
          % (fixed, left))
    return 0


if __name__ == '__main__':
    sys.exit(main())
