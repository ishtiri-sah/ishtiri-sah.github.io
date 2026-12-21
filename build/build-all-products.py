#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Write /prices/all.html: one page that links every product page on the site.

Google crawls a section hub, reads its product links and stops. A single page that lists
every product by name and price gives the crawler one strong path through the whole
catalogue and gives a reader a place to see everything we track.

    python3 build/build-all-products.py
"""
import glob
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


def product_rows():
    groups = []
    seen = set()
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
            price = price.translate(str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩'))
            rows.append((rel.replace('prices/', '../', 1) if False else rel, name, price))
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
        for rel, name, price in rows:
            href = rel.split('/', 1)[1] if rel.startswith('prices/') else rel
            parts.append('<li><a href="%s">%s</a>%s</li>' % (
                html.escape(href), html.escape(name),
                (' <b>%s</b>' % html.escape(price)) if price else ''))
        parts.append('</ul>')
    parts.append('</div></div>')
    parts.append(tail)
    open(OUT, 'w', encoding='utf-8').write('\n'.join(parts))
    print('wrote prices/all.html · %s products in %s groups' % (ar(total), ar(len(groups))))


if __name__ == '__main__':
    main()
