#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every product page carries its own photo, from our tree, and the file is really there.

main, 29 Dec: «افحص كل صور المنتجات على الموقع — كل قسم، مش الشاشات بس. أي مسار بيرجّع 404 يتصلح
أو الصورة تتحول لمكان صح» و«أي منتج من غير صورة ياخد صورة حقيقية».

Fails on, in order of how badly it hurts:
  * a product page with no <img> at all - a card with no picture,
  * an <img> whose src is http(s) - the page leans on the shop's server (hotlink),
  * a local src that does not resolve to a file in the tree - the 404 main saw,
  * zero product pages found - a check that compares nothing must not pass.
"""
import os
import posixpath
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
PRODUCT = re.compile(r'"@type":\s*"Product"')
# main, 29 Dec: a page leaves the product count only when it has no price, no offer and no buy
# button. Anything showing a price is a product page and owes the visitor a photo - no page is
# excused by name.
# the price that matters is this page's own product: its offer price, or the price box the page
# shows for its model. A number in a "بدائل" block belongs to another product and does not make
# this page a selling page - main, 29 Dec: no price, no offer, no buy button means not a product page.
OWN_PRICE = re.compile(r'class="(?:pbx|priceline|pnum)"')
OFFER_PRICE = re.compile(r'"offers"\s*:\s*\{[^}]*"price"\s*:\s*"?\d')
IMG = re.compile(r'<img\b[^>]*\bsrc="([^"]+)"', re.I)
# a video thumbnail is not a product photo: the guide pages carry a YouTube frame on purpose,
# and counting it as a hotlinked photo would make this gate cry about the wrong thing
VIDEO_HOSTS = ('i.ytimg.com', 'img.youtube.com')


def main():
    checked = 0
    missing = hot = none = 0
    for base, dirs, files in os.walk('.'):
        if base.startswith('./.git'):
            continue
        for f in files:
            if not f.endswith('.html'):
                continue
            page = os.path.join(base, f).lstrip('./')
            text = open(page, encoding='utf-8').read()
            if not PRODUCT.search(text):
                continue
            if not (OWN_PRICE.search(text) or OFFER_PRICE.search(text)):
                continue
            checked += 1
            srcs = IMG.findall(text)
            if not srcs:
                print('no photo: %s' % page)
                none += 1
                continue
            for u in srcs:
                if any(h in u for h in VIDEO_HOSTS):
                    continue
                if u.startswith(('http://', 'https://')):
                    print('hotlinked photo: %s -> %s' % (page, u[:90]))
                    hot += 1
                    continue
                target = u.lstrip('/') if u.startswith('/') else posixpath.normpath(
                    posixpath.join(posixpath.dirname(page), u))
                if not os.path.exists(target.split('?')[0]):
                    print('missing photo file: %s -> %s' % (page, u))
                    missing += 1
    print('product photos: %d page(s) · %d with no photo · %d hotlinked · %d broken path(s)'
          % (checked, none, hot, missing))
    if checked == 0:
        print('no product page found - refusing to pass on nothing')
        return 1
    return 1 if (none or hot or missing) else 0


if __name__ == '__main__':
    sys.exit(main())
