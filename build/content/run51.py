# -*- coding: utf-8 -*-
"""Render batch-51 pages (c90, p71) and wire them into hub, comps, homepage and search index.

The sitemap is NOT written here: run `python3 build/sitemap-build.py` as the last build step.
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen import page
import content_c90

import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))

PAGES = [
    (content_c90.C90, content_c90.c90_body()),
    (content_c90.P71, content_c90.p71_body()),
]

def nw(b):
    # wrap multi-word Latin model names in text nodes only (never inside attributes)
    out = []
    for part in re.split(r'(<[^>]*>)', b):
        if part.startswith('<'):
            out.append(part)
        else:
            t = re.sub(r'AROE (6R395C|6R253H)', r'<span style="white-space:nowrap">AROE \1</span>', part)
            t = re.sub(r'(\d+ (?:لتر|واط|سم|كجم|دقيقة|سنة|سنين|فولت|هرتز|باسكال|حصان))', r'<span style="white-space:nowrap">\1</span>', t)
            out.append(t)
    return ''.join(out)


for meta, body in PAGES:
    body = nw(body)
    open(os.path.join(ROOT, meta['slug']), 'w', encoding='utf-8').write(page(meta, body))
    print('wrote', meta['slug'])


def card_html(lab, slug, title, blurb):
    return ('<article class="card"><div class="b"><span class="lab">%s</span>'
            '<h3><a href="%s">%s</a></h3><p>%s</p>'
            '<div class="tier">الأسعار: مبننشرهاهاش على الصفحة دي، والسعر الحالي من صفحة المنتج.</div>'
            '</div></article>' % (lab, slug, title, blurb))


HUB_CARDS = [
    ('مقارنة', 'c90.html', 'فرن بلت إن 60 سم: أريستون 72 لتر ولا فريش 73 لتر؟',
     'السعة والوظائف والضمان.'),
    ('دليل', 'p71.html', 'إزاي تختار فرن بلت إن 60 سم',
     'السعة والوظائف والتركيب.'),
]
COMP_CARDS = [
    ('c90.html', 'فرن بلت إن 60 سم: أريستون 72 لتر ولا فريش 73 لتر؟',
     'أريستون ولا فريش: المواصفات من صفحات الشركات.',),
]
MOVE_CARDS = [
    ('مقارنة', 'c90.html', 'فرن بلت إن 60 سم: أريستون 72 لتر ولا فريش 73 لتر؟',
     'السعة والوظائف والضمان: الفرق اللي بيفرق فعلا.'),
    ('دليل', 'p71.html', 'إزاي تختار فرن بلت إن 60 سم',
     'السعة والوظائف والتركيب.'),
]
IDX = [
    ('فرن بلت إن 60 سم: أريستون 72 لتر ولا فريش 73 لتر؟', 'c90.html', 'فرن بلت إن 60 سم أريستون AROE 6R395C 6R253H فريش GEOFR60CMS سعة لتر تصنيف طاقة شواية مروحة تنظيف بالبخار ضمان'),
    ('إزاي تختار فرن بلت إن 60 سم', 'p71.html', 'فرن بلت إن اختيار سعة لتر تصنيف طاقة A+ شواية مروحة تنظيف بخار قدرة واط خط كهرباء أبعاد ضمان تركيب'),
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
gp = os.path.join(ROOT, 'p71.html')
g = open(gp, encoding='utf-8').read()
g = g.replace('نُشر 9 ديسمبر 2026', 'نُشر 10 ديسمبر 2026').replace('آخر تحديث: 9 ديسمبر 2026', 'آخر تحديث: 10 ديسمبر 2026')
open(gp, 'w', encoding='utf-8').write(g)
print('dates fixed on p71')
