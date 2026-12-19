#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A date belongs in the date column and nowhere else.

On 19 Dec 2026 five section pages showed «فريش برومو 15 ديسمبر 2026 وات» where the name said
«5 لتر 1600 وات», and a TV page showed «الدقة 1916 ديسمبر 2026» where the resolution said
1920×1080 — a broad substitution wrote the read date over a spec number. The name and the
capacity are the two things a buyer reads first, so a date inside either one fails the build.

Allowed: the price row's own label («السعر 15 ديسمبر 2026»), a read-date cell, a support-until
date, and «آخر تحديث».

    python3 build/check-date-in-fields.py
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATE = r'(\d{1,2})\s+(?:يناير|فبراير|مارس|أبريل|ابريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر)\s+(\d{4})'
IN_NAME = re.compile(DATE)
UNIT_AFTER = re.compile(DATE + r'\s*(?:وات|واط|بوصة|لتر|جيجا|ميغا|مللي|كيلو|دقيقة|هرتز|بكسل|x)')
AFTER_LABEL = re.compile(r'(?:الدقة|القدرة|السعة|الحجم|الوزن|الشاشة|المعالج|الرام|البطارية|السرعة)\s*:?\s*' + DATE)


def text_of(s):
    return re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', s)).strip()


def main():
    faults = []
    checked = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.startswith(('build/', 'img/')):
            continue
        t = open(path, encoding='utf-8', errors='replace').read()
        checked += 1
        for m in re.finditer(r'<(h[1-4])[^>]*>(.*?)</\1>', t, re.S):
            s = text_of(m.group(2))
            if IN_NAME.search(s):
                faults.append('%s: تاريخ جوّه عنوان («%s»)' % (rel, s[:70]))
        for m in re.finditer(r'<span class="(?:mdl|name|pname|mname)"[^>]*>(.*?)</span>', t, re.S):
            s = text_of(m.group(1))
            if IN_NAME.search(s):
                faults.append('%s: تاريخ جوّه اسم («%s»)' % (rel, s[:70]))
        for m in re.finditer(r'<td[^>]*>\s*<a href="[^"]+\.html"[^>]*>(.*?)</a>', t, re.S):
            s = text_of(m.group(1))
            if IN_NAME.search(s):
                faults.append('%s: تاريخ جوّه اسم في الجدول («%s»)' % (rel, s[:70]))
        for m in re.finditer(r'<div><b>([^<]{2,20})</b>([^<]{0,40})</div>', t):
            if IN_NAME.search(m.group(2)):
                faults.append('%s: تاريخ جوّه مواصفة «%s» («%s»)' % (rel, m.group(1), m.group(2)[:50]))
        for m in re.finditer(r'<(td|div)[^>]*data-label="([^"]+)"[^>]*>(.*?)</\1>', t, re.S):
            lab = m.group(2)
            if 'مقروء' in lab or 'تاريخ' in lab or lab.startswith('السعر') or 'الدعم' in lab:
                continue
            s = text_of(m.group(3))
            if s.startswith('السعر') or s.startswith('الدعم'):
                continue  # the price row carries its own read date by design
            if IN_NAME.search(s):
                faults.append('%s: تاريخ جوّه «%s» («%s»)' % (rel, lab, s[:50]))
        flat = text_of(t)
        if UNIT_AFTER.search(flat) or AFTER_LABEL.search(flat):
            m = (UNIT_AFTER.search(flat) or AFTER_LABEL.search(flat))
            ctx = flat[max(0, m.start() - 50):m.end() + 15]
            if 'آخر تحديث' not in ctx and 'مقروء' not in ctx:
                faults.append('%s: تاريخ مكان رقم مواصفة («%s»)' % (rel, ctx[:80]))
    for f in faults[:25]:
        print('  ' + f)
    print('dates in fields: %d pages checked · %d faults' % (checked, len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
