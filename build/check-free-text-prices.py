#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ممنوع سعر في أي نص حر على صفحة مقارنة.

main, 27 Dec: السعر بيتكتب في حداشر مكان، وكل مكان كان بيحمل رقمه. القرار النهائي: السعر يظهر
في الكارت بس — بلوك السعر، وسطر «السعر يوم …» في جدول المواصفات. أي رقم شكله سعر في أي مكان
تاني (وصف · og · twitter · JSON-LD · عنوان · جملة · كارت سكور · رأيي · مقدمة) = خطأ يوقف النشر.
والمقارنات تبقى بالكلام: «الأرخص» · «الأغلى» · «الفرق كبير» — بلا أرقام.

    python3 build/check-free-text-prices.py
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARD = re.compile(r'<section class="model">.*?</section>', re.S)
TABLE_ROW = re.compile(r'<tr><td data-label="المواصفة">السعر يوم [^<]*</td>(?:<td>[^<]*</td>)+</tr>')
MONEY = re.compile(r'[\d,]{3,}\s*(?:ج\.م|جنيه)')


def main():
    faults = pages = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'c*.html'))):
        rel = os.path.basename(path)
        t = open(path, encoding='utf-8').read()
        pages += 1
        # the two allowed places are blanked out, then anything price-shaped is a fault
        t = CARD.sub(' ', t)
        t = TABLE_ROW.sub(' ', t)
        for m in MONEY.finditer(t):
            faults += 1
            before = re.sub(r'\s+', ' ', t[max(0, m.start() - 55):m.start()])
            print('  %s: «%s» in free text — …%s' % (rel, m.group(0), before[-50:]))
    print('free-text prices: %d page(s) checked · %d price(s) outside the cards' % (pages, faults))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
