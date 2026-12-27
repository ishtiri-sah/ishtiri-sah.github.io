#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit every section index against the pages it links to. A report, not a gate.

A section index is a table of promises: this model, at this price, read on this day. Every one
of those promises is a claim about another page we own, so it can be checked instead of trusted.
The watch index shipped «أرخص موديل ١ جنيه» — a row whose price had nothing to do with the page
it pointed at — and a gate would have caught it before a reader did.

Checks, per index:
  1. a row linking to a page that does not exist, or to a page marked noindex
  2. a row whose price differs from the price on the page it links to
  3. a row whose read date differs from that page's read date
  4. a price band with an empty heading
  5. a title or description promising a model count or a price the table does not contain

Non-blocking on purpose: a mismatch can be a real, deliberate difference (a store changed one
page before the other), so this prints and keeps going. The hard gates stay in check-*.py.

    python3 build/audit-hubs.py            # print the report
    python3 build/audit-hubs.py --json     # write build/data/hub-audit.json
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')  # + ٬ below: the Arabic thousands mark
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
     'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
PRICE = re.compile(r'([\d,]+)\s*(?:جنيه|ج\.م)')
DATE = re.compile(r'(\d{1,2})\s+(' + '|'.join(M) + r')\s+(\d{4})')
NUMCELL = re.compile(r'class="num"[^>]*>\s*([\d,]+)')
ROW = re.compile(r'<tr[^>]*>(.*?)</tr>', re.S)
LINK = re.compile(r'<a href="([^"#]+\.html)"')


def indexes():
    out = []
    for pat in ('prices/*/index.html', 'prices/appliances/*/index.html',
                'prices/*/*/index.html', 'prices/index.html', 'prices/brands/index.html'):
        out += glob.glob(os.path.join(ROOT, pat))
    return sorted(set(out))


def page_facts(path):
    """The price and the read date a product page states, if it states any."""
    try:
        t = open(path, encoding='utf-8', errors='replace').read()
    except OSError:
        return None
    flat = t.translate(AR).replace('\u066c', ',').replace('\u066c', ',')
    price = re.search(r'class="pnum">\s*([\d,]+)', flat)
    date = re.search(r'مقروء\s*(\d{1,2})\s+(\S+)\s+(\d{4})', flat)
    return dict(price=int(price.group(1).replace(',', '')) if price else None,
                date=date.groups() if date else None,
                noindex='noindex' in flat,
                redirect=('http-equiv="refresh"' in flat or 'location.replace(' in flat))


def audit(path):
    rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
    t = open(path, encoding='utf-8', errors='replace').read()
    flat = t.translate(AR).replace('\u066c', ',').replace('\u066c', ',')
    faults = []
    checked = 0
    for row in ROW.findall(t):
        link = LINK.search(row)
        if not link:
            continue
        target = os.path.normpath(os.path.join(os.path.dirname(path), link.group(1)))
        target = target.replace(os.sep, '/')
        name = re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', row)).strip()[:60]
        if not os.path.exists(target):
            faults.append('%s: row points at a page that does not exist — %s' % (rel, name))
            continue
        facts = page_facts(target)
        if not facts:
            continue
        checked += 1
        if facts['noindex']:
            faults.append('%s: row points at a noindex page — %s' % (rel, name))
        if facts['redirect']:
            faults.append('%s: row points at a redirect — %s' % (rel, name))
        row_price = row_price_cell(row.translate(AR).replace('\u066c', ','))
        if row_price and facts['price'] is None:
            faults.append('%s: row shows a price for a page that has none — %s' % (rel, name))
        if row_price and facts['price'] is not None:
            if int(row_price.group(1).replace(',', '')) != facts['price']:
                faults.append('%s: row says %s، the page says %s — %s'
                              % (rel, format(int(row_price.group(1).replace(',', '')), ','),
                                 format(facts['price'], ','), name))
        row_date = DATE.search(re.sub('<[^>]+>', ' ', row).translate(AR))
        if row_date and facts['date']:
            a = (int(row_date.group(1)), M[row_date.group(2)], int(row_date.group(3)))
            b = (int(facts['date'][0]), M.get(facts['date'][1], 0), int(facts['date'][2]))
            if a != b:
                faults.append('%s: row read date %s/%s/%s، the page says %s/%s/%s — %s'
                              % (rel, a[0], a[1], a[2], b[0], b[1], b[2], name))
    seen = {}
    for row in ROW.findall(t):
        link = LINK.search(row)
        if link:
            seen[link.group(1)] = seen.get(link.group(1), 0) + 1
    for target, n in seen.items():
        if n > 1:
            faults.append('%s: the same product listed %d times — %s' % (rel, n, target))
    for m in re.finditer(r'<div class="sec-h"><h2>\s*</h2>', t):
        faults.append('%s: a price band has an empty heading' % rel)
    prices = [int(v.replace(',', '')) for v in NUMCELL.findall(flat)]
    models = len(prices)  # a row with no price still says so in its own cell
    if prices:
        ti = re.search(r'<title>([^<]*)', flat)
        de = re.search(r'<meta name="description" content="([^"]*)', flat)
        for label, blob in (('title', ti.group(1) if ti else ''),
                            ('description', de.group(1) if de else '')):
            c = re.search(r'(\d+)\s*(?:موديلات|موديل|منتج)', blob)
            p = re.search(r'من\s*([\d,]+)\s*جنيه', blob)
            if rel == 'prices/models/index.html':
                continue  # this index lists every model, priced or not: 48 models, 42 with a price
            if c and int(c.group(1)) != models:
                faults.append('%s: %s promises %s models، the table lists %d'
                              % (rel, label, c.group(1), models))
            if p and int(p.group(1).replace(',', '')) != min(prices):
                faults.append('%s: %s promises from %s، the table starts at %s'
                              % (rel, label, p.group(1), format(min(prices), ',')))
    return rel, checked, faults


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
    total_rows = 0
    all_faults = []
    for p in indexes():
        rel, n, faults = audit(p)
        total_rows += n
        all_faults += faults
        if faults:
            print('%s: %d rows, %d faults' % (rel, n, len(faults)))
            for f in faults[:6]:
                print('   ' + f)
    for f in all_faults:
        print(f)
    print('hub audit: %d indexes · %d linked rows checked · %d faults'
          % (len(indexes()), total_rows, len(all_faults)))
    if '--json' in sys.argv:
        out = os.path.join(ROOT, 'build', 'data', 'hub-audit.json')
        json.dump({'indexes': len(indexes()), 'rows': total_rows, 'faults': all_faults},
                  open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('wrote build/data/hub-audit.json')
    return 0


if __name__ == '__main__':
    sys.exit(main())
