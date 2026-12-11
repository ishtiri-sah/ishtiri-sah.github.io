# -*- coding: utf-8 -*-
"""Render batch-34 pages (c73, p54) and wire them into hub, comps, homepage house section and search index.

The sitemap is NOT written here: run `python3 build/sitemap-build.py` as the last build step.
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen import page
import content_c73

import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))

PAGES = [
    (content_c73.C73, content_c73.c73_body()),
    (content_c73.P54, content_c73.p54_body()),
]

for meta, body in PAGES:
    open(os.path.join(ROOT, meta['slug']), 'w', encoding='utf-8').write(page(meta, body))
    print('wrote', meta['slug'])


def card_html(lab, slug, title, blurb):
    return ('<article class="card"><div class="b"><span class="lab">%s</span>'
            '<h3><a href="%s">%s</a></h3><p>%s</p>'
            '<div class="tier">الأسعار: مبننشرهاهاش على الصفحة دي، والسعر الحالي من صفحة المنتج.</div>'
            '</div></article>' % (lab, slug, title, blurb))


HUB_CARDS = [
    ('مقارنة', 'c73.html', 'مكنسة روبوت: من الأرخص للأوتوماتيك',
     'الشفط والبطارية والمحطة.'),
    ('دليل', 'p54.html', 'إزاي تختار مكنسة روبوت',
     'الشفط والبطارية والمحطة.'),
]
COMP_CARDS = [
    ('c73.html', 'مكنسة روبوت: شاومي E5 ولا S40 ولا H50 Pro؟',
     'الشفط والبطارية والمحطة، من صفحة الشركة.',),
]
MOVE_CARDS = [
    ('مقارنة', 'c73.html', 'مكنسة روبوت: من الأرخص للأوتوماتيك',
     'الشفط والبطارية: الفرق اللي بيفرق فعلا.'),
    ('دليل', 'p54.html', 'إزاي تختار مكنسة روبوت',
     'الشفط والبطارية والمحطة.'),
]
IDX = [
    ('مكنسة روبوت: من الأرخص للأوتوماتيك', 'c73.html', 'مكنسة روبوت شاومي E5 S40 H50 Pro شفط باسكال بطارية مسح محطة'),
    ('إزاي تختار مكنسة روبوت', 'p54.html', 'مكنسة روبوت اختيار شفط باسكال بطارية مسح محطة فلاتر ملاحة'),
]

# ---- hub cards (cat-home.html)
p = os.path.join(ROOT, 'cat-home.html')
s = open(p, encoding='utf-8').read()
add = ''.join(card_html(*c) for c in HUB_CARDS if c[1] not in s)
if add:
    s = s.replace('<div class="grid">', '<div class="grid">' + add, 1)
    open(p, 'w', encoding='utf-8').write(s)

# ---- comps.html
p = os.path.join(ROOT, 'comps.html')
s = open(p, encoding='utf-8').read()
add = ''.join(card_html('مقارنة', *c) for c in COMP_CARDS if c[0] not in s)
if add:
    s = s.replace('<div class="grid">', '<div class="grid">' + add, 1)
    open(p, 'w', encoding='utf-8').write(s)

# ---- homepage: "أجهزة البيت" section (never the winter strip) + search index
p = os.path.join(ROOT, 'index.html')
s = open(p, encoding='utf-8').read()
new_cards = ''.join(
    '<div class="grid3"><article class="mcard" data-tier="all"><span class="lab">%s</span><h3><a href="%s">%s</a></h3>'
    '<p>%s</p><div class="tier">%s</div></article></div>'
    % (lab, slug, title, blurb, 'مواصفات من صفحة الشركة' if lab == 'مقارنة' else 'دليل اختيار')
    for lab, slug, title, blurb in MOVE_CARDS if 'href="%s"' % slug not in s)
if new_cards:
    anchor = '<div class="sec-h"><h2>أحدث المقارنات</h2><a href="comps.html">كل المقارنات</a></div>\n'
    if anchor in s:
        s = s.replace(anchor, anchor + new_cards + '\n', 1)
        open(p, 'w', encoding='utf-8').write(s)
    else:
        print('WARN: latest-comparisons section not found')

m = re.search(r'var idx=(\[.*?\]);', s, re.S)
if m:
    idx = json.loads(m.group(1))
    have = {e['u'] for e in idx}
    for t, u, k in IDX:
        if u not in have:
            idx.append({'t': t, 'u': u, 'k': k})
    s = s[:m.start(1)] + json.dumps(idx, ensure_ascii=False) + s[m.end(1):]
    open(p, 'w', encoding='utf-8').write(s)

print('wired hub/comps/homepage/idx')
