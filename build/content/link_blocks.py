# -*- coding: utf-8 -*-
"""Re-applies the price-page link blocks (batch: 11 Dec inbound links).

Run from /tmp/site after any regeneration of p11/p24/p25/p36/p38/p65/c55/c58:
    python3 /tmp/site-internal/build/link_blocks.py
It is idempotent: a page that already carries its block is skipped.
Then run python3 /tmp/site-internal/build/sitemap-build.py as the last build step.
"""
import re, glob, os

import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
os.chdir(ROOT)


def label(p):
    s = open(p, encoding='utf-8').read()
    h1 = re.sub('<[^>]+>', '', re.search(r'<h1>(.*?)</h1>', s, re.S).group(1)).strip()
    return h1.replace('سعر ', '', 1).replace(' في مصر', '')


tvs = [p for p in sorted(glob.glob('prices/appliances/tvs/*.html')) if not p.endswith('index.html')]
wash = [p for p in sorted(glob.glob('prices/appliances/washers/*.html')) if not p.endswith('index.html')]
fridge = [p for p in sorted(glob.glob('prices/appliances/refrigerators/*.html')) if not p.endswith('index.html')]
mob = [p for p in sorted(glob.glob('prices/mobiles/*.html')) if not p.endswith('index.html')]
buckets = ['prices/under-15k.html', 'prices/20-30k.html', 'prices/5g.html', 'prices/120hz.html',
           'prices/camera.html', 'prices/light.html', 'prices/updates.html']


def block(title, items):
    lis = ''.join('<li><a href="%s">%s</a></li>' % (p, label(p)) for p in items)
    return ('<div class="sec-h"><h2>%s</h2></div>'
            '<p>كل سعر هنا مقروء من متجر سامسونج مصر بتاريخه، والسعر بيتغيّر من غير إشعار.</p>'
            '<ul>%s</ul>' % (title, lis))


TARGETS = [
    ('p25.html', 'أسعار تلفزيونات سامسونج', tvs),
    ('p65.html', 'أسعار تلفزيونات سامسونج', tvs),
    ('p24.html', 'أسعار غسالات سامسونج', wash),
    ('c58.html', 'أسعار غسالات سامسونج', wash),
    ('p36.html', 'أسعار ثلاجات سامسونج', fridge),
    ('c55.html', 'أسعار ثلاجات سامسونج', fridge),
    ('p11.html', 'أسعار موبايلات سامسونج', mob + buckets),
    ('p38.html', 'أسعار موبايلات سامسونج', mob + buckets),
    ('phones.html', 'أسعار موبايلات سامسونج', mob + buckets),
]

for f, title, items in TARGETS:
    s = open(f, encoding='utf-8').read()
    if title + '</h2>' in s:
        print('skip', f)
        continue
    blk = block(title, items)
    idx = None
    for pat in ['<p class="seealso">', '<div class="author">', '</article></div><div class="related">']:
        m = re.search(re.escape(pat), s)
        if m:
            idx = m.start()
            break
    if idx is None:
        m = re.search(r'<div class="sec-h"><h2>', s)
        if m:
            idx = m.start()
    if idx is None:
        print('NO ANCHOR', f)
        continue
    open(f, 'w', encoding='utf-8').write(s[:idx] + blk + s[idx:])
    print('inserted', f, 'links', blk.count('<li>'))
