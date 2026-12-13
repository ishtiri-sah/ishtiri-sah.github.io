# -*- coding: utf-8 -*-
"""Render batch-51 page (c93), wire the category cards and the search index."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen import page
import content_c93 as M

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

PAGES = [(M.C93, M.c93_body())]

for meta, body in PAGES:
    html = page(meta, body)
    open(os.path.join(ROOT, meta['slug']), 'w', encoding='utf-8').write(html)
    print('wrote', meta['slug'], len(html))


def card(lab, slug, title, blurb, tier):
    return ('<article class="card"><div class="b"><span class="lab">%s</span>'
            '<h3><a href="%s">%s</a></h3><p>%s</p>'
            '<div class="tier">%s</div></div></article>' % (lab, slug, title, blurb, tier))


HUBS = [
    ('cat-kitchen.html', ('مقارنة', 'c93.html', 'قلاية هوائية: فريش ولا تيفال ولا كيسليكت؟ بتدفع في إيه؟',
                          'السعة والقدرة والتحكم والضمان، وإيه اللي بتدفعه في كل فرق سعر.',
                          'الأسعار مقروءة 13 ديسمبر 2026، 8:23 مساءً من صفحة المنتج.')),
    ('index.html', ('مقارنة', 'c93.html', 'قلاية هوائية: بتدفع في إيه؟',
                    'فريش 7 لتر ولا تيفال 5 لتر ولا كيسليكت 8 لتر.',
                    'الأسعار مقروءة 13 ديسمبر 2026، 8:23 مساءً من صفحة المنتج.')),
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
anchor = '<a href="c92.html">'
if 'href="c93.html"' not in s and anchor in s:
    add = '<a href="c93.html">قلاية هوائية: فريش ولا تيفال ولا كيسليكت؟ بتدفع في إيه؟</a>'
    s = s.replace(anchor, add + anchor, 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('comps.html updated')
else:
    print('comps.html skip')

IDX = [
    ('قلاية هوائية: فريش ولا تيفال ولا كيسليكت؟ بتدفع في إيه؟', 'c93.html',
     'قلاية هوائية مقارنة فريش FAF-M1800 تيفال EY2458E2 كيسليكت AF800B سعة قدرة سعر 2B'),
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
