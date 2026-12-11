# -*- coding: utf-8 -*-
"""Render batch-37 pages (c76, p57) and wire them into hub, comps, homepage house section and search index.

The sitemap is NOT written here: run `python3 build/sitemap-build.py` as the last build step.
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen import page
import content_c76

import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))

PAGES = [
    (content_c76.C76, content_c76.c76_body()),
    (content_c76.P57, content_c76.p57_body()),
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
    ('مقارنة', 'c76.html', 'ماكينة قهوة أوتوماتيك: 1200 ولا 3200؟',
     'المشروبات ونظام الحليب.'),
    ('دليل', 'p57.html', 'إزاي تختار ماكينة قهوة أوتوماتيك',
     'المشروبات ونظام الحليب.'),
]
COMP_CARDS = [
    ('c76.html', 'ماكينة قهوة أوتوماتيك: فيليبس 1200 ولا 3200؟',
     'المشروبات والحليب والمطحنة، من صفحة الشركة.',),
]
MOVE_CARDS = [
    ('مقارنة', 'c76.html', 'ماكينة قهوة أوتوماتيك: 1200 ولا 3200؟',
     'المشروبات والحليب: الفرق اللي بيفرق فعلا.'),
    ('دليل', 'p57.html', 'إزاي تختار ماكينة قهوة أوتوماتيك',
     'المشروبات ونظام الحليب.'),
]
IDX = [
    ('ماكينة قهوة أوتوماتيك: 1200 ولا 3200', 'c76.html', 'ماكينة قهوة أوتوماتيك فيليبس 1200 3200 لاتيه جو مطحنة سيراميك كابوتشينو'),
    ('إزاي تختار ماكينة قهوة أوتوماتيك', 'p57.html', 'ماكينة قهوة اختيار مشروبات حليب مطحنة فلتر ترسبات صيانة'),
]

# ---- hub cards (cat-home.html)
p = os.path.join(ROOT, 'cat-kitchen.html')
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
