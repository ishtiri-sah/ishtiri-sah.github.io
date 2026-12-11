# -*- coding: utf-8 -*-
"""Render batch-27 pages (c66, p47) and wire them into hub, comps, homepage house section and search index.

The sitemap is NOT written here: run `python3 build/sitemap-build.py` as the last build step.
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen import page
import content_c66

import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))

PAGES = [
    (content_c66.C66, content_c66.c66_body()),
    (content_c66.P47, content_c66.p47_body()),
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
    ('مقارنة', 'c66.html', 'بوتاجاز 5 شعلة 90×60',
     'الأمان وفنر الفرن والمقاس والخامة.'),
    ('دليل', 'p47.html', 'إزاي تختار بوتاجاز 5 شعلة',
     'المقاس والأمان ونوع الغاز.'),
]
COMP_CARDS = [
    ('c66.html', 'بوتاجاز 5 شعلة 90×60: أمان كامل ولا من غيره؟',
     'تلات بوتاجازات فريش بمواصفات من صفحة الشركة.',),
]
MOVE_CARDS = [
    ('مقارنة', 'c66.html', 'بوتاجاز 5 شعلة 90×60',
     'الأمان وفنر الفرن: الفرق اللي بيفرق فعلا.'),
    ('دليل', 'p47.html', 'إزاي تختار بوتاجاز 5 شعلة',
     'المقاس والأمان ونوع الغاز.'),
]
IDX = [
    ('بوتاجاز 5 شعلة 90×60: أمان كامل ولا من غيره', 'c66.html', 'بوتاجاز خمس شعلات 90 60 فريش روك جامبو بروفيشنال امان فنر فرن درج تدفئة ضمان'),
    ('إزاي تختار بوتاجاز 5 شعلة', 'p47.html', 'بوتاجاز اختيار مقاس 90 60 امان كامل فنر فرن نوع غاز تركيب ضمان'),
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
