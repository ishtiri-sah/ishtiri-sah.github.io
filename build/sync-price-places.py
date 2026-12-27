#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Write one price into every place a section page states it, from the page's own record.

The record (build/data/section-<section>.json) holds the newest read: price, date, time. This
writes that single truth into the price block, the structured data, the title/description, the
sentence under the heading, the note at the bottom and the update line — the places that used
to drift apart because each writer knew only some of them.

History is left to build/apply-history-block.py, which rebuilds it from the price record.

    python3 build/sync-price-places.py [--apply]
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
HIST = re.compile(r'(<!--history:start-->.*?<!--history:end-->)', re.S)
PRICE = re.compile(r'([\d]{1,3}(?:,\d{3})*)(\s*جنيه)')
PAST = ('نزل من', 'طلع لـ', 'أعلى سعر', 'أقل سعر', 'كان', 'بدل', 'وفر', 'قبل')
DATE = re.compile(r'\d{1,2}\s+(?:يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر)\s+\d{4}')



AR_DIGITS = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')


def style_of(text, pos):
    """A number keeps the page's own numeral style: Arabic-Indic stays Arabic-Indic."""
    window = text[max(0, pos - 12):pos]
    return 'ar' if any('\u0660' <= ch <= '\u0669' for ch in window) else 'lat'


def render(value, style):
    if style == 'ar':
        return format(value, ',').replace(',', '\u066c').translate(AR_DIGITS)
    return format(value, ',')


def records(section):
    path = os.path.join(ROOT, 'build', 'data', 'section-%s.json' % section)
    if not os.path.exists(path):
        return {}
    data = json.load(open(path, encoding='utf-8'))
    return {r.get('slug'): r for r in data if isinstance(r, dict) and r.get('slug')}


def rewrite(text, want, when):
    """Every stated price and date becomes the record's, except inside the history block."""
    parts = HIST.split(text)
    changed = 0
    for i, part in enumerate(parts):
        if i % 2 == 1:      # the history block
            continue
        def one(m):
            nonlocal changed
            val = int(m.group(1).replace(',', ''))
            ctx = part[max(0, m.start() - 30):m.start()]
            if val == want or any(p in ctx for p in PAST):
                return m.group(0)
            changed += 1
            return render(want, style_of(part, m.start())) + m.group(2)
        part = PRICE.sub(one, part)
        if when:
            new_part = DATE.sub(when, part)
            if new_part != part:
                changed += 1
            part = new_part
        parts[i] = part
    return ''.join(parts), changed


def main():
    pages = written = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        if path.endswith('index.html'):
            continue
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        parts = rel.split('/')
        if len(parts) < 3:
            continue
        rec = records(parts[1]).get(parts[-1][:-5])
        if not rec or not rec.get('price'):
            continue
        pages += 1
        text = open(path, encoding='utf-8').read()
        if 'السعر مش منشور' in text:
            # the store does not allow publishing this price: writing one here publishes it
            continue
        new, n = rewrite(text, int(rec['price']), rec.get('date'))
        if n:
            written += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
    print('price places: %d section pages · %d %s' % (pages, written, 'written' if APPLY else 'would change'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
