#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Give the price indexes an FAQPage block built from their own table.

A price index answers two questions before anything else: how many models are in it, and which
one is cheapest. Both numbers are already in the table under it, so the markup can quote them
without anyone typing a figure. Google may or may not show FAQ rich results for a site this
size, but the markup is true either way, and it is the one place where a page states the
cheapest model in machine-readable form.

    python3 build/add-faq-schema.py [--apply]
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
START = '<!-- faq-schema:start -->'
END = '<!-- faq-schema:end -->'
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
ROW = re.compile(r'<tr[^>]*>(.*?)</tr>', re.S)
NUM = re.compile(r'class="num"[^>]*>\s*([\d,]+)')
LINK = re.compile(r'<a href="[^"#]+\.html"[^>]*>(.*?)</a>', re.S)
DATE = re.compile(r'(\d{1,2})\s+(\S+)\s+(\d{4})')

PAGES = {
    'prices/mobiles/index.html': 'موبايل',
    'prices/laptops/index.html': 'لابتوب',
    'prices/under-15k.html': 'موبايل تحت 15 ألف',
    'prices/20-30k.html': 'موبايل بين 20 و30 ألف',
    'prices/models/index.html': 'موديل',
    'prices/light.html': 'موبايل',
}


def cheapest(t):
    best = None
    for row in ROW.findall(t):
        p = row_price_cell(row.translate(AR).replace('\u066c', ','))
        if not p:
            continue
        name = LINK.search(row)
        date = DATE.search(re.sub('<[^>]+>', ' ', row))
        val = int(p.group(1).replace(',', ''))
        if not best or val < best[0]:
            best = (val, re.sub(r'\s+', ' ', re.sub('<[^>]+>', '', name.group(1))).strip() if name else '',
                    ' '.join(date.groups()) if date else '')
    return best


def row_price_cell(row):
    """The price cell in a table row: class="num" on some indexes, data-label="السعر" on others."""
    m = re.search(r'class="num"[^>]*>\s*([\d,]+)', row)
    if m:
        return m
    m = re.search(r'data-label="السعر"[^>]*>\s*([\d,]+)', row)
    if m:
        return m
    return re.search(r'>\s*([\d,]{3,})\s*(?:جنيه|ج\.م)', row)


def main():
    changed = 0
    for rel, label in PAGES.items():
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            print('missing', rel)
            continue
        t = open(path, encoding='utf-8').read()
        best = cheapest(t)
        flat = t.translate(AR).replace('\u066c', ',')
        count = sum(1 for r in ROW.findall(flat) if row_price_cell(r))
        if not best or not count:
            print('%s: no priced rows' % rel)
            continue
        val, name, date = best
        qa = [
            ('كام %s في القايمة؟' % label,
             '%d %s، كل واحد بسعره وتاريخ قراءته من صفحة المتجر.' % (count, label)),
            ('أرخص %s في القايمة كام؟' % label,
             '%s بـ%s جنيه%s.' % (name or 'أرخص موديل', format(val, ','),
                                   ('، والسعر مقروء في ' + date) if date else '')),
        ]
        block = START + '<script type="application/ld+json">' + json.dumps({
            '@context': 'https://schema.org', '@type': 'FAQPage',
            'mainEntity': [{'@type': 'Question', 'name': q,
                            'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in qa],
        }, ensure_ascii=False) + '</script>' + END
        if START in t:
            t = re.sub(re.escape(START) + '.*?' + re.escape(END), block, t, flags=re.S)
        else:
            t = t.replace('</head>', block + '</head>', 1)
        if APPLY:
            open(path, 'w', encoding='utf-8').write(t)
        changed += 1
        print('%s: %d %s، أرخصهم %s بـ%s' % (rel, count, label, name[:34], format(val, ',')))
    print('faq schema: %d pages %s' % (changed, 'written' if APPLY else '[dry]'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
