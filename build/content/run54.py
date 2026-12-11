# -*- coding: utf-8 -*-
"""Render batch-54 pages (p80-p83), wire hub cards and the search index."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen import page
import content_p80_83 as M

import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
PAGES = [(M.P80, M.p80_body()), (M.P81, M.p81_body()), (M.P82, M.p82_body()), (M.P83, M.p83_body())]

def nw(b):
    out = []
    for part in re.split(r'(<[^>]*>)', b):
        if part.startswith('<'):
            out.append(part)
        else:
            t = re.sub(r'(\d+ (?:واط|فولت|أمبير|جيجابت|ميجابت|هرتز|بوصة|سم|لتر|كجم|ساعة|ساعات|ديسيبل|متر))',
                       r'<span style="white-space:nowrap">\1</span>', part)
            out.append(t)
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
    ('cat-accessories.html', ('دليل', 'p80.html', 'إزاي تختار شاحن لاسلكي', 'السرعة والحرارة والتوافق.')),
    ('phones.html', ('دليل', 'p81.html', 'إمتى تغيّر بطارية الموبايل', 'الأرقام والمحل والبديل.')),
    ('cat-kitchen.html', ('دليل', 'p82.html', 'أواني الطهي وحلة الضغط', 'الخامة والقاعدة والمقاس.')),
    ('cat-kitchen.html', ('دليل', 'p83.html', 'إزاي تختار شفاط مطبخ', 'القدرة والضجيج والتركيب.')),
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
    ('إزاي تختار شاحن لاسلكي', 'p80.html', 'شاحن لاسلكي Qi مغناطيس حرارة محاذاة شحن 15 واط جراب ستاند'),
    ('إمتى تغيّر بطارية الموبايل', 'p81.html', 'بطارية موبايل صحة البطارية دورة شحن بطارية أصلية بديل مركز خدمة صيانة'),
    ('أواني الطهي وحلة الضغط', 'p82.html', 'حلة ضغط أواني ستانلس جرانيت تفلون قاعدة اندكشن صمام أمان مقاس'),
    ('إزاي تختار شفاط مطبخ', 'p83.html', 'شفاط مطبخ قدرة متر مكعب ديسيبل فلتر كربون تركيب ماسورة'),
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
