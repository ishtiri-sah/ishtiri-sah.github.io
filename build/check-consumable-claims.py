#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A consumable's life is two numbers, and a page has to say which one it means.

A printer cartridge, a filter, a bag: what comes in the box and what you buy again do not print
the same number of pages, and the box number is always the smaller one. A page that shows one
figure without saying whether it is the in-box one or the replacement one sends a reader to the
shop with the wrong arithmetic — this gate caught c69 quoting 360 pages when HP's own sheet says
500 in the box and 975 for the replacement.

    python3 build/check-consumable-claims.py      # exits 1 when a yield has no label
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONSUMABLE = re.compile(r'خرطوش|تونر|حبر|فلتر|كيس مكنسة|رأس حلاقة|شفرات')
YIELD = re.compile(r'(\d[\d,]*)\s*(صفحة|طبعة)')
LABEL = re.compile(r'مرفق|بديل|في العلبة|بييجي ب|اللي في العلبة')
CLAIM = re.compile(r'تكلفة أقل|تكلفة الورقة|أرخص على المدى الطويل|بتعيش أطول')


def main():
    faults = []
    checked = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.startswith(('build/', 'img/')):
            continue
        t = open(path, encoding='utf-8', errors='replace').read()
        txt = re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', re.sub(r'<(script|style).*?</\1>', '', t, flags=re.S)))
        checked += 1
        for m in YIELD.finditer(txt):
            around = txt[max(0, m.start() - 90):m.end() + 90]
            before = txt[max(0, m.start() - 24):m.start()]
            after = txt[m.end():m.end() + 14]
            if re.search(r'سرعة\s*[\d\-]*$', before) or re.search(r'في الدقيقة|/دقيقة', after):
                continue  # «سرعة 20-30 صفحة في الدقيقة» is speed, not a yield
            if CONSUMABLE.search(around) and not LABEL.search(around):
                faults.append('%s: «%s» — مفيش توضيح مرفق ولا بديل'
                              % (rel, around.strip()[:110]))
        for m in CLAIM.finditer(txt):
            around = txt[max(0, m.start() - 80):m.end() + 80]
            if re.search(r'مش بنقوله|مش مقروء|مش متأكد', around):
                continue  # the page is saying it will not make the claim
            if CONSUMABLE.search(around) and re.search(r'\d[\d,]*', around):
                faults.append('%s: حكم على رقم («%s»)' % (rel, around.strip()[:110]))
    for f in faults:
        print('  ' + f)
    print('consumable claims: %d pages checked · %d faults' % (checked, len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
