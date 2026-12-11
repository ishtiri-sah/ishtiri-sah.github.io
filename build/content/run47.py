# -*- coding: utf-8 -*-
"""Render batch-47 pages (c86, p67) and wire them into hub, comps, homepage house section and search index.

The sitemap is NOT written here: run `python3 build/sitemap-build.py` as the last build step.
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen import page
import content_c86

import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))

PAGES = [
    (content_c86.C86, content_c86.c86_body()),
    (content_c86.P67, content_c86.p67_body()),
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
    ('مقارنة', 'c86.html', 'ديب فريزر أفقي ولا رأسي؟ زانوسي 255 ولا توشيبا 273 ولا LG 323',
     'الشكل والسعة والنوفروست.'),
    ('دليل', 'p67.html', 'إزاي تختار ديب فريزر',
     'الشكل والسعة والمساحة.'),
]
COMP_CARDS = [
    ('c86.html', 'ديب فريزر أفقي ولا رأسي؟ زانوسي 255 ولا توشيبا 273 ولا LG 323',
     'أفقي ديفروست ولا رأسي نوفروست: المواصفات من صفحات الشركات.',),
]
MOVE_CARDS = [
    ('مقارنة', 'c86.html', 'ديب فريزر أفقي ولا رأسي؟ زانوسي 255 ولا توشيبا 273 ولا LG 323',
     'الشكل والسعة والنوفروست: الفرق اللي بيفرق فعلا.'),
    ('دليل', 'p67.html', 'إزاي تختار ديب فريزر',
     'الشكل والسعة والمساحة والنوفروست.'),
]
IDX = [
    ('ديب فريزر أفقي ولا رأسي؟ زانوسي 255 ولا توشيبا 273 ولا LG 323', 'c86.html', 'ديب فريزر فريزر أفقي رأسي زانوسي توشيبا LG نوفروست ديفروست تجميد سعة تخزين لحمة'),
    ('إزاي تختار ديب فريزر', 'p67.html', 'ديب فريزر اختيار أفقي رأسي سعة صافية أبعاد نوفروست ديفروست استهلاك ضمان'),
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
        print('WARN: home section not found')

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

# ---- visible publish/update dates on the new guide (guide_body uses fixed constants)
gp = os.path.join(ROOT, 'p67.html')
g = open(gp, encoding='utf-8').read()
g = g.replace('نُشر 9 ديسمبر 2026', 'نُشر 10 ديسمبر 2026').replace('آخر تحديث: 9 ديسمبر 2026', 'آخر تحديث: 10 ديسمبر 2026')
open(gp, 'w', encoding='utf-8').write(g)
print('dates fixed on p67')
