# -*- coding: utf-8 -*-
"""Render batch-2 pages (c42, p23) and wire them into sitemap, hubs, homepage and search index."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen
from gen import page
import content_c45

import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
TODAY = '2026-12-09'

PAGES = [
    (content_c45.C45, content_c45.c45_body()),
    (content_c45.P26, content_c45.p26_body()),
]

written = []
for meta, body in PAGES:
    html = page(meta, body)
    open(os.path.join(ROOT, meta['slug']), 'w', encoding='utf-8').write(html)
    written.append((meta['slug'], len(html)))

def card_html(lab, slug, title, blurb):
    return ('<article class="card"><div class="b"><span class="lab">%s</span>'
            '<h3><a href="%s">%s</a></h3><p>%s</p>'
            '<div class="tier">الأسعار: مبننشرهاهاش على الصفحة دي، والسعر الحالي من صفحة المنتج.</div>'
            '</div></article>' % (lab, slug, title, blurb))

# ---- hub cards (cat-home.html)
HUB_CARDS = [
    ('مقارنة', 'c45.html', 'تكييف 1.5 حصان: شارب ولا LG بارد وساخن ولا بارد بس',
     'السعة والتدفئة والسحب والضمان جنب بعض.'),
    ('دليل', 'p26.html', 'إزاي تختار تكييف',
     'الحصان والـBTU والإنفرتر والتركيب قبل ما تدفع.'),
]
p = os.path.join(ROOT, 'cat-home.html')
s = open(p, encoding='utf-8').read()
new_cards = ''.join(card_html(*c) for c in HUB_CARDS if c[1] not in s)
if new_cards:
    s = s.replace('<div class="grid">', '<div class="grid">' + new_cards, 1)
    open(p, 'w', encoding='utf-8').write(s)

# ---- comps.html
COMP_CARDS = [
    ('c45.html', 'تكييف 1.5 حصان: شارب بارد وساخن ولا LG DUALCOOL ولا LG بارد بس',
     'سعة التبريد والتدفئة والسحب والضمان، بمواصفات من صفحات الشركات.',),
]
p = os.path.join(ROOT, 'comps.html')
s = open(p, encoding='utf-8').read()
add = ''
for slug, title, blurb in COMP_CARDS:
    if slug in s:
        continue
    add += card_html('مقارنة', slug, title, blurb)
if add:
    s = s.replace('<div class="grid">', '<div class="grid">' + add, 1)
    open(p, 'w', encoding='utf-8').write(s)

# ---- homepage: winter strip (extend) + search index
p = os.path.join(ROOT, 'index.html')
s = open(p, encoding='utf-8').read()
if 'c45.html' not in s:
    extra = ('<article class="mcard" data-tier="all"><span class="lab">مقارنة</span><h3><a href="c45.html">'
             'تكييف 1.5 حصان: شارب ولا LG</a></h3>'
             '<p>السعة والتدفئة والسحب والضمان: الفرق اللي بيفرق فعلا.</p>'
             '<div class="tier">مواصفات من صفحات الشركات</div></article>'
             '<article class="mcard" data-tier="all"><span class="lab">دليل</span><h3><a href="p26.html">'
             'إزاي تختار تكييف</a></h3>'
             '<p>الحصان والـBTU والإنفرتر والتركيب: من الأوضة للسعر.</p>'
             '<div class="tier">دليل اختيار</div></article>')
    # insert before the closing of the winter grid3 (right before the blank line after it)
    m = re.search(r'(<div class="sec-h"><h2>الشتا.*?</div>\n\n)', s, re.S)
    if m:
        blk = m.group(1)
        blk2 = blk.replace('</div>\n\n', extra + '</div>\n\n')
        s = s[:m.start(1)] + blk2 + s[m.end(1):]
        open(p, 'w', encoding='utf-8').write(s)
    else:
        print('WARN: winter strip not found')

m = re.search(r'var idx=(\[.*?\]);', s, re.S)
if m:
    idx = json.loads(m.group(1))
    have = {e['u'] for e in idx}
    extra = [
        ('تكييف 1.5 حصان: شارب ولا LG', 'c45.html', 'تكييف مكيف 1.5 حصان انفرتر شارب LG بارد ساخن'),
        ('إزاي تختار تكييف', 'p26.html', 'تكييف اختيار حصان BTU انفرتر تركيب ضمان'),
    ]
    for t, u, k in extra:
        if u not in have:
            idx.append({'t': t, 'u': u, 'k': k})
    s = s[:m.start(1)] + json.dumps(idx, ensure_ascii=False) + s[m.end(1):]
    open(p, 'w', encoding='utf-8').write(s)

for slug, n in written:
    print('wrote', slug, n)
print('sitemap urls:', open(os.path.join(ROOT, 'sitemap.xml'), encoding='utf-8').read().count('<loc>'))
