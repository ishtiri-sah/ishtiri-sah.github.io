# -*- coding: utf-8 -*-
"""Render batch-50 pages (c91, c92), wire the category cards and the search index."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen import page
import content_c91_c92 as M

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

PAGES = [(M.C91, M.c91_body()), (M.C92, M.c92_body())]

for meta, body in PAGES:
    html = page(meta, body)
    open(os.path.join(ROOT, meta['slug']), 'w', encoding='utf-8').write(html)
    print('wrote', meta['slug'], len(html))


def card(lab, slug, title, blurb, tier):
    return ('<article class="card"><div class="b"><span class="lab">%s</span>'
            '<h3><a href="%s">%s</a></h3><p>%s</p>'
            '<div class="tier">%s</div></div></article>' % (lab, slug, title, blurb, tier))


HUBS = [
    ('cat-home.html', ('مقارنة', 'c91.html', 'سخان مياه فوري: 9 ولا 11 ولا 13.5 كيلو وات؟',
                       'القدرة والضمان وإيه اللي يناسب شقتك.',
                       'السعر مكتوب بتاريخ قراءته من صفحة المنتج.')),
    ('cat-audio.html', ('مقارنة', 'c92.html', 'سماعة أذن بعزل ضوضاء: هواوي ولا أنكر؟',
                        'البطارية والمقاومة والدرايفر.',
                        'السعر مكتوب بتاريخ قراءته من صفحة المنتج.')),
]
for hub, c in HUBS:
    p = os.path.join(ROOT, hub)
    s = open(p, encoding='utf-8').read()
    if 'href="%s"' % c[1] in s:
        print('already in', hub, c[1])
        continue
    s = s.replace('<div class="grid">', '<div class="grid">' + card(*c), 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('card ->', hub, c[1])

# comps.html list: add both next to the newest comparison links
p = os.path.join(ROOT, 'comps.html')
s = open(p, encoding='utf-8').read()
anchor = '<a href="c90.html">'
if 'href="c91.html"' not in s and anchor in s:
    add = ('<a href="c91.html">سخان مياه فوري: 9 ولا 11 ولا 13.5 كيلو وات؟</a>'
           '<a href="c92.html">سماعة أذن بعزل ضوضاء: هواوي FreeBuds 7i ولا أنكر Liberty 4 Pro؟</a>')
    s = s.replace(anchor, add + anchor, 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('comps.html updated')
else:
    print('comps.html skip')

IDX = [
    ('سخان مياه فوري: 9 ولا 11 ولا 13.5 كيلو وات؟', 'c91.html',
     'سخان مياه فوري كهربائي بدون خزان فريش 9 11 13.5 كيلو وات قدرة ضمان سعر'),
    ('سماعة أذن بعزل ضوضاء: هواوي FreeBuds 7i ولا أنكر Liberty 4 Pro؟', 'c92.html',
     'سماعة أذن لاسلكية عزل ضوضاء ANC هواوي فري بودز 7i أنكر ساوندكور ليبرتي 4 برو بطارية IP54 IPX5 بلوتوث'),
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
