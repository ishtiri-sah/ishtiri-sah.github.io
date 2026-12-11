# -*- coding: utf-8 -*-
"""Render batch-55 pages (p84-p87), wire hub cards and the search index."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen import page
import content_p84_87 as M

import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
PAGES = [(M.P84, M.p84_body()), (M.P85, M.p85_body()), (M.P86, M.p86_body()), (M.P87, M.p87_body())]

UNIT = (r'(\d+ (?:واط|فولت|أمبير|جيجابت|ميجابت|جيجابايت|ميجابايت|تيرابايت|هرتز|بوصة|سم|لتر|كجم|ساعة|ساعات|ديسيبل|متر|إطار))')

def nw(b):
    out = []
    for part in re.split(r'(<[^>]*>)', b):
        if part.startswith('<'):
            out.append(part)
        else:
            out.append(re.sub(UNIT, r'<span style="white-space:nowrap">\1</span>', part))
    return ''.join(out)

for meta, body in PAGES:
    html = page(meta, nw(body)).replace('9 ديسمبر 2026', '10 ديسمبر 2026')
    open(os.path.join(ROOT, meta['slug']), 'w', encoding='utf-8').write(html)
    print('wrote', meta['slug'])

def card(lab, slug, title, blurb):
    return ('<article class="card"><div class="b"><span class="lab">%s</span>'
            '<h3><a href="%s">%s</a></h3><p>%s</p>'
            '<div class="tier">دليل اختيار، والأسعار من صفحة المنتج.</div>'
            '</div></article>' % (lab, slug, title, blurb))

HUBS = [
    ('cat-storage.html', ('دليل', 'p84.html', 'إزاي تختار كارت ذاكرة microSD', 'السرعة والسعة والمتانة.')),
    ('cat-computer.html', ('دليل', 'p85.html', 'إزاي تختار محول USB-C', 'المنافذ والفيديو والشحن.')),
    ('cat-computer.html', ('دليل', 'p86.html', 'إزاي تختار كاميرا ويب', 'الدقة والصورة والميكروفون.')),
    ('phones.html', ('دليل', 'p87.html', 'نقل بياناتك لموبايل جديد', 'من غير ما تخسر صورة.')),
]
for hub, c in HUBS:
    p = os.path.join(ROOT, hub)
    s = open(p, encoding='utf-8').read()
    if 'href="%s"' % c[1] in s:
        print('already in', hub, c[1]); continue
    s = s.replace('<div class="grid">', '<div class="grid">' + card(*c), 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('card ->', hub, c[1])

IDX = [
    ('إزاي تختار كارت ذاكرة microSD', 'p84.html', 'كارت ذاكرة microSD سعة سرعة V30 A2 U3 C10 مزيف فورمات exFAT كاميرا'),
    ('إزاي تختار محول USB-C', 'p85.html', 'محول USB-C هب HDMI DisplayPort Alt Mode شحن واط USB 3 سرعة HDCP'),
    ('إزاي تختار كاميرا ويب', 'p86.html', 'كاميرا ويب 1080p 4K إطار زاوية تركيز ميكروفون UVC إضاءة اجتماعات'),
    ('نقل بياناتك لموبايل جديد', 'p87.html', 'نقل بيانات موبايل جديد نسخة احتياطية واتساب صور آيفون أندرويد Quick Start'),
]
p = os.path.join(ROOT, 'index.html')
s = open(p, encoding='utf-8').read()
m = re.search(r'var idx=(\[.*?\]);', s, re.S)
if m:
    idx = json.loads(m.group(1)); have = {e['u'] for e in idx}; added = 0
    for t, u, k in IDX:
        if u not in have:
            idx.append({'t': t, 'u': u, 'k': k}); added += 1
    s = s[:m.start(1)] + json.dumps(idx, ensure_ascii=False) + s[m.end(1):]
    open(p, 'w', encoding='utf-8').write(s)
    print('idx added', added, 'total', len(idx))
