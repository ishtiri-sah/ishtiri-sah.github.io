# -*- coding: utf-8 -*-
"""Render batch-43 pages (c82, p63) and wire them into hub, comps, homepage house section and search index.

The sitemap is NOT written here: run `python3 build/sitemap-build.py` as the last build step.
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen import page
import content_c82

import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))

PAGES = [
    (content_c82.C82, content_c82.c82_body()),
    (content_c82.P63, content_c82.p63_body()),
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
    ('مقارنة', 'c82.html', 'مقوي واي فاي ولا شبكة mesh؟',
     'التغطية والسرعة والوحدات.'),
    ('دليل', 'p63.html', 'إزاي تختار مقوي واي فاي أو شبكة mesh',
     'التغطية والسرعة والوحدات.'),
]
COMP_CARDS = [
    ('c82.html', 'مقوي واي فاي ولا شبكة mesh: Deco X10 و X20 و RE705X',
     'السرعات والمنافذ والتغطية، من صفحة الشركة.',),
]
MOVE_CARDS = [
    ('مقارنة', 'c82.html', 'مقوي واي فاي ولا شبكة mesh؟',
     'التغطية والسرعة: الفرق اللي بيفرق فعلا.'),
    ('دليل', 'p63.html', 'إزاي تختار مقوي واي فاي أو شبكة mesh',
     'التغطية والسرعة والوحدات.'),
]
IDX = [
    ('مقوي واي فاي ولا شبكة mesh: Deco X10 و X20 و RE705X', 'c82.html', 'مقوي واي فاي شبكة mesh TP-Link Deco X10 X20 RE705X تغطية سرعة واي فاي 6'),
    ('إزاي تختار مقوي واي فاي أو شبكة mesh', 'p63.html', 'مقوي واي فاي اختيار شبكة mesh تغطية وحدات سرعة نطاق منافذ تشفير'),
]

# ---- hub cards (cat-computer.html)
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
