# -*- coding: utf-8 -*-
"""Render batch-42 pages (c81, p62) and wire them into hub, comps, homepage house section and search index.

The sitemap is NOT written here: run `python3 build/sitemap-build.py` as the last build step.
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen import page
import content_c81

import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))

PAGES = [
    (content_c81.C81, content_c81.c81_body()),
    (content_c81.P62, content_c81.p62_body()),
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
    ('مقارنة', 'c81.html', 'فرشاة أسنان كهربائية: 5100 ولا 6100؟',
     'الأوضاع والرؤوس والملحقات.'),
    ('دليل', 'p62.html', 'إزاي تختار فرشاة أسنان كهربائية',
     'الأوضاع والرؤوس والتكلفة.'),
]
COMP_CARDS = [
    ('c81.html', 'فرشاة أسنان كهربائية: سونيكير 5100 ولا 6100 ولا DiamondClean؟',
     'الأوضاع والقوة والملحقات، من صفحة الشركة.',),
]
MOVE_CARDS = [
    ('مقارنة', 'c81.html', 'فرشاة أسنان كهربائية: 5100 ولا 6100؟',
     'الأوضاع والرؤوس: الفرق اللي بيفرق فعلا.'),
    ('دليل', 'p62.html', 'إزاي تختار فرشاة أسنان كهربائية',
     'الأوضاع والرؤوس والتكلفة.'),
]
IDX = [
    ('فرشاة أسنان كهربائية: سونيكير 5100 ولا 6100 ولا DiamondClean', 'c81.html', 'فرشاة اسنان كهربائية فيليبس سونيكير ProtectiveClean 5100 6100 DiamondClean اوضاع حساس ضغط رؤوس'),
    ('إزاي تختار فرشاة أسنان كهربائية', 'p62.html', 'فرشاة اسنان كهربائية اختيار صوتية دوارة اوضاع حساس ضغط رؤوس بديلة بطارية'),
]

# ---- hub cards (cat-care.html)
p = os.path.join(ROOT, 'cat-care.html')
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
