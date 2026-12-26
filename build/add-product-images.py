#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A card carries the photo of the product it names, from the store the link points to.

main, 26 Dec: «الصور مش خطوة في طريق السكيما — الصور هي الشغل». The rule set: same store as the
link, downloaded not hotlinked, /assets/img/products/, 400x400 on white, webp under 40 KB, and the
alt carries the real product name.

A card is matched by the model token in its <h3>, so a photo can never land on a different product.
A product with no verified photo gets nothing: a wrong photo is worse than an empty space.

    python3 build/add-product-images.py [--apply]
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
DATA = os.path.join(ROOT, 'build', 'data', 'product-images.json')
CARD = re.compile(r'<section class="model">.*?</section>', re.S)
H3 = re.compile(r'<h3>(.*?)</h3>', re.S)
FIG = re.compile(r'<figure class="pimg".*?</figure>', re.S)
STYLE = ('style="width:190px;height:190px;object-fit:contain;background:#fff;'
         'border:1px solid #ececec;border-radius:12px"')


def figure(entry):
    return ('<figure class="pimg" style="margin:12px 0 4px;text-align:center">'
            '<img src="%s" alt="%s" width="400" height="400" loading="lazy" %s></figure>'
            % (entry['src'], entry['alt'], STYLE))


def main():
    data = json.load(open(DATA, encoding='utf-8'))
    added = 0
    for page, entries in data.items():
        path = os.path.join(ROOT, page)
        if not os.path.exists(path):
            print('missing page: %s' % page)
            continue
        text = open(path, encoding='utf-8').read()

        def one(m):
            nonlocal added
            card = m.group(0)
            h3 = H3.search(card)
            if not h3:
                return card
            name = re.sub(r'<[^>]+>', ' ', h3.group(1))
            name = re.sub(r'\s+', ' ', name)
            for e in entries:
                if e['model'] not in name:
                    continue
                if not os.path.exists(os.path.join(ROOT, e['src'].lstrip('/'))):
                    print('missing image: %s' % e['src'])
                    return card
                fresh = FIG.sub('', card)                    # replace, never add
                # two card shapes: the buying pages open with a pick line, the model pages with a
                # spec strip. The photo goes above whichever one the card actually has.
                anchor = '<p class="pick">' if '<p class="pick">' in fresh else '<div class="specstrip">'
                fresh = fresh.replace(anchor, figure(e) + anchor, 1)
                if fresh != card:
                    added += 1
                return fresh
            return card

        out = CARD.sub(one, text)
        if out != text:
            print('%s: photo(s) placed' % page)
            if APPLY:
                open(path, 'w', encoding='utf-8').write(out)
    print('product photos: %d card(s) written%s' % (added, '' if APPLY else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
