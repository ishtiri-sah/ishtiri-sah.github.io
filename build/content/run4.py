# -*- coding: utf-8 -*-
"""Render batch-2 pages (c42, p23) and wire them into sitemap, hubs, homepage and search index."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen
from gen import page
import content_c44

import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
TODAY = '2026-12-09'

PAGES = [
    (content_c44.C44, content_c44.c44_body()),
    (content_c44.P25, content_c44.p25_body()),
]

written = []
for meta, body in PAGES:
    html = page(meta, body)
    open(os.path.join(ROOT, meta['slug']), 'w', encoding='utf-8').write(html)
    written.append((meta['slug'], len(html)))

# ---- sitemap
SKIP_SITEMAP = True  # the sitemap is owned by another agent: never touch it
for sm in (() if SKIP_SITEMAP else ('sitemap.xml', 'sitemap-2026.xml')):
    p = os.path.join(ROOT, sm)
    s = open(p, encoding='utf-8').read()
    for meta, _ in PAGES:
        loc = 'https://ishtiri-sah.github.io/' + meta['slug']
        if loc in s:
            continue
        s = s.replace('</urlset>', '<url><loc>%s</loc><lastmod>%s</lastmod></url></urlset>' % (loc, TODAY))
    open(p, 'w', encoding='utf-8').write(s)

def card_html(lab, slug, title, blurb):
    return ('<article class="card"><div class="b"><span class="lab">%s</span>'
            '<h3><a href="%s">%s</a></h3><p>%s</p>'
            '<div class="tier">الأسعار: مبننشرهاهاش على الصفحة دي، والسعر الحالي من صفحة المنتج.</div>'
            '</div></article>' % (lab, slug, title, blurb))

# ---- hub cards (cat-home.html)
HUB_CARDS = [
    ('مقارنة', 'c44.html', 'تلفزيون 43 بوصة: توشيبا 4K ولا سامسونج ولا TCL',
     'الدقة والمنافذ والضمان والأبعاد جنب بعض.'),
    ('دليل', 'p25.html', 'إزاي تختار تلفزيون',
     'المقاس والدقة والهرتز والمنافذ قبل ما تدفع.'),
]
p = os.path.join(ROOT, 'cat-home.html')
s = open(p, encoding='utf-8').read()
new_cards = ''.join(card_html(*c) for c in HUB_CARDS if c[1] not in s)
if new_cards:
    s = s.replace('<div class="grid">', '<div class="grid">' + new_cards, 1)
    open(p, 'w', encoding='utf-8').write(s)

# ---- comps.html
COMP_CARDS = [
    ('c44.html', 'تلفزيون 43 بوصة: توشيبا 4K ولا سامسونج U8000F ولا TCL QLED',
     'الدقة ومعدل التحديث والمنافذ والنظام والضمان، بمواصفات من صفحات الشركات.',),
]
p = os.path.join(ROOT, 'comps.html')
s = open(p, encoding='utf-8').read()
add = ''
for slug, title, blurb in COMP_CARDS:
    if slug in s:
        continue
    add += card_html('مقارنة', slug, title, blurb)
if add:
    s = s.replace('<div class="grid">', '<div class="grid">' + add, 1)
    open(p, 'w', encoding='utf-8').write(s)

# ---- homepage: winter strip (extend) + search index
p = os.path.join(ROOT, 'index.html')
s = open(p, encoding='utf-8').read()
if 'c44.html' not in s:
    extra = ('<article class="mcard" data-tier="all"><span class="lab">مقارنة</span><h3><a href="c44.html">'
             'تلفزيون 43 بوصة: توشيبا 4K ولا سامسونج ولا TCL</a></h3>'
             '<p>الدقة والمنافذ والضمان: الفرق اللي بيفرق فعلا.</p>'
             '<div class="tier">مواصفات من صفحات الشركات</div></article>'
             '<article class="mcard" data-tier="all"><span class="lab">دليل</span><h3><a href="p25.html">'
             'إزاي تختار تلفزيون</a></h3>'
             '<p>المقاس والدقة والهرتز والمنافذ: من الأوضة للسعر.</p>'
             '<div class="tier">دليل اختيار</div></article>')
    # insert before the closing of the winter grid3 (right before the blank line after it)
    m = re.search(r'(<div class="sec-h"><h2>الشتا.*?</div>\n\n)', s, re.S)
    if m:
        blk = m.group(1)
        blk2 = blk.replace('</div>\n\n', extra + '</div>\n\n')
        s = s[:m.start(1)] + blk2 + s[m.end(1):]
        open(p, 'w', encoding='utf-8').write(s)
    else:
        print('WARN: winter strip not found')

m = re.search(r'var idx=(\[.*?\]);', s, re.S)
if m:
    idx = json.loads(m.group(1))
    have = {e['u'] for e in idx}
    extra = [
        ('تلفزيون 43 بوصة: توشيبا 4K ولا سامسونج ولا TCL', 'c44.html', 'تلفزيون تليفزيون 43 بوصة 4K QLED توشيبا سامسونج TCL'),
        ('إزاي تختار تلفزيون', 'p25.html', 'تلفزيون اختيار دقة هرتز منافذ مسافة مشاهدة'),
    ]
    for t, u, k in extra:
        if u not in have:
            idx.append({'t': t, 'u': u, 'k': k})
    s = s[:m.start(1)] + json.dumps(idx, ensure_ascii=False) + s[m.end(1):]
    open(p, 'w', encoding='utf-8').write(s)

for slug, n in written:
    print('wrote', slug, n)
print('sitemap urls:', open(os.path.join(ROOT, 'sitemap.xml'), encoding='utf-8').read().count('<loc>'))
