#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Put a product photo on a page and the same photo in its structured data.

Main, 23 Dec: 123 Product nodes carry offers and no image, because their pages carry no photo.
Google wants `image` on a Product, and a generic picture or a logo is worse than none, so the
photo has to be the product's own - taken from the shop page and recorded with the page it came
from.

Input: build/data/product-photos.json
    {"prices/home/koldair-water-dispenser-2b.html": {
        "img": "img/home/koldair-water-dispenser.jpg",
        "alt": "صورة كولداير مبرد مياه",
        "source": "https://www.raneen.com/ar/.../p/..."}}

The script refuses a page that already has a photo, a file that is not in the tree, and a
manifest entry with no source. Idempotent.

    python3 build/add-product-photo.py [--apply]
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
MANIFEST = 'build/data/product-photos.json'
BASE = 'https://ishtiri-sah.github.io/'
BLOCK = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)
IMG = re.compile(r'<img\b[^>]*\bsrc="[^"]+"')
FIGURE = ('<figure style="margin:18px 0;text-align:center">'
          '<img src="%s" width="1000" height="1000" alt="%s" loading="lazy" '
          'style="max-width:100%%;height:auto;max-height:420px;background:#fff;'
          'border:1px solid #e3e3e3;border-radius:12px;padding:10px"></figure>')


def relative_to(page, path):
    return os.path.relpath(path, os.path.dirname(page)).replace(os.sep, '/')


def add_schema_image(text, url):
    def sub(block):
        try:
            data = json.loads(block.group(2))
        except Exception:
            return block.group(0)
        touched = False
        for node in ([data] if isinstance(data, dict) else data):
            if not isinstance(node, dict) or node.get('@type') != 'Product':
                continue
            if node.get('image'):
                continue
            node['image'] = [url]
            touched = True
        if not touched:
            return block.group(0)
        return block.group(1) + json.dumps(data, ensure_ascii=False) + block.group(3)
    return BLOCK.sub(sub, text)


def main():
    if not os.path.exists(MANIFEST):
        print('no photo manifest yet (%s)' % MANIFEST)
        return 0
    manifest = json.load(open(MANIFEST, encoding='utf-8'))
    done = refused = have = 0
    for page, item in sorted(manifest.items()):
        if page.startswith('_'):
            continue  # «_rule» carries the size rule a photo has to meet, not a photo
        if not os.path.exists(page):
            print('missing page: %s' % page); refused += 1; continue
        # main, 31 Dec: a page that was removed and now redirects is not a page — it has nowhere to
        # put a photo, and counting it as "refused" made this gate red over a page that is gone
        if 'http-equiv="refresh"' in open(page, encoding='utf-8', errors='replace').read():
            continue
        img = item.get('img') or ''
        if not img or not os.path.exists(img):
            print('missing image file for %s: %r' % (page, img)); refused += 1; continue
        if not item.get('source'):
            print('no source recorded for %s - a photo must name the page it came from' % page)
            refused += 1; continue
        # the size rule from product-photos.json, checked instead of remembered: a photo has to
        # stay sharp at the 420px it is shown at, and a soft one is worse than an empty space
        try:
            from PIL import Image
            w, h = Image.open(img).size
            if max(w, h) < 600 or min(w, h) < 300:  # main, 29 Dec: largest side >= 600, smallest >= 300
                print('too small for %s: %dx%d (needs a side >= 600 tall and >= 300 wide)' % (page, w, h))
                refused += 1; continue
        except ImportError:
            pass
        text = open(page, encoding='utf-8').read()
        if IMG.search(text):
            print('page already has a photo: %s' % page); have += 1; continue
        figure = FIGURE % (relative_to(page, img), item.get('alt') or '')
        k = text.find('<div class="priceline"')
        if k < 0:
            k = text.find('<div class="pbx"')
        if k < 0:
            # the simple product template: the photo goes straight after the headline
            k = text.find('</h1>')
            k = k + len('</h1>') if k >= 0 else -1
        if k < 0:
            print('no place for a photo: %s' % page); refused += 1; continue
        new = text[:k] + figure + text[k:]
        new = add_schema_image(new, BASE + img)
        if APPLY:
            open(page, 'w', encoding='utf-8').write(new)
        done += 1
    print('photos placed: %d, already had one: %d, refused: %d%s'
          % (done, have, refused, '' if APPLY else ' [dry]'))
    return 1 if refused else 0


if __name__ == '__main__':
    sys.exit(main())
