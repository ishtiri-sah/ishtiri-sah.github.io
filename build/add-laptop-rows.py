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


def main():
    recs = json.load(open(arg('--file'), encoding='utf-8'))
    t = open(HUB, encoding='utf-8').read()
    added = 0
    for r in recs:
        if r['slug'] + '.html' in t:
            continue
        cells = ' · '.join(r['rows'][k] for k in ('Processor', 'RAM', 'Ram', 'Hard Disk') if k in r['rows'])
        name = r['slug'].replace('-2b', '').replace('-', ' ').upper()
        row = ('<tr data-n="%s" data-s="2B" data-p="%d" data-d="2026-12-21T12:23:00" data-nl="%s">'
               '<td><a href="%s.html">%s</a></td><td>2B</td><td>%s</td>'
               '<td class="num">%s جنيه</td><td>21 ديسمبر 2026</td></tr>'
               % (name, r['price'], r['slug'].replace('-', ' '), r['slug'], name,
                  cells, '{:,}'.format(r['price'])))
        t = t.replace('</tbody></table>', row + '</tbody></table>', 1)
        added += 1
    if APPLY and added:
        open(HUB, 'w', encoding='utf-8').write(t)
    print('laptop hub rows: %d added%s' % (added, '' if APPLY else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
