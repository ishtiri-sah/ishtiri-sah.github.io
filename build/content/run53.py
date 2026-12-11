# -*- coding: utf-8 -*-
"""Render batch-53 pages (p76-p79), wire hub cards and the search index.
sitemap-build.py stays the last build step."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen import page
import content_p76_79 as M

import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
PAGES = [(M.P76, M.p76_body()), (M.P77, M.p77_body()), (M.P78, M.p78_body()), (M.P79, M.p79_body())]

def nw(b):
    out = []
    for part in re.split(r'(<[^>]*>)', b):
        if part.startswith('<'):
            out.append(part)
        else:
            t = re.sub(r'(\d+ (?:واط|فولت|أمبير|جيجابت|ميجابت|هرتز|بوصة|سم|لتر|كجم|ساعة|ساعات|ملّيمتر))',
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
    ('phones.html', ('دليل', 'p76.html', 'إزاي تشتري موبايل مستعمل من غير ما تتضحك عليك', 'فحص الجهاز قبل الدفع.')),
    ('cat-accessories.html', ('دليل', 'p77.html', 'إزاي تحمي موبايلك: جراب وحماية شاشة', 'اللي بيحمي فعلا.')),
    ('cat-home.html', ('دليل', 'p78.html', 'إزاي تختار فلتر مياه للبيت', 'المراحل والضغط والصيانة.')),
    ('cat-home.html', ('دليل', 'p79.html', 'إزاي تختار يو بي إس أو أنفرتر', 'القدرة والبطارية والتحويل.')),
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
    ('إزاي تشتري موبايل مستعمل من غير ما تتضحك عليك', 'p76.html',
     'موبايل مستعمل فحص IMEI بطارية شاشة كاميرا مستعمل مصر شراء مستعمل ضمان فاتورة'),
    ('إزاي تحمي موبايلك: جراب وحماية شاشة', 'p77.html',
     'جراب حماية شاشة زجاج مقسى فيلم TPU سيليكون حواف بارزة كاميرا شحن لاسلكي'),
    ('إزاي تختار فلتر مياه للبيت', 'p78.html',
     'فلتر مياه تناضح عكسي RO مراحل شمعات ضغط TDS صيانة مياه الشرب مصر'),
    ('إزاي تختار يو بي إس أو أنفرتر', 'p79.html',
     'يو بي إس أنفرتر بطارية موجة جيبية نقية زمن التحويل فولت أمبير واط قاطع كهرباء'),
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
else:
    print('WARN idx not found')
