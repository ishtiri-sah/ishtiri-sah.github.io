#!/usr/bin/env python3
"""Count the prices by the store name written next to them on the built pages.

Main, 22 Dec: the numbers on /prices/ came from a data file, and the pages themselves said
something else - the hub claimed 784 raneen pages while 976 pages carried "رنين" next to the price,
and "متجر الماركة زي سامسونج (319)" against 72 pages that actually name a samsung store. A site
that explains its own method with numbers that do not match its own pages is lying twice.

So the count is read off the HTML: the label in `p class="plab"` ("السعر على رنين"), or the first
token of `p class="psrc"` on the pages that carry no plab. A page whose price names no store at
all is counted as "غير مذكور" and is a fault in its own right - the visitor cannot tell whose
number it is.

Usage:  store-counts.py            print the counts
        store-counts.py --apply    rewrite the sentence on the hub pages from those counts
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRICED = re.compile(r'class="pnum"(?![^>]*data-stale)[^>]*>\s*[\d,]+\s*جنيه')
PLAB = re.compile(r'class="plab">السعر على ([^<]+)<')
PSRC = re.compile(r'class="psrc">([^<]{0,40})')
KNOWN = ('رنين', '2B', 'سامسونج مصر', 'سامسونج', 'أمازون', 'جوميا', 'كارفور')
SENTENCE = 'كل سعر في القسم ده متقرؤ من صفحة المنتج على المتجر اللي مكتوب جنبه: '
SENTENCE_END = '، ومكتوب معاه التاريخ والوقت. '


def store_of(html):
    m = PLAB.search(html)
    if m:
        return m.group(1).strip()
    m = PSRC.search(html)
    if m:
        head = m.group(1).strip()
        for k in KNOWN:
            if head.startswith(k):
                return k
        if head.startswith('مش متوفر'):
            return 'غير مذكور'
        # "مقروء 22 ديسمبر 2026" and friends: the store never made it onto the page
        if head.startswith('مقروء') or head.startswith('·'):
            return 'غير مذكور'
        return head.split('·')[0].strip() or 'غير مذكور'
    return 'غير مذكور'


def counts():
    c, priced, unnamed = {}, 0, []
    for p in glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True):
        if p.endswith('index.html'):
            continue
        html = open(p, encoding='utf-8').read()
        if 'data-delisted="1"' in html or not PRICED.search(html):
            continue
        priced += 1
        s = store_of(html)
        c[s] = c.get(s, 0) + 1
        if s == 'غير مذكور':
            unnamed.append(os.path.relpath(p, ROOT))
    return priced, c, unnamed


def sentence(c, priced):
    parts = ['%s (%d صفحة)' % (k, v) for k, v in
             sorted(((k, v) for k, v in c.items() if k != 'غير مذكور'), key=lambda kv: -kv[1])]
    if c.get('غير مذكور'):
        parts.append('وصفحات لسه من غير اسم متجر (%d صفحة)' % c['غير مذكور'])
    return SENTENCE + '، '.join(parts) + SENTENCE_END


def apply(text):
    priced, c, unnamed = counts()
    new = sentence(c, priced)
    hubs, changed = [], 0
    for p in glob.glob(os.path.join(ROOT, 'prices', '**', 'index.html'), recursive=True):
        html = open(p, encoding='utf-8').read()
        if SENTENCE not in html:
            continue
        hubs.append(os.path.relpath(p, ROOT))
        out = re.sub(re.escape(SENTENCE) + r'.*?' + re.escape(SENTENCE_END), new, html, flags=re.S)
        if out != html:
            open(p, 'w', encoding='utf-8').write(out)
            changed += 1
    print('priced pages: %d' % priced)
    for k, v in sorted(c.items(), key=lambda kv: -kv[1]):
        print('  %-12s %d' % (k, v))
    print('sentence: ' + new)
    print('hub pages touched: %d of %d' % (changed, len(hubs)))
    if unnamed:
        print('pages whose price names no store: %d' % len(unnamed))
        for u in unnamed[:25]:
            print('  ' + u)
    return 0


if __name__ == '__main__':
    if '--apply' in sys.argv:
        sys.exit(apply(None))
    priced, c, unnamed = counts()
    print('priced pages: %d' % priced)
    for k, v in sorted(c.items(), key=lambda kv: -kv[1]):
        print('  %-12s %d' % (k, v))
    print('no store named: %d' % len(unnamed))
