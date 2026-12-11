# -*- coding: utf-8 -*-
"""Render batch-52 pages (p72, p73, p74, p75) and wire them into their hubs and the search index.
The sitemap is NOT written here: run sitemap-build.py as the last build step."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen import page
import content_p72_73 as A
import content_p74_75 as B

import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
PAGES = [
    (A.P72, A.p72_body()),
    (A.P73, A.p73_body()),
    (B.P74, B.p74_body()),
    (B.P75, B.p75_body()),
]

def nw(b):
    out = []
    for part in re.split(r'(<[^>]*>)', b):
        if part.startswith('<'):
            out.append(part)
        else:
            t = re.sub(r'(\d+ (?:واط|فولت|أمبير|جيجابت|ميجابت|هرتز|بوصة|سم|لتر|كجم|ساعة|ساعات))',
                       r'<span style="white-space:nowrap">\1</span>', part)
            out.append(t)
    return ''.join(out)

for meta, body in PAGES:
    open(os.path.join(ROOT, meta['slug']), 'w', encoding='utf-8').write(page(meta, nw(body)))
    print('wrote', meta['slug'])


def card_html(lab, slug, title, blurb):
    return ('<article class="card"><div class="b"><span class="lab">%s</span>'
            '<h3><a href="%s">%s</a></h3><p>%s</p>'
            '<div class="tier">دليل اختيار، والأسعار من صفحة المنتج.</div>'
            '</div></article>' % (lab, slug, title, blurb))

HUBS = {
    'cat-accessories.html': [
        ('دليل', 'p72.html', 'إزاي تختار شاحن سريع للموبايل', 'الواط والبروتوكول والكابل.'),
        ('دليل', 'p73.html', 'إزاي تختار كابل USB-C', 'الشحن والبيانات والصورة.'),
    ],
    'cat-audio.html': [
        ('دليل', 'p74.html', 'إزاي تختار سبيكر بلوتوث', 'الصوت والمقاومة للماء والبطارية.'),
    ],
    'cat-home.html': [
        ('دليل', 'p75.html', 'إزاي تختار تلفزيون 32 بوصة', 'الدقة والمسافة والمنافذ.'),
    ],
}
for hub, cards in HUBS.items():
    p = os.path.join(ROOT, hub)
    s = open(p, encoding='utf-8').read()
    add = ''.join(card_html(*c) for c in cards if 'href="%s"' % c[1] not in s)
    if add:
        s = s.replace('<div class="grid">', '<div class="grid">' + add, 1)
        open(p, 'w', encoding='utf-8').write(s)
        print('cards ->', hub, len(add))

IDX = [
    ('إزاي تختار شاحن سريع للموبايل', 'p72.html',
     'شاحن سريع واط فولت أمبير USB PD PPS كابل شحن سريع بروتوكول شاحن متعدد المنافذ شاحن عربية'),
    ('إزاي تختار كابل USB-C', 'p73.html',
     'كابل USB-C شحن 60 واط 100 واط بيانات جيجابت DisplayPort شريحة تعريف طول متانة'),
    ('إزاي تختار سبيكر بلوتوث', 'p74.html',
     'سبيكر بلوتوث صوت سواقة واط بطارية مقاومة ماء IPX4 IPX7 مايك سفر شلة'),
    ('إزاي تختار تلفزيون 32 بوصة', 'p75.html',
     'تلفزيون 32 بوصة Full HD HD Ready دقة مسافة هرتز منافذ HDMI سمارت أوضة'),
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
            idx.append({'t': t, 'u': u, 'k': k}); added += 1
    s = s[:m.start(1)] + json.dumps(idx, ensure_ascii=False) + s[m.end(1):]
    open(p, 'w', encoding='utf-8').write(s)
    print('idx added', added, 'total', len(idx))
else:
    print('WARN: idx not found')
