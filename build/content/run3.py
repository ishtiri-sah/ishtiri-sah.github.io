# -*- coding: utf-8 -*-
"""Render batch-2 pages (c42, p23) and wire them into sitemap, hubs, homepage and search index."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen
from gen import page
import content_c43

import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
TODAY = '2026-12-09'

PAGES = [
    (content_c43.C43, content_c43.c43_body()),
    (content_c43.P24, content_c43.p24_body()),
]

written = []
for meta, body in PAGES:
    html = page(meta, body)
    open(os.path.join(ROOT, meta['slug']), 'w', encoding='utf-8').write(html)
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
        s = s.replace('</urlset>', '<url><loc>%s</loc><lastmod>%s</lastmod></url></urlset>' % (loc, TODAY))
    open(p, 'w', encoding='utf-8').write(s)

def card_html(lab, slug, title, blurb):
    return ('<article class="card"><div class="b"><span class="lab">%s</span>'
            '<h3><a href="%s">%s</a></h3><p>%s</p>'
            '<div class="tier">الأسعار: مبننشرهاهاش على الصفحة دي، والسعر الحالي من صفحة المنتج.</div>'
            '</div></article>' % (lab, slug, title, blurb))

# ---- hub cards (cat-home.html)
HUB_CARDS = [
    ('مقارنة', 'c43.html', 'غسالة فريش 8 كيلو انفرتر ولا LG 8 كيلو بخار',
     'الموتور واللفات والبرامج والضمان والأبعاد جنب بعض.'),
    ('دليل', 'p24.html', 'إزاي تختار غسالة أوتوماتيك',
     'السعة واللفات والبرامج والتركيب قبل ما تدفع.'),
]
p = os.path.join(ROOT, 'cat-home.html')
s = open(p, encoding='utf-8').read()
new_cards = ''.join(card_html(*c) for c in HUB_CARDS if c[1] not in s)
if new_cards:
    s = s.replace('<div class="grid">', '<div class="grid">' + new_cards, 1)
    open(p, 'w', encoding='utf-8').write(s)

# ---- comps.html
COMP_CARDS = [
    ('c43.html', 'غسالة فريش 8 كيلو انفرتر ولا LG 8 كيلو بخار',
     'السعة والموتور واللفات والبرامج والبخار والضمان، بمواصفات من صفحات الشركتين.',),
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
if 'c43.html' not in s:
    extra = ('<article class="mcard" data-tier="all"><span class="lab">مقارنة</span><h3><a href="c43.html">'
             'غسالة فريش 8 كيلو انفرتر ولا LG 8 كيلو بخار</a></h3>'
             '<p>الموتور واللفات والبرامج والضمان: الفرق اللي بيفرق فعلا.</p>'
             '<div class="tier">مواصفات من صفحات الشركتين</div></article>'
             '<article class="mcard" data-tier="all"><span class="lab">دليل</span><h3><a href="p24.html">'
             'إزاي تختار غسالة أوتوماتيك</a></h3>'
             '<p>السعة واللفات والبرامج والتركيب: من الشقة للسعر.</p>'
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
        ('غسالة فريش 8 كيلو انفرتر ولا LG 8 كيلو بخار', 'c43.html', 'غسالة غسالات 8 كيلو فريش LG انفرتر بخار'),
        ('إزاي تختار غسالة أوتوماتيك', 'p24.html', 'غسالة اختيار سعة لفات برامج ضمان تركيب'),
    ]
    for t, u, k in extra:
        if u not in have:
            idx.append({'t': t, 'u': u, 'k': k})
    s = s[:m.start(1)] + json.dumps(idx, ensure_ascii=False) + s[m.end(1):]
    open(p, 'w', encoding='utf-8').write(s)

for slug, n in written:
    print('wrote', slug, n)
print('sitemap urls:', open(os.path.join(ROOT, 'sitemap.xml'), encoding='utf-8').read().count('<loc>'))
