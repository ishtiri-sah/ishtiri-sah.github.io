#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Put the laptop batch on the section hub, so no new page is an orphan.

The hub table is one row per model, sorted by price by the page's own script. This appends a row
per record from build/data/laptops-batch-<date>.json, and is idempotent: a slug already linked is
skipped.

    python3 build/add-laptop-rows.py --file build/data/laptops-batch-2026-12-21.json [--apply]
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HUB = os.path.join(ROOT, 'prices', 'laptops', 'index.html')
APPLY = '--apply' in sys.argv
FIELD = {'Processor': 'المعالج', 'RAM': 'الرام', 'Ram': 'الرام', 'Hard Disk': 'التخزين',
         'Graphics Card': 'كرت الشاشة', 'Screen': 'الشاشة', 'Display': 'الشاشة'}


def arg(n):
    for i, a in enumerate(sys.argv):
        if a == n and i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return None


BANDS = [(35000, 'أقل من 35 ألف جنيه'), (45000, 'من 35 لـ45 ألف جنيه'),
         (60000, 'من 45 لـ60 ألف جنيه'), (10 ** 9, 'فوق 60 ألف جنيه')]


def band_table(t, price):
    """The table under the heading that matches the price, so a row never sits in the wrong band."""
    for limit, heading in BANDS:
        if price < limit:
            h = t.find('<h2>' + heading + '</h2>')
            if h < 0:
                continue
            start = t.find('<table', h)
            end = t.find('</tbody>', start)
            return start, end
    return -1, -1


def arabic_name(slug):
    """اسم الصفحة العربي من عنوانها المنشور، مش من الـslug."""
    p = os.path.join(ROOT, 'prices', 'laptops', slug + '.html')
    if os.path.exists(p):
        m = re.search(r'<title>([^<]*)', open(p, encoding='utf-8').read())
        if m:
            return m.group(1).split('|')[0].replace('سعر ', '').replace(' في مصر', '').strip()
    return slug.replace('-2b', '').replace('-', ' ')


def main():
    recs = json.load(open(arg('--file'), encoding='utf-8'))
    t = open(HUB, encoding='utf-8').read()
    added = 0
    for r in recs:
        if re.search(r'<tr[^>]*>(?:(?!</tr>).)*%s\.html' % re.escape(r['slug']), t, re.S):
            continue
        cells = ' · '.join(r['rows'][k] for k in ('Processor', 'RAM', 'Ram', 'Hard Disk') if k in r['rows'])
        name = arabic_name(r['slug'])
        row = ('<tr data-n="%s" data-s="2B" data-p="%d" data-d="2026-12-21T12:23:00" data-nl="%s">'
               '<td><a href="%s.html">%s</a></td><td>2B</td><td>%s</td>'
               '<td class="num">%s جنيه</td><td>21 ديسمبر 2026</td></tr>'
               % (name, r['price'], r['slug'].replace('-', ' '), r['slug'], name,
                  cells, '{:,}'.format(r['price'])))
        start, end = band_table(t, r['price'])
        if start < 0:
            continue
        t = t[:end] + row + t[end:]
        added += 1
    if APPLY and added:
        open(HUB, 'w', encoding='utf-8').write(t)
    print('laptop hub rows: %d added%s' % (added, '' if APPLY else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
