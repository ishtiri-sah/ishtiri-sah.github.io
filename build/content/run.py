# -*- coding: utf-8 -*-
"""Render batch-1 pages and wire them into sitemap, hub, comps and homepage."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen
from gen import page
import content_c30, content_c31_32, content_p12, content_p13_14

import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
TODAY = '2026-12-09'

PAGES = [
    (content_c30.C30, content_c30.c30_body()),
    (content_c31_32.C32, content_c31_32.c32_body()),
    (content_p12.P12, content_p12.p12_body()),
    (content_p13_14.P13, content_p13_14.p13_body()),
    (content_p13_14.P14, content_p13_14.p14_body()),
]

written = []
for meta, body in PAGES:
    html = page(meta, body)
    path = os.path.join(ROOT, meta['slug'])
    open(path, 'w', encoding='utf-8').write(html)
    written.append((meta['slug'], len(html)))

# ---- sitemap
SKIP_SITEMAP = True  # sitemap.xml belongs to build/build-sitemaps.py: never write it here
for sm in (() if SKIP_SITEMAP else ('sitemap.xml', 'sitemap-2026.xml')):
    p = os.path.join(ROOT, sm)
    s = open(p, encoding='utf-8').read()
    for meta, _ in PAGES:
        loc = 'https://ishtiri-sah.github.io/' + meta['slug']
        if loc in s:
            continue
        entry = '<url><loc>%s</loc><lastmod>%s</lastmod></url>' % (loc, TODAY)
        s = s.replace('</urlset>', entry + '</urlset>')
    open(p, 'w', encoding='utf-8').write(s)

# ---- hub cards (cat-home.html)
HUB_CARDS = [
    ('دليل', 'p20.html', 'أفضل دفاية في مصر: زيت ولا سيراميك ولا هالوجين',
     'النوع والمقاس والواط والأمان قبل ما تختار.', 'اقرا الدليل'),
    ('مقارنة', 'c40.html', 'دفايات زيت ديلونجي: 7 ريشة ولا 9 ريشة ولا الرقمي',
     'تلات موديلات بنفس العيلة، والفرق في القدرة والريش والتحكم.', 'شوف المقارنة'),
    ('دليل', 'p22.html', 'إزاي تدفّي أوضة من غير ما تزود فاتورة الكهرباء',
     'الفيشة والمكان والستارة والسرير قبل أي جهاز جديد.', 'اقرا الدليل'),
    ('مقارنة', 'c41.html', 'سخانات مياه كهربائية 50 لتر: تورنيدو وأريستون وفريش',
     'السعة والقدرة ووقت التسخين والضمان جنب بعض.', 'شوف المقارنة'),
    ('دليل', 'p21.html', 'سخان مياه كهربائي: السعة والقدرة والاستهلاك',
     'كام لتر تحتاج، وإيه اللي بتعمله القدرة، وليه الضمان أهم من أي ميزة.', 'اقرا الدليل'),
]

def card_html(lab, slug, title, blurb, cta):
    return ('<article class="card"><div class="b"><span class="lab">%s</span>'
            '<h3><a href="%s">%s</a></h3><p>%s</p>'
            '<div class="tier">الأسعار: مبننشرهاهاش على الصفحة دي، والسعر الحالي من صفحة المنتج.</div>'
            '</div></article>' % (lab, slug, title, blurb))

p = os.path.join(ROOT, 'cat-home.html')
s = open(p, encoding='utf-8').read()
new_cards = ''.join(card_html(*c) for c in HUB_CARDS if c[1] not in s)
if new_cards:
    s = s.replace('<div class="grid">', '<div class="grid">' + new_cards, 1)
    open(p, 'w', encoding='utf-8').write(s)

# ---- comps.html
COMP_CARDS = [
    ('c40.html', 'دفايات زيت ديلونجي: 7 ريشة ولا 9 ريشة ولا الرقمي',
     'تلات موديلات من نفس العيلة: القدرة والريش والتحكم والمؤقت والوزن.',),
    ('c41.html', 'سخانات مياه كهربائية 50 لتر: تورنيدو وأريستون وفريش',
     'السعة والقدرة ووقت التسخين وأقصى ضغط والضمان، بمواصفات من صفحات الشركات.',),
]
p = os.path.join(ROOT, 'comps.html')
s = open(p, encoding='utf-8').read()
add = ''
for slug, title, blurb in COMP_CARDS:
    if slug in s:
        continue
    add += ('<article class="card"><div class="b"><span class="lab">مقارنة</span>'
            '<h3><a href="%s">%s</a></h3><p>%s</p>'
            '<div class="tier">الأسعار: مبننشرهاهاش على الصفحة دي، والسعر الحالي من صفحة المنتج.</div>'
            '</div></article>' % (slug, title, blurb))
if add:
    s = s.replace('<div class="grid">', '<div class="grid">' + add, 1)
    open(p, 'w', encoding='utf-8').write(s)

# ---- homepage: winter strip + search index
p = os.path.join(ROOT, 'index.html')
s = open(p, encoding='utf-8').read()
if 'p20.html' not in s:
    strip = ('<div class="sec-h"><h2>الشتا: تدفئة وسخانات</h2>'
             '<a href="cat-home.html">كل حاجة عن الأجهزة المنزلية</a></div>\n'
             '<div class="grid3">'
             '<article class="mcard" data-tier="all"><span class="lab">دليل</span><h3><a href="p20.html">'
             'أفضل دفاية في مصر: زيت ولا سيراميك ولا هالوجين</a></h3>'
             '<p>النوع والمقاس والواط والأمان: إيه اللي يفرق فعلا قبل ما تدفع في دفاية.</p>'
             '<div class="tier">دليل اختيار</div></article>'
             '<article class="mcard" data-tier="all"><span class="lab">مقارنة</span><h3><a href="c40.html">'
             'دفايات زيت ديلونجي: 7 ريشة ولا 9 ريشة ولا الرقمي</a></h3>'
             '<p>تلات موديلات بنفس العيلة: القدرة والريش والتحكم والمؤقت.</p>'
             '<div class="tier">مواصفات من صفحات الشركة</div></article>'
             '<article class="mcard" data-tier="all"><span class="lab">مقارنة</span><h3><a href="c41.html">'
             'سخانات مياه كهربائية 50 لتر: تورنيدو وأريستون وفريش</a></h3>'
             '<p>السعة والقدرة ووقت التسخين والضمان جنب بعض.</p>'
             '<div class="tier">مواصفات من صفحات الشركات</div></article>'
             '</div>\n\n')
    s = s.replace('<div class="sec-h"><h2>موبايلات</h2>', strip + '<div class="sec-h"><h2>موبايلات</h2>', 1)

m = re.search(r'var idx=(\[.*?\]);', s, re.S)
if m:
    idx = json.loads(m.group(1))
    have = {e['u'] for e in idx}
    extra = [
        ('أفضل دفاية في مصر: زيت ولا سيراميك ولا هالوجين', 'p20.html', 'دفاية دفايات تدفئة زيت سيراميك هالوجين شتا'),
        ('دفايات زيت ديلونجي: 7 ريشة ولا 9 ريشة', 'c40.html', 'دفاية زيت ديلونجي تدفئة ريشة'),
        ('سخانات مياه كهربائية 50 لتر', 'c41.html', 'سخان سخانات مياه كهرباء تورنيدو اريستون فريش'),
        ('سخان مياه كهربائي: السعة والقدرة', 'p21.html', 'سخان مياه سعة قدرة ضمان تركيب'),
        ('إزاي تدفّي أوضة من غير ما تزود الفاتورة', 'p22.html', 'تدفئة اوضة فاتورة كهرباء عزل'),
    ]
    for t, u, k in extra:
        if u not in have:
            idx.append({'t': t, 'u': u, 'k': k})
    s = s[:m.start(1)] + json.dumps(idx, ensure_ascii=False) + s[m.end(1):]
open(p, 'w', encoding='utf-8').write(s)

for slug, n in written:
    print('wrote', slug, n)
print('sitemap urls:', open(os.path.join(ROOT, 'sitemap.xml'), encoding='utf-8').read().count('<loc>'))
