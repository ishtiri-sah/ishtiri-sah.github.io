#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every comparison article links to real products from the section it belongs to.

main, 28 Dec: «١٢٤٤ صفحة منتج مفيش ولا لينك عليها من أي مقال c*.html». The measurement says
the article's own models mostly have no product page at all (19 of 144), so the link has to
come from the section: the article lives in a section, and that section's products are the
models a reader of it would look at next.

An article's section is the deepest prices/**/index.html that links it. The block is rebuilt
from the section's own pages between markers, so it is idempotent and never invents a model.

    python3 build/link-articles-to-products.py [--apply]
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
OPEN, CLOSE = '<!--relprod-->', '<!--/relprod-->'
PICK = 6

TITLE = re.compile(r'<title>(.*?)</title>', re.S)
H1 = re.compile(r'<h1[^>]*>(.*?)</h1>', re.S)
PRICE = re.compile(r'<p class="pnum">\s*([\d,٠-٩]+)\s*جنيه')
UNAVAIL = re.compile(r'غير متوفر حاليًا|مش متاح')


def text(s):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', s)).strip()


def product_name(path, t):
    m = H1.search(t) or TITLE.search(t)
    n = text(m.group(1)) if m else os.path.basename(path)
    n = re.sub(r'^سعر\s+', '', n)
    n = re.sub(r'\s+في مصر\s*(\|.*)?$', '', n)
    return n.strip()


# the article's category, from the icon comps.html gives it, to the section that holds those
# products. Only the pairs where the section really is that thing are listed; an article whose
# icon is not here gets no block rather than a block of the wrong products.
ICON_SECTION = {
    'phone': ['prices/mobiles'], 'blender': ['prices/blenders'],
    'fridge': ['prices/appliances/refrigerators'], 'monitor': ['prices/monitors'],
    'tv': ['prices/appliances/tvs'], 'router': ['prices/routers'],
    'laptop': ['prices/laptops'], 'printer': ['prices/printers'],
    'fan': ['prices/fans'], 'microwave': ['prices/microwaves'],
    'washer': ['prices/appliances/washers'], 'iron': ['prices/irons'],
    'charger': ['prices/chargers'], 'powerbank': ['prices/chargers'],
    'headset': ['prices/audio'], 'speaker': ['prices/audio'],
    'watch': ['prices/watches/men', 'prices/watches/smart', 'prices/watches/women'],
    'heater': ['prices/appliances/heaters/electric-15l', 'prices/appliances/heaters/electric-30l',
               'prices/appliances/heaters/electric-50l', 'prices/appliances/heaters/gas-10l',
               'prices/appliances/heaters/instant'],
}

# section -> product pages, and article -> its deepest section
section_products = {}
for idx in glob.glob('prices/**/index.html', recursive=True):
    folder = os.path.dirname(idx)
    section_products.setdefault(folder, [])
for p in glob.glob('prices/**/*.html', recursive=True):
    if p.endswith('index.html'):
        continue
    section_products.setdefault(os.path.dirname(p), []).append(p)

articles = sorted(glob.glob('c*.html'))
article_section = {}
if os.path.exists('comps.html'):
    t = open('comps.html', encoding='utf-8').read()
    for icon, page in re.findall(r'src="img/guide/([a-z0-9-]+)\.svg"[^>]*>.*?href="(c\d+\.html)"', t, re.S):
        if icon in ICON_SECTION:
            article_section[page] = ICON_SECTION[icon]

written = 0
for c in articles:
    secs = article_section.get(c)
    if not secs:
        continue
    if isinstance(secs, str):
        secs = [secs]
    sec = None
    for cand in secs:
        if section_products.get(cand):
            sec = cand
            break
    if not sec:
        continue
    t = open(c, encoding='utf-8').read()
    picks = []
    for p in sorted(section_products[sec]):
        pt = open(p, encoding='utf-8').read()
        if UNAVAIL.search(pt[:4000]):
            continue
        pr = PRICE.search(pt)
        name = product_name(p, pt)
        if not name or len(name) < 6:
            continue
        picks.append((p, name, pr.group(1) if pr else ''))
        if len(picks) >= PICK:
            break
    if not picks:
        continue
    # the model name is the anchor and there is no number: a price in a block has to carry the
    # date it was read, and a list of six is not the place for six stamps
    items = ''.join('<li><a href="/%s">%s</a></li>' % (p, n) for p, n, pr in picks)
    block = ('%s<div class="wrap" id="relprod"><div class="sec-h"><h2>موديلات في نفس القسم</h2></div>'
             '<ul>%s</ul></div>%s' % (OPEN, items, CLOSE))
    if OPEN in t:
        new = re.sub(re.escape(OPEN) + r'.*?' + re.escape(CLOSE), block, t, flags=re.S)
    else:
        i = t.rfind('</article>')
        if i < 0:
            continue
        new = t[:i] + block + t[i:]
    if new != t:
        written += 1
        print('%s -> %s (%d models)' % (c, sec, len(picks)))
        if APPLY:
            open(c, 'w', encoding='utf-8').write(new)
print('%s: %d article(s)' % ('applied' if APPLY else 'dry run', written))
