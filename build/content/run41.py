# -*- coding: utf-8 -*-
"""Render batch-41 pages (c80, p61) and wire them into hub, comps, homepage house section and search index.

The sitemap is NOT written here: run `python3 build/sitemap-build.py` as the last build step.
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen import page
import content_c80

import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))

PAGES = [
    (content_c80.C80, content_c80.c80_body()),
    (content_c80.P61, content_c80.p61_body()),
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
    ('مقارنة', 'c80.html', 'كاميرا مراقبة منزلية: C201 ولا C302؟',
     'الدقة والمكان والتخزين.'),
    ('دليل', 'p61.html', 'إزاي تختار كاميرا مراقبة منزلية',
     'الدقة والتخزين والمكان.'),
]
COMP_CARDS = [
    ('c80.html', 'كاميرا مراقبة منزلية: C201 ولا C302 ولا CW100 Dual؟',
     'الدقة والتخزين والحرارة، من صفحة الشركة.',),
]
MOVE_CARDS = [
    ('مقارنة', 'c80.html', 'كاميرا مراقبة منزلية: C201 ولا C302؟',
     'الدقة والمكان: الفرق اللي بيفرق فعلا.'),
    ('دليل', 'p61.html', 'إزاي تختار كاميرا مراقبة منزلية',
     'الدقة والتخزين والمكان.'),
]
IDX = [
    ('كاميرا مراقبة منزلية: C201 ولا C302 ولا CW100 Dual', 'c80.html', 'كاميرا مراقبة منزلية شاومي C201 C302 CW100 Dual دقة تخزين رؤية ليلية IP66'),
    ('إزاي تختار كاميرا مراقبة منزلية', 'p61.html', 'كاميرا مراقبة اختيار داخلية خارجية دقة تخزين سحابة كارت رؤية ليلية خصوصية'),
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
    anchor = '<div class="sec-h"><h2>أجهزة البيت</h2><a href="cat-home.html">كل حاجة عن الأجهزة المنزلية</a></div>\n'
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
