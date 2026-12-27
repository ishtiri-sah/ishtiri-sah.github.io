#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Give every buying guide one real price line, taken from data the site already read.

The number, the store and the day are never typed here: they are read out of a page that
already states them — a product price page, a comparison page, or a price table — so a guide
can never show a price the site cannot back with its own read date. Because the guide's text
changes, its «آخر تحديث» line moves; the publish date never moves.

    python3 build/add-guide-prices.py [--apply]
"""
import datetime
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
START = '<!-- guide-price:start -->'
END = '<!-- guide-price:end -->'
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
     'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
MONTH = '|'.join(M)

GUIDES = [
    dict(page='p20.html', label='دفاية زيت', kind='compare', src='c40.html',
         link='c40.html', linktext='المقارنة الكاملة بأسعارها وتاريخ قراءتها'),
    dict(page='p23.html', label='سخان مياه', kind='table', src='prices/appliances/heaters',
         link='prices/appliances/heaters/', linktext='كل السخانات بأسعارها وتاريخ قراءتها'),
    dict(page='p24.html', label='غسالة سامسونج', kind='dir', src='prices/appliances/washers/',
         link='prices/appliances/washers/', linktext='كل الموديلات بأسعارها وتاريخ قراءتها'),
    dict(page='p25.html', label='تلفزيون سامسونج', kind='dir', src='prices/appliances/tvs/',
         link='prices/appliances/tvs/', linktext='كل الموديلات بأسعارها وتاريخ قراءتها'),
    dict(page='p26.html', label='تكييف', kind='dir', src='prices/air-conditioners/',
         link='prices/air-conditioners/', linktext='كل الموديلات بأسعارها وتاريخ قراءتها'),
]

PRICE_AR = re.compile(r'(\d[\d,]*)\s*(?:جنيه|ج\.م)')
DATE_AR = re.compile(r'(\d{1,2})\s+(' + MONTH + r')\s+(\d{4})')


def as_date(day, month, year):
    return datetime.date(int(year), M[month], int(day))


def cheapest_dir(section):
    """Cheapest single-product price page under a section (flat pages or one dir per model)."""
    files = glob.glob(os.path.join(ROOT, section, '*.html')) + \
        glob.glob(os.path.join(ROOT, section, '*', 'index.html'))
    best = None
    for p in files:
        if p.endswith(os.path.join(section, 'index.html')):
            continue
        t = open(p, encoding='utf-8').read()
        if 'http-equiv="refresh"' in t:
            continue
        price = re.search(r'class="pnum">([\d,]+)', t)
        when = re.search(r'مقروء\s*(\d{1,2})\s+(\S+)\s+(\d{4})', t)
        h1 = re.search(r'<h1[^>]*>(.*?)</h1>', t, re.S)
        if not (price and when and h1):
            continue
        val = int(price.group(1).replace(',', ''))
        d = as_date(when.group(1), when.group(2), when.group(3))
        name = re.sub('<[^>]+>', '', h1.group(1)).strip()
        name = re.sub(r'^سعر\s+', '', name)
        name = re.sub(r'\s+في مصر$', '', name)
        store = 'المتجر'
        sm = re.search(r'على\s+(?:متجر\s+)?([^<>]{2,25}?)\s+[\d,]+\s*جنيه', t)
        if sm:
            store = sm.group(1).strip()
        if not best or val < best['val']:
            best = dict(val=val, name=name, date=d, store=store, src=p)
    return best


def cheapest_compare(page):
    """Cheapest model on a comparison page, from its own price lines and read stamps."""
    path = os.path.join(ROOT, page)
    t = open(path, encoding='utf-8').read()
    best = None
    for block in re.split(r'<section class="model"', t)[1:]:
        h3 = re.search(r'<h3[^>]*>(.*?)</h3>', block, re.S)
        price = re.search(r'class="priceline">\s*<b>([\d,]+)', block)
        stamp = re.search(r'(?:السعر\s*)?مقروء[^<]{0,80}', block)
        if not (h3 and price and stamp):
            continue
        when = DATE_AR.search(stamp.group(0))
        if not when:
            continue
        val = int(price.group(1).replace(',', ''))
        name = re.sub(r'<[^>]+>', ' ', h3.group(1))
        name = re.sub(r'\s+', ' ', name).strip()
        d = as_date(when.group(1), when.group(2), when.group(3))
        store = 'المتجر'
        sm = re.search(r'على\s+([A-Za-z0-9][A-Za-z0-9 .\-]{1,20})،', stamp.group(0))
        if sm:
            store = sm.group(1).strip()
        if not best or val < best['val']:
            best = dict(val=val, name=name, date=d, store=store, src=path)
    return best


def cheapest_table(section):
    """Cheapest row across the price tables under a section directory."""
    best = None
    for p in glob.glob(os.path.join(ROOT, section, '*', 'index.html')):
        t = open(p, encoding='utf-8').read()
        body = t[t.find('<tbody'):]
        sm = re.search(r'مقروء(?:ة)?\s+من\s+([^\s<]{2,20})\s+في', t)
        store = sm.group(1) if sm else 'المتجر'
        for row in re.findall(r'<tr[^>]*>(.*?)</tr>', body, re.S):
            cells = re.findall(r'<td[^>]*>(.*?)</td>', row, re.S)
            if len(cells) < 4:
                continue
            price = PRICE_AR.search(re.sub('<[^>]+>', ' ', cells[2]))
            when = DATE_AR.search(cells[3])
            if not (price and when):
                continue
            val = int(price.group(1).replace(',', ''))
            name = re.sub('<[^>]+>', ' ', cells[0])
            name = re.sub(r'\s+', ' ', name).strip()
            d = as_date(when.group(1), when.group(2), when.group(3))
            if not best or val < best['val']:
                best = dict(val=val, name=name, date=d, store=store, src=p)
    return best


def cheapest(guide):
    kind = guide['kind']
    if kind == 'dir':
        return cheapest_dir(guide['src'])
    if kind == 'compare':
        return cheapest_compare(guide['src'])
    if kind == 'table':
        return cheapest_table(guide['src'])
    raise SystemExit('unknown kind ' + kind)


def main():
    months = {v: k for k, v in M.items()}
    for g in GUIDES:
        path = os.path.join(ROOT, g['page'])
        if not os.path.exists(path):
            print('MISSING', g['page'])
            continue
        best = cheapest(g)
        if not best:
            print('%s: no dated price in %s' % (g['page'], g['src']))
            continue
        d = best['date']
        text = open(path, encoding='utf-8').read()
        block = (START + '<p class="guide-price">أرخص %s عندنا دلوقتي: <b>%s جنيه</b> — %s، '
                 'والسعر مقروء في %d %s %d من صفحة %s. '
                 '<a href="%s">%s</a>.</p>'
                 % (g['label'], format(best['val'], ','), best['name'],
                    d.day, months[d.month], d.year, best['store'], g['link'], g['linktext'])
                 + END)
        if START in text:
            text = re.sub(re.escape(START) + '.*?' + re.escape(END), block, text, flags=re.S)
        else:
            anchor = re.search(r'<p class="upd">.*?</p>', text, re.S)
            if not anchor:
                print('%s: no update line' % g['page'])
                continue
            text = text[:anchor.end()] + block + text[anchor.end():]
        if APPLY:
            open(path, 'w', encoding='utf-8').write(text)
        print('%s: %s جنيه — %s (%s, read %s)%s'
              % (g['page'], format(best['val'], ','), best['name'], best['store'],
                 d.isoformat(), '' if APPLY else ' [dry]'))


if __name__ == '__main__':
    main()
