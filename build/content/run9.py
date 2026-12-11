# -*- coding: utf-8 -*-
"""Render batch-6 pages (c46, p27) and wire them into hub, comps, homepage house section and search index.

The sitemap is NOT written here: run `python3 build/sitemap-build.py` as the last build step.
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen import page
import content_c49

import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))

PAGES = [
    (content_c49.C49, content_c49.c49_body()),
    (content_c49.P30, content_c49.p30_body()),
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
    ('مقارنة', 'c49.html', 'غلاية كهربائية: ستانلس ولا زجاج؟ تورنيدو ولا فريش',
     'الخامة والقدرة والفلتر والحماية والضمان جنب بعض.'),
    ('دليل', 'p30.html', 'إزاي تختار توستر',
     'شريحتين ولا 4، والتحمير والوظائف وصينية الفتات.'),
]
COMP_CARDS = [
    ('c49.html', 'غلاية كهربائية: تورنيدو TKS-2217E ستانلس ولا TKG-2117 زجاج ولا فريش EGK17000',
     'الخامة والقدرة والفلتر والحماية والضمان، بمواصفات من صفحات الشركات.',),
]
MOVE_CARDS = [
    ('مقارنة', 'c49.html', 'غلاية كهربائية: ستانلس ولا زجاج؟',
     'الخامة والقدرة والحماية: الفرق اللي بيفرق فعلا.'),
    ('دليل', 'p30.html', 'إزاي تختار توستر',
     'الشريحة والتحمير والفتات والأمان.'),
]
IDX = [
    ('غلاية كهربائية: ستانلس ولا زجاج', 'c49.html', 'غلاية كاتيل ستانلس زجاج 1.7 لتر تورنيدو فريش شاي'),
    ('إزاي تختار توستر', 'p30.html', 'توستر اختيار شريحتين تحمير ديفروست فتات عيش توست'),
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
    '<article class="mcard" data-tier="all"><span class="lab">%s</span><h3><a href="%s">%s</a></h3>'
    '<p>%s</p><div class="tier">%s</div></article>'
    % (lab, slug, title, blurb, 'مواصفات من صفحة الشركة' if lab == 'مقارنة' else 'دليل اختيار')
    for lab, slug, title, blurb in MOVE_CARDS if slug not in s)
if new_cards:
    m = re.search(r'<div class="sec-h"><h2>أجهزة البيت.*?</div>\n\n', s, re.S)
    if m:
        blk = m.group(0)
        s = s.replace(blk, blk.replace('</div>\n\n', new_cards + '</div>\n\n'), 1)
        open(p, 'w', encoding='utf-8').write(s)
    else:
        print('WARN: house section not found')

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
