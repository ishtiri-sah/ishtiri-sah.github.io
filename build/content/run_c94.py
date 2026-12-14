# -*- coding: utf-8 -*-
"""Render c94 (three 1.5 HP split ACs), wire the category cards and the search index."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen import page
import content_c94 as M

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

PAGES = [(M.C94, M.c94_body())]

for meta, body in PAGES:
    html = page(meta, body)
    open(os.path.join(ROOT, meta['slug']), 'w', encoding='utf-8').write(html)
    print('wrote', meta['slug'], len(html))


def card(lab, slug, title, blurb, tier):
    return ('<article class="card"><div class="b"><span class="lab">%s</span>'
            '<h3><a href="%s">%s</a></h3><p>%s</p>'
            '<div class="tier">%s</div></div></article>' % (lab, slug, title, blurb, tier))


HUBS = [
    ('cat-home.html', ('مقارنة', 'c94.html', 'تكييف 1.5 حصان: تبريد ولا بارد وساخن ولا إنفرتر؟',
                       'الفرق بين التلاتة مش في الحصان: في اللي الجهاز بيعمله وفي الكومبريسور.',
                       'الأسعار مقروءة 11 ديسمبر 2026، 7:01 مساءً من صفحة المنتج.')),
    ('index.html', ('مقارنة', 'c94.html', 'تكييف 1.5 حصان: بتدفع في إيه؟',
                    'تبريد فقط ولا بارد وساخن ولا إنفرتر، بفرق 2,000 جنيه.',
                    'الأسعار مقروءة 11 ديسمبر 2026، 7:01 مساءً من صفحة المنتج.')),
]
for hub, c in HUBS:
    p = os.path.join(ROOT, hub)
    s = open(p, encoding='utf-8').read()
    if 'href="%s"' % c[1] in s:
        print('already in', hub, c[1])
        continue
    anchor = '<div class="grid3" id="cmpgrid">' if '<div class="grid3" id="cmpgrid">' in s else '<div class="grid">'
    assert anchor in s, 'no card anchor in %s' % hub
    s = s.replace(anchor, anchor + card(*c), 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('card ->', hub, c[1])

# comps.html list: add next to the newest comparison links
p = os.path.join(ROOT, 'comps.html')
s = open(p, encoding='utf-8').read()
anchor = '<a href="c93.html">'
if 'href="c94.html"' not in s and anchor in s:
    add = '<a href="c94.html">تكييف 1.5 حصان: تبريد فقط ولا بارد وساخن ولا إنفرتر؟</a>'
    s = s.replace(anchor, add + anchor, 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('comps.html updated')
else:
    print('comps.html skip')

IDX = [
    ('تكييف 1.5 حصان: تبريد فقط ولا بارد وساخن ولا إنفرتر؟', 'c94.html',
     'تكييف مقارنة هايسنس AS-12 هاير HSU-12KCRIC 1.5 حصان تبريد تسخين إنفرتر سعر 2B'),
]
p = os.path.join(ROOT, 'index.html')
s = open(p, encoding='utf-8').read()
m = re.search(r'var idx=(\[.*?\]);', s, re.S)
if m:
    idx = json.loads(m.group(1))
    have = {e['u'] for e in idx}
    added = 0
    for t, u, k in IDX:
        if u not in have:
            idx.append({'t': t, 'u': u, 'k': k})
            added += 1
    if added:
        new = json.dumps(idx, ensure_ascii=False, separators=(',', ':'))
        s = s[:m.start(1)] + new + s[m.end(1):]
        open(p, 'w', encoding='utf-8').write(s)
    print('index entries added', added, 'total', len(idx))
else:
    print('index not found')
