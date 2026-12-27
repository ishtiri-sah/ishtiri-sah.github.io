#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Give every card that has no media a category tile, so no row ever renders half-empty.

A card that names two or more models must not show one model's photo. Until a real photo of the
right thing exists, the card gets its own tile: the site's category glyph on a tinted background,
one generated file per card so two cards never share an image. Idempotent.

    python3 build/fill-empty-cards.py [--apply]
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv

GLYPHS = [
    (('مكنسة روبوت', 'مكنسة', 'مكنسات'), 'vacuum'),
    (('مكواة شعر',), 'straightener'),
    (('مكواة بخار', 'مكاوي بخار', 'مكواة'), 'iron'),
    (('تكييف',), 'ac'),
    (('سخان', 'سخانات', 'دفايات', 'مدفأ'), 'heater'),
    (('بطانية',), 'blanket'),
    (('منقي هواء',), 'air-purifier'),
    (('ماوس', 'ماوسات'), 'mouse'),
    (('فلاش', 'فلاشات'), 'memory'),
    (('توستر',), 'toaster'),
    (('يو بي إس', 'أنفرتر', 'انفرتر'), 'ups'),
    (('تلفزيون', 'شاشة'), 'tv'),
    (('ثلاجة', 'ديب فريزر'), 'fridge'),
    (('موبايل', 'جالكسي', 'سامسونج', 'هونر', 'أوبو', 'ريلمي', 'S25', 'S26', 'A17', 'A56'), 'phone'),
    (('راوتر', 'واي فاي', 'mesh'), 'router'),
]
TINTS = ['#eef5f1', '#fdf3e6', '#eef1f8', '#f6eef3', '#f0f5ea', '#fdf0ef']
TEMPLATE = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 500" width="800" height="500" '
            'role="img" aria-label="{lab}"><rect width="800" height="500" fill="{tint}"/>'
            '<circle cx="400" cy="250" r="205" fill="#ffffff"/>'
            '<circle cx="400" cy="250" r="205" fill="none" stroke="#e4e0d6" stroke-width="3"/>'
            '<g transform="translate(400 250) scale(1.95) translate(-100 -100)">{glyph}</g></svg>')


def glyph_for(title):
    for keys, name in GLYPHS:
        if any(k in title for k in keys):
            return name
    return None


def glyph_body(name):
    p = os.path.join(ROOT, 'img', 'guide', name + '.svg')
    s = open(p, encoding='utf-8').read()
    m = re.search(r'<g transform="translate\(400 250\).*?>(.*)</g></svg>', s, re.S)
    return m.group(1) if m else ''


def main():
    added = 0
    per_page = {}
    for path in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
        h = open(path, encoding='utf-8').read()
        page = os.path.basename(path)
        out = []
        last = 0
        changed = False
        for m in re.finditer(r'<article class="card">(.*?)</article>', h, re.S):
            body = m.group(1)
            if '<img' in body:
                continue
            t = re.search(r'<h3[^>]*>(.*?)</h3>', body, re.S)
            title = re.sub(r'<[^>]+>', '', t.group(1)) if t else ''
            name = glyph_for(title)
            if not name:
                continue
            n = per_page.get(page, 0)
            per_page[page] = n + 1
            slug = re.sub(r'[^a-z0-9]+', '-', name) + '-' + str(n + 1)
            fn = f'img/card/tile-{slug}.svg'
            open(os.path.join(ROOT, fn), 'w', encoding='utf-8').write(
                TEMPLATE.format(lab=name, tint=TINTS[n % len(TINTS)], glyph=glyph_body(name)))
            img = (f'<img class="ccard" src="{fn}" alt="" width="800" height="500" '
                   f'loading="lazy" decoding="async">')
            out.append((m.start(1) - 0, img))
            changed = True
            added += 1
        if changed and APPLY:
            for pos, img in reversed(out):
                h = h[:pos] + img + h[pos:]
            open(path, 'w', encoding='utf-8').write(h)
    print(f'{added} cards given a category tile' + ('' if APPLY else ' (dry run)'))


if __name__ == '__main__':
    main()
