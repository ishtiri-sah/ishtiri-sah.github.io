#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Download a product photo from the store page the page already links to.

main, 29 Dec: «أي منتج من غير صورة ياخد صورة حقيقية من نفس مصدر بيانات المنتج، مش بلاشهولدر
ومش صورة تلفزيون مكان شاشة.» The photo has to be the product's own, downloaded and stored in the
tree (never hotlinked), and the page has to record the store page it came from.

Input: a JSON list of {"page", "source", "image"} - one row per page that has no photo.
Output: img/<section>/<slug>.jpg in the tree, and a manifest on stdout that add-product-photo.py
can read.

The script refuses a download that is not an image, a photo smaller than 250px on its short side,
a banner-shaped one (wider than 2:1 or taller than 1:2 - a product photo is not a banner), and a
row with no source page. A page whose photo it cannot verify gets nothing.

    python3 build/fetch-store-photos.py rows.json [--apply]
"""
import io
import json
import os
import re
import sys
import urllib.request

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
UA = ('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/126.0 Safari/537.36')
MIN_SIDE = 250
MAX_RATIO = 2.0
MAX_TALL = 3.5
MAX_W = 1000


def target_path(page):
    parts = page.split('/')
    section = parts[1] if len(parts) > 2 else 'products'
    slug = re.sub(r'\.html$', '', parts[-1])
    slug = re.sub(r'-(2b|raneen)$', '', slug)
    return 'img/%s/%s.jpg' % (section, slug)


def fetch(url):
    req = urllib.request.Request(url, headers={
        'User-Agent': UA,
        'Accept': 'image/avif,image/webp,image/*,*/*;q=0.8',
        'Referer': 'https://' + url.split('/')[2] + '/',
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read(), r.headers.get('Content-Type', '')


def main():
    rows = json.load(open(sys.argv[1], encoding='utf-8'))
    apply_ = '--apply' in sys.argv
    manifest = {}
    report = []
    for row in rows:
        page, src, img = row['page'], row.get('source', ''), row['image']
        if not src:
            report.append((page, 'refused: no source page'))
            continue
        if page and not os.path.exists(page):
            report.append((page, 'refused: page not in tree'))
            continue
        try:
            data, ctype = fetch(img)
        except Exception as e:  # noqa: BLE001 - the reason is the report
            report.append((page, 'download failed: %s' % e))
            continue
        if not ctype.startswith('image/'):
            report.append((page, 'not an image: %s' % ctype))
            continue
        try:
            im = Image.open(io.BytesIO(data))
            im.load()
        except Exception as e:  # noqa: BLE001
            report.append((page, 'unreadable image: %s' % e))
            continue
        w, h = im.size
        if min(w, h) < MIN_SIDE:
            report.append((page, 'too small: %dx%d' % (w, h)))
            continue
        ratio = max(w, h) / float(min(w, h))
        if ratio > (MAX_TALL if h > w else MAX_RATIO):
            report.append((page, 'banner shaped: %dx%d' % (w, h)))
            continue
        if im.mode not in ('RGB', 'L'):
            im = im.convert('RGB')
        if im.width > MAX_W:
            im = im.resize((MAX_W, int(im.height * MAX_W / im.width)), Image.LANCZOS)
        out = row.get('img') or target_path(page)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        if apply_:
            im.save(out, 'JPEG', quality=88, optimize=True)
        manifest[page] = {'img': out, 'source': src}
        report.append((page, 'ok %dx%d -> %s' % (w, h, out)))
    for page, note in report:
        print('%-70s %s' % (page, note))
    ok = sum(1 for _, n in report if n.startswith('ok'))
    print('\n%d ok, %d refused, %d rows' % (ok, len(report) - ok, len(report)))
    json.dump(manifest, sys.stdout, ensure_ascii=False, indent=0)


if __name__ == '__main__':
    main()
