#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page with no live price still has to earn its visit: show the current alternative.

The rule: a product page with no price stays live (people search the model by name and a 404
loses them), and it carries a block naming two or three products in the same category that are
available now, with the price and the date that price was read. Those come from the section's
own product pages, so every number on the block already has a read behind it.

    python3 build/add-current-alternatives.py [--apply]
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
MARK = '<!--alt-current-->'
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
PNUM = re.compile(r'class="pnum"[^>]*>\s*([^<]*)')
READ = re.compile(r'مقروء\s*(\d{1,2})\s+(\S+)\s+(\d{4})')
H1 = re.compile(r'<h1[^>]*>(.*?)</h1>', re.S)


def text(s):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', s or '')).strip()


def page_facts(path):
    t = open(path, encoding='utf-8').read()
    m = PNUM.search(t)
    price = text(m.group(1)) if m else ''
    h1 = H1.search(t)
    r = READ.search(t)
    return {
        'path': path,
        'text': t,
        'price': price,
        'numeric': bool(re.search(r'\d', price)),
        'name': text(h1.group(1)) if h1 else '',
        'read': ('%s %s %s' % (r.group(1), r.group(2), r.group(3))) if r else '',
        'unavailable': '<div class="unavail"' in t,
    }


def block(alts):
    rows = ''.join(
        '<li><a href="%s">%s</a> — <b>%s</b> <span style="color:#5b6773">(مقروء %s)</span></li>'
        % (os.path.relpath(a['path'], os.path.dirname(a['path'])).replace(os.sep, '/'),
           a['name'].replace('سعر ', ''),
           a['price'] if 'جنيه' in a['price'] else a['price'] + ' جنيه', a['read'])
        for a in alts)
    return (MARK + '<div class="alts" style="border:1px solid #d8e0da;background:#f7faf8;'
            'border-radius:12px;padding:12px 14px;margin:10px 0 14px">'
            '<b>البديل الحالي</b> — الموديل ده مش بسعر متاح دلوقتي، ودي موديلات في نفس القسم '
            'بسعر مقروء بتاريخه:<ul style="margin:8px 0 0;padding-inline-start:18px">'
            + rows + '</ul></div>')


def main():
    files = [p for p in glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)
             if os.path.basename(p) != 'index.html']
    facts = {}
    for p in files:
        t = open(p, encoding='utf-8').read()
        if 'class="pnum"' in t:
            facts[p] = page_facts(p)
    empty = [f for f in facts.values() if not f['numeric']]
    written = 0
    for f in empty:
        section = os.path.dirname(f['path'])
        pool = [g for g in facts.values()
                if os.path.dirname(g['path']) == section and g['numeric']
                and not g['unavailable'] and g['path'] != f['path']]
        pool.sort(key=lambda g: int(re.sub(r'[^\d]', '', g['price']) or 0))
        alts = pool[:3]
        if not alts:
            print('%s: no priced product in its own section to offer' % os.path.relpath(f['path'], ROOT))
            continue
        if MARK in f['text']:
            print('%s: already carries the alternative block' % os.path.relpath(f['path'], ROOT))
            continue
        i = f['text'].find('<div class="pbx">')
        if i < 0:
            print('%s: no price box to sit above' % os.path.relpath(f['path'], ROOT))
            continue
        new = f['text'][:i] + block(alts) + ' ' + f['text'][i:]
        written += 1
        print('%s: %d alternatives (%s)' % (os.path.relpath(f['path'], ROOT), len(alts),
                                           ', '.join(a['name'][:28] for a in alts)))
        if APPLY:
            open(f['path'], 'w', encoding='utf-8').write(new)
    print('no-price pages: %d · alternative blocks %s: %d' % (len(empty), 'written' if APPLY else '[dry]', written))
    return 0


if __name__ == '__main__':
    sys.exit(main())
