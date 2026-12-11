# -*- coding: utf-8 -*-
"""Render batch-45 pages (c84, p65) and wire them into hub, comps, homepage house section and search index.

The sitemap is NOT written here: run `python3 build/sitemap-build.py` as the last build step.
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen import page
import content_c84

import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))

PAGES = [
    (content_c84.C84, content_c84.c84_body()),
    (content_c84.P65, content_c84.p65_body()),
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
    ('مقارنة', 'c84.html', 'تلفزيون 55 بوصة: A Pro 2026 ولا A 2025؟',
     'الشاشة و HDR والمنافذ.'),
    ('دليل', 'p65.html', 'إزاي تختار تلفزيون 55 بوصة',
     'الشاشة والمسافة والمنافذ.'),
]
COMP_CARDS = [
    ('c84.html', 'تلفزيون 55 بوصة: شاومي A Pro 2026 ولا A 2025؟',
     'نوع الشاشة و HDR والمنافذ، من صفحة الشركة.',),
]
MOVE_CARDS = [
    ('مقارنة', 'c84.html', 'تلفزيون 55 بوصة: A Pro 2026 ولا A 2025؟',
     'الشاشة و HDR: الفرق اللي بيفرق فعلا.'),
    ('دليل', 'p65.html', 'إزاي تختار تلفزيون 55 بوصة',
     'الشاشة والمسافة والمنافذ.'),
]
IDX = [
    ('تلفزيون 55 بوصة: شاومي A Pro 2026 ولا A 2025', 'c84.html', 'تلفزيون 55 بوصة شاومي A Pro 2026 A 2025 QLED 4K HDR10 منافذ جوجل تي في'),
    ('إزاي تختار تلفزيون 55 بوصة', 'p65.html', 'تلفزيون اختيار 55 بوصة مسافة شاشة QLED LED HDR معدل تحديث منافذ ساوند بار'),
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
