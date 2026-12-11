# -*- coding: utf-8 -*-
"""Render batch-36 pages (c75, p56) and wire them into hub, comps, homepage house section and search index.

The sitemap is NOT written here: run `python3 build/sitemap-build.py` as the last build step.
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen import page
import content_c75

import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))

PAGES = [
    (content_c75.C75, content_c75.c75_body()),
    (content_c75.P56, content_c75.p56_body()),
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
    ('مقارنة', 'c75.html', 'كيبورد جيمنج: Mech-Dome ولا ميكانيكي؟',
     'المفاتيح ونقطة التشغيل.'),
    ('دليل', 'p56.html', 'إزاي تختار كيبورد جيمنج',
     'المفاتيح ونقطة التشغيل.'),
]
COMP_CARDS = [
    ('c75.html', 'كيبورد جيمنج: G213 ولا G413 ولا G512 X 75؟',
     'المفاتيح ونقطة التشغيل والإضاءة، من صفحة الشركة.',),
]
MOVE_CARDS = [
    ('مقارنة', 'c75.html', 'كيبورد جيمنج: Mech-Dome ولا ميكانيكي؟',
     'المفاتيح ونقطة التشغيل: الفرق اللي بيفرق فعلا.'),
    ('دليل', 'p56.html', 'إزاي تختار كيبورد جيمنج',
     'المفاتيح ونقطة التشغيل.'),
]
IDX = [
    ('كيبورد جيمنج: Mech-Dome ولا ميكانيكي', 'c75.html', 'كيبورد جيمنج لوجيتك G213 G413 G512 مفاتيح ميكانيكي تناظري نقطة تشغيل RGB'),
    ('إزاي تختار كيبورد جيمنج', 'p56.html', 'كيبورد جيمنج اختيار مفاتيح ميكانيكي ميمبرين نقطة تشغيل مقاس RGB ماكرو'),
]

# ---- hub cards (cat-home.html)
p = os.path.join(ROOT, 'cat-computer.html')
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
