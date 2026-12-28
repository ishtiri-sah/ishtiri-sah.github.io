#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Write /prices/all.html: one page that links every product page on the site.

Google crawls a section hub, reads its product links and stops. A single page that lists
every product by name and price gives the crawler one strong path through the whole
catalogue and gives a reader a place to see everything we track.

    python3 build/build-all-products.py
"""
import glob
import json
import html
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHELL = os.path.join(ROOT, 'prices', 'index.html')
OUT = os.path.join(ROOT, 'prices', 'all.html')

LABELS = [
    ('prices/mobiles/', 'موبايلات'),
    ('prices/laptops/', 'لابتوبات'),
    ('prices/audio/', 'سماعات وصوتيات'),
    ('prices/kitchen/', 'أجهزة المطبخ'),
    # prices/home/ is redirect stubs only since 19 Dec: those products live in their own sections
    ('prices/air-conditioners/', 'تكييفات'),
    ('prices/appliances/', 'أجهزة كبيرة'),
    ('prices/storage/', 'تخزين وفلاشات'),
    ('prices/watches/', 'ساعات ذكية'),
    ('prices/furniture/', 'أثاث'),
    ('prices/office-furniture/', 'كراسي ومكتب'),
    ('prices/storage-units/', 'تخزين وتنظيم'),
    ('prices/lighting-decor/', 'ديكور وإضاءة'),
    ('prices/home-supplies/', 'مستلزمات منزل'),
    ('prices/food-processors/', 'محضرات الطعام'),
    ('prices/pet-supplies/', 'مستلزمات الحيوانات الأليفة'),
    ('prices/tools-equipment/', 'أدوات ومعدات'),
    ('prices/school-supplies/', 'مستلزمات مدرسية'),
    ('prices/office-supplies/', 'أدوات مكتبية'),
    ('prices/car-supplies/', 'مستلزمات سيارات'),
    ('prices/models/', 'موديلات الموبايل'),
    # sections that were only reachable through a prices/home/ redirect stub (17 Dec)
    ('prices/vacuums/', 'مكانس كهربائية'),
    ('prices/fans/', 'مراوح'),
    ('prices/dispensers/', 'مبردات مياه'),
    ('prices/blenders/', 'خلاطات'),
    ('prices/irons/', 'مكاوي'),
    ('prices/microwaves/', 'ميكروويف وأفران'),
    ('prices/monitors/', 'شاشات كمبيوتر'),
    ('prices/printers/', 'طابعات'),
    ('prices/routers/', 'راوترات'),
    ('prices/dishwashers/', 'غسالات أطباق'),
    # sections built after all.html first shipped (21 Dec): a page called "every product"
    # that hides 694 product pages costs trust and wastes internal links
    ('prices/chargers/', 'شواحن وكابلات ومحولات'),
    ('prices/cases/', 'جرابات وأغطية'),
    ('prices/baby/', 'مستلزمات بيبي'),
    ('prices/kitchen-tools/', 'أدوات مطبخ'),
    ('prices/beauty/', 'عناية وجمال'),
    ('prices/sport/', 'رياضة'),
    ('prices/shoes/', 'أحذية'),
    ('prices/toys/', 'ألعاب أطفال'),
    ('prices/accessories/', 'إكسسوارات الموبايل'),
    ('prices/watches/', 'ساعات'),
]


LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
AR_MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس',
             'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']


def newest_read_by_page():
    """{page: its newest read} — the same source the product page's own date comes from.

    main, 23 Dec: the line above the list promises «آخر سعر قريناه وتاريخه» and no row carried a
    date. The promise is the rule the whole site is built on, so the row gets the date from the
    read that produced the price, not from a second guess at the page's own sentence.
    """
    out = {}
    if not os.path.exists(LOG):
        return out
    with open(LOG, encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            try:
                o = json.loads(line)
            except ValueError:
                continue
            page = o.get('page') or ''
            if not page.startswith('prices/') or o.get('price') in (None, ''):
                continue
            if page not in out or o['read_at'] > out[page]['read_at']:
                out[page] = o
    return out


def read_date(rec):
    """«23 ديسمبر 2026» from a read's ISO stamp; '' when the page has no read."""
    stamp = (rec or {}).get('read_at') or ''
    try:
        y, m, d = stamp[:10].split('-')
        return '%d %s %s' % (int(d), AR_MONTHS[int(m) - 1], y)
    except (ValueError, IndexError):
        return ''


def product_rows():
    groups = []
    seen = set()
    reads = newest_read_by_page()
    for prefix, label in LABELS:
        rows = []
        for p in sorted(glob.glob(os.path.join(ROOT, prefix, '**', '*.html'), recursive=True)):
            rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
            if rel.endswith('/index.html') or rel in seen:
                continue
            seen.add(rel)
            page = open(p, encoding='utf-8').read()
            # a redirect stub is not a product page: its canonical target is. Listing the
            # stub would send every internal link to a noindex page (17 Dec).
            if 'http-equiv="refresh"' in page:
                continue
            h1 = re.search(r'<h1[^>]*>(.*?)</h1>', page, re.S)
            name = html.unescape(re.sub('<[^>]+>', '', h1.group(1))).strip() if h1 else rel
            price = re.search(r'class="pnum"[^>]*>(.*?)</p>', page, re.S)
            price = html.unescape(re.sub('<[^>]+>', '', price.group(1))).strip() if price else ''
            # a page whose price was hidden for age prints a sentence in the same element:
            # «السعر بيتحدّث، شوفه على المتجر» is not a price and must not be listed as one
            if not re.search(r'[0-9٠-٩]', price):
                price = ''
            price = price.translate(str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩'))
            rows.append((rel.replace('prices/', '../', 1) if False else rel, name, price,
                         read_date(reads.get(rel))))
        if rows:
            groups.append((label, rows))
    return groups


AR_DIGITS = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')


def ar(n):
    """Arabic-Indic digits, the way the rest of the site writes numbers."""
    return str(n).translate(AR_DIGITS)


def main():
    groups = product_rows()
    groups.sort(key=lambda g: len(g[1]), reverse=True)
    total = sum(len(r) for _, r in groups)
    shell = open(SHELL, encoding='utf-8').read()
    head = shell[:shell.find('</header>') + len('</header>')]
    tail = shell[shell.find('<footer'):]
    # all.html is its own index, not a copy of /prices/: its own title, description and canonical,
    # or Google reads it as a duplicate and drops it from the index
    head = re.sub(r'<title>[^<]*</title>',
                  '<title>كل المنتجات اللي بنتابعها في مصر بأسعارها | اشتري صح</title>', head, count=1)
    head = re.sub(r'<meta name="description" content="[^"]*">',
                  '<meta name="description" content="كل منتج بنتابعه في مصر في صفحة واحدة: '
                  '%s منتج في %s قسم، وكل واحد جنبه آخر سعر قريناه وتاريخ القراءة من صفحة المتجر.">'
                  % (ar(total), ar(len(groups))), head, count=1)
    head = re.sub(r'<link rel="canonical" href="[^"]*">',
                  '<link rel="canonical" href="https://ishtiri-sah.github.io/prices/all.html">', head, count=1)
    head = re.sub(r'<meta property="og:url" content="[^"]*">',
                  '<meta property="og:url" content="https://ishtiri-sah.github.io/prices/all.html">', head, count=1)
    parts = [head,
             '<div class="wrap"><div class="simple">',
             '<span class="meta"><a href="../index.html">الرئيسية</a> / <a href="index.html">الأسعار</a> / كل المنتجات</span>',
             '<h1>كل المنتجات</h1>',
             '<p class="sub">%s منتج في %s أقسام، وكل واحد جنبه آخر سعر قريناه وتاريخه. '
             'الصفحة دي مدخل واحد لكل حاجة بنتابعها.</p>' % (ar(total), ar(len(groups)))]
    for label, rows in groups:
        parts.append('<h2>%s <span class="meta">(%s)</span></h2>' % (label, ar(len(rows))))
        parts.append('<ul class="alllist">')
        for rel, name, price, day in rows:
            href = rel.split('/', 1)[1] if rel.startswith('prices/') else rel
            extra = ''
            if price:
                extra = ' <b>%s</b>' % html.escape(price)
                # main, 23 Dec: a price with no date next to it is the one thing this site does
                # not publish; the row carries the read that produced the number
                extra += ' <span class="rd">مقروء %s</span>' % html.escape(day) if day else ''
            parts.append('<li><a href="%s">%s</a>%s</li>' % (
                html.escape(href), html.escape(name), extra))
        parts.append('</ul>')
    parts.append('</div></div>')
    parts.append(tail)
    open(OUT, 'w', encoding='utf-8').write('\n'.join(parts))
    print('wrote prices/all.html · %s products in %s groups' % (ar(total), ar(len(groups))))


if __name__ == '__main__':
    main()
