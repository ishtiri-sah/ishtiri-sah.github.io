#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A card must never show one specific product's photo unless its title names that product.

Any card whose photo file name carries a model token (A17, NA332, ZYG10113WL) that the card
title does not mention is showing a product the reader cannot connect to the card. Those cards
get their own category tile instead. Idempotent.

    python3 build/specific-photo-to-tile.py [--apply]
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
CARD = re.compile(r'<article class="(?:card|mcard)"[^>]*>(.*?)</article>', re.S)
TOKEN = re.compile(r'[A-Za-z]{2,6}[-_ ]?\d{2,}[A-Za-z0-9-]*')
GLYPHS = [
    (('مكنسة', 'مكنسات'), 'vacuum'), (('مكواة شعر',), 'straightener'),
    (('مكواة', 'مكاوي'), 'iron'), (('تكييف',), 'ac'),
    (('سخان', 'سخانات', 'دفاية', 'دفايات'), 'heater'), (('بطانية',), 'blanket'),
    (('منقي هواء',), 'air-purifier'), (('ماوس',), 'mouse'), (('فلاش', 'فلاشات'), 'memory'),
    (('توستر',), 'toaster'), (('يو بي إس', 'أنفرتر'), 'ups'), (('تلفزيون',), 'tv'),
    (('ثلاجة', 'ديب فريزر'), 'fridge'), (('قلاية', 'قلايات'), 'airfryer'),
    (('بوتاجاز',), 'microwave'), (('غسالة',), 'washer'),
    (('راوتر', 'واي فاي', 'mesh'), 'router'), (('طابعة',), 'laptop'),
    (('لابتوب',), 'laptop'), (('سماعات', 'سماعة'), 'speaker'),
    (('شاشة', 'مونيتور'), 'laptop'), (('موبايل', 'جالكسي', 'سامسونج', 'ريلمي', 'تكنو'), 'phone'),
]
TINTS = ['#eef5f1', '#fdf3e6', '#eef1f8', '#f6eef3', '#f0f5ea', '#fdf0ef']
TPL = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 500" width="800" height="500" '
       'role="img" aria-label="{lab}"><rect width="800" height="500" fill="{t}"/>'
       '<circle cx="400" cy="250" r="205" fill="#fff"/>'
       '<circle cx="400" cy="250" r="205" fill="none" stroke="#e4e0d6" stroke-width="3"/>'
       '<g transform="translate(400 250) scale(1.95) translate(-100 -100)" fill="none" '
       'stroke="#16202b" stroke-width="6" stroke-linecap="round" stroke-linejoin="round">{g}</g></svg>')


def glyph_body(name):
    p = os.path.join(ROOT, 'img', 'guide', name + '.svg')
    if not os.path.exists(p):
        return ''
    s = open(p, encoding='utf-8').read()
    m = re.search(r'<g transform="translate\(400 250\).*?>(.*)</g></svg>', s, re.S)
    return m.group(1) if m else ''


def glyph_for(title):
    for keys, name in GLYPHS:
        if any(k in title for k in keys):
            return name
    return 'phone'


def main():
    changed = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '*.html'))) + \
            sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        if os.path.basename(path) == '404.html':
            continue
        h = open(path, encoding='utf-8').read()
        page = os.path.basename(path)
        edits = []
        for m in CARD.finditer(h):
            body = m.group(1)
            img = re.search(r'<img[^>]*src="([^"]+)"', body)
            if not img or '/tile-' in img.group(1):
                continue
            t = re.search(r'<h3[^>]*>(.*?)</h3>', body, re.S)
            title = re.sub(r'<[^>]+>', '', t.group(1)) if t else ''
            tokens = TOKEN.findall(os.path.basename(img.group(1)))
            flat = re.sub(r'[-_ ]', '', title).lower()
            if not any(re.sub(r'[-_ ]', '', x).lower() not in flat for x in tokens):
                continue
            g = glyph_for(title)
            fn = 'img/card/tile-%s-%s.svg' % (g, re.sub(r'\W+', '', page))
            open(os.path.join(ROOT, fn), 'w', encoding='utf-8').write(
                TPL.format(lab=g, t=TINTS[len(edits) % len(TINTS)], g=glyph_body(g)))
            cls = 'mthumb' if 'mcard' in h[m.start():m.start() + 30] else 'ccard'
            new = re.sub(r'<img[^>]*src="[^"]+"[^>]*>',
                         '<img class="%s" src="%s" alt="" width="800" height="500" '
                         'loading="lazy" decoding="async">' % (cls, fn), body, count=1)
            edits.append((m.start(1), m.end(1), new))
            changed += 1
        if edits and APPLY:
            for s, e, new in reversed(edits):
                h = h[:s] + new + h[e:]
            open(path, 'w', encoding='utf-8').write(h)
    print('%d cards moved from a specific product photo to a category tile%s'
          % (changed, '' if APPLY else ' (dry run)'))


if __name__ == '__main__':
    main()
