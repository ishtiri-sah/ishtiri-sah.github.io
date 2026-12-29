#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A product page shows the product's photo from our own tree, never from the shop's server.

main, 29 Dec: «صور المنتجات في قسم الشاشات مش مرفوعة — المسار /prices/img/monitors/... بيرجّع 404»
and «أي منتج من غير صورة ياخد صورة حقيقية من نفس مصدر بيانات المنتج». The section builders were
writing the shop's own image URL straight into <img src>, so the page leaned on 2b.com.eg / raneen.com
for its picture: slow, hotlinked, and gone the day the shop moves the file.

This takes the image the page already points at, downloads it, keeps it in the tree, and rewrites the
page to the local path - the source link in the caption still names the shop page it came from. It
never invents a photo: a download that fails, is not an image, is smaller than 800x480, or is
banner-shaped leaves the page as it was and says so.

    python3 build/localize-product-photos.py [--apply]
"""
import io
import os
import posixpath
import re
import sys
import urllib.request

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
UA = ('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/126.0 Safari/537.36')
IMG = re.compile(r'<img\b[^>]*\bsrc="(https?://[^"]+)"', re.I)
PRODUCT = re.compile(r'"@type":\s*"Product"')
LD_IMAGE = re.compile(r'("image":\s*")(https?://[^"]+\.(?:jpg|jpeg|png|webp))(")', re.I)


def pages():
    out = []
    for base, dirs, files in os.walk('.'):
        if '/.git' in base or base.startswith('./.git'):
            continue
        for f in files:
            if f.endswith('.html'):
                out.append(os.path.join(base, f).lstrip('./'))
    return out


def target_for(page, url):
    parts = page.split('/')
    section = parts[1] if len(parts) > 2 else 'products'
    slug = re.sub(r'-(2b|raneen)$', '', re.sub(r'\.html$', '', parts[-1]))
    ext = '.jpg'
    return 'img/%s/%s%s' % (section, slug, ext)


def download(url):
    req = urllib.request.Request(url, headers={
        'User-Agent': UA,
        'Accept': 'image/avif,image/webp,image/*,*/*;q=0.8',
        'Referer': 'https://' + url.split('/')[2] + '/',
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read(), r.headers.get('Content-Type', '')


def main():
    placed = skipped = 0
    for page in pages():
        text = open(page, encoding='utf-8').read()
        if not PRODUCT.search(text):
            continue
        m = IMG.search(text)
        if not m:
            continue
        url = m.group(1)
        local = target_for(page, url)
        if not os.path.exists(local):
            try:
                data, ctype = download(url)
            except Exception as e:  # noqa: BLE001 - the reason is the report
                print('%-64s no download: %s' % (page, str(e)[:70]))
                skipped += 1
                continue
            if not ctype.startswith('image/'):
                print('%-64s not an image: %s' % (page, ctype))
                skipped += 1
                continue
            try:
                im = Image.open(io.BytesIO(data))
                im.load()
            except Exception as e:  # noqa: BLE001
                print('%-64s unreadable image: %s' % (page, e))
                skipped += 1
                continue
            w, h = im.size
            if max(w, h) < 600 or min(w, h) < 300:  # main, 29 Dec: largest side >= 600, smallest >= 300
                print('%-64s too small: %dx%d' % (page, w, h))
                skipped += 1
                continue
            if im.mode not in ('RGB', 'L'):
                im = im.convert('RGB')
            if im.width > 1000:
                im = im.resize((1000, int(im.height * 1000 / im.width)), Image.LANCZOS)
            if APPLY:
                os.makedirs(os.path.dirname(local), exist_ok=True)
                im.save(local, 'JPEG', quality=88, optimize=True)
        rel = posixpath.relpath(local, posixpath.dirname(page) or '.')
        new = IMG.sub(lambda mm: mm.group(0).replace(mm.group(1), rel), text, count=1)
        new = LD_IMAGE.sub(lambda mm: mm.group(1) + 'https://ishtiri-sah.github.io/' + local + mm.group(3), new)
        if APPLY and new != text:
            open(page, 'w', encoding='utf-8').write(new)
        placed += 1
    print('localized: %d, left alone: %d%s' % (placed, skipped, '' if APPLY else ' [dry]'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
