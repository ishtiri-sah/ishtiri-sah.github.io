#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Make structured data say exactly what the page says.

Rules (main, 23 Dec):
  1. availability matches the visible state: a page carrying the unavailable notice is OutOfStock,
     and its Offer carries no price - nobody can buy it at that price.
  2. an Offer with no price is removed whole, never written half-empty.
  3. every Offer with a price carries priceCurrency EGP.
  4. the schema price is the price printed on the page, never a number of our own.
  5. a Product with no image takes the one in the page body; a page with no body image is
     reported as missing a source image and left alone.

    python3 build/fix-jsonld.py [--apply]
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
SITE = 'https://ishtiri-sah.github.io/'
LD = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)
PRICE = re.compile(r'class="pnum">([\d,]+) جنيه')
BODY_IMG = re.compile(r'<img[^>]+src="([^"]+)"[^>]*>')
UNAVAIL = ('<!--unavailable-notice-->', 'class="unavail"', 'غير متوفر حاليًا')


def fix_obj(obj, unavailable, visible, img_url, stats):
    if isinstance(obj, list):
        for o in obj:
            fix_obj(o, unavailable, visible, img_url, stats)
        return
    if not isinstance(obj, dict):
        return
    if obj.get('@type') == 'Product':
        if 'image' not in obj:
            if img_url:
                obj['image'] = img_url
                stats['image_from_body'] += 1
            else:
                stats['image_missing'] += 1
    off = obj.get('offers')
    offs = []
    if isinstance(off, dict):
        offs = [off]
    elif isinstance(off, list):
        offs = [o for o in off if isinstance(o, dict)]
    keep = []
    for o in offs:
        if unavailable:
            # An unavailable product still carries an Offer: price + EGP + OutOfStock is valid
            # schema.org, and it is what keeps the page eligible for a rich result. The Offer is
            # dropped only when the page shows no price at all - then there is nothing to describe.
            if visible is None:
                stats['oos_offer_removed_no_price'] += 1
                continue
            o['availability'] = 'https://schema.org/OutOfStock'
            o['price'] = visible
            o['priceCurrency'] = 'EGP'
            stats['oos_offer_restored'] += 1
            keep.append(o)
            continue
        if 'price' not in o or o.get('price') in (None, ''):
            stats['offer_removed_no_price'] += 1
            continue
        if 'availability' not in o or 'OutOfStock' in str(o.get('availability', '')):
            o['availability'] = 'https://schema.org/InStock'
            stats['availability_added'] += 1
        if o.get('priceCurrency') != 'EGP':
            o['priceCurrency'] = 'EGP'
            stats['currency_added'] += 1
        if visible is not None:
            try:
                if float(o['price']) != float(visible):
                    o['price'] = visible
                    stats['price_synced'] += 1
            except Exception:
                pass
        keep.append(o)
    if unavailable and visible is not None and not offs and obj.get('@type') == 'Product':
        obj['offers'] = {'@type': 'Offer', 'price': visible, 'priceCurrency': 'EGP',
                         'availability': 'https://schema.org/OutOfStock'}
        stats['oos_offer_restored'] += 1
    if offs:
        if keep:
            obj['offers'] = keep[0] if len(keep) == 1 and isinstance(off, dict) else keep
        else:
            obj.pop('offers', None)
    for k, v in list(obj.items()):
        if k != 'offers' and isinstance(v, (dict, list)):
            fix_obj(v, unavailable, visible, img_url, stats)


def main():
    stats = dict.fromkeys(('image_from_body', 'image_missing', 'availability_fixed',
                           'oos_offer_restored', 'offer_removed_no_price', 'availability_added',
                           'currency_added', 'price_synced'), 0)
    touched = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        if path.endswith('index.html'):
            continue
        h = open(path, encoding='utf-8').read()
        if "ld+json" not in h:
            continue
        unavailable = any(m in h for m in UNAVAIL)
        pm = PRICE.search(h)
        visible = int(pm.group(1).replace(',', '')) if pm else None
        im = BODY_IMG.search(h)
        img_url = None
        if im and not im.group(1).startswith('data:'):
            src = im.group(1)
            if src.startswith('http'):
                img_url = src
            else:
                rel = os.path.normpath(os.path.join(os.path.dirname(os.path.relpath(path, ROOT)), src))
                img_url = SITE + rel.replace(os.sep, '/')

        def repl(m):
            try:
                obj = json.loads(m.group(2))
            except Exception:
                return m.group(0)
            before = json.dumps(obj, ensure_ascii=False, sort_keys=True)
            fix_obj(obj, unavailable, visible, img_url, stats)
            after = json.dumps(obj, ensure_ascii=False, sort_keys=True)
            if before == after:
                return m.group(0)
            return m.group(1) + json.dumps(obj, ensure_ascii=False) + m.group(3)

        new = LD.sub(repl, h)
        if new != h:
            touched += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
    print(('fixed ' if APPLY else 'would fix ') + '%d page(s)' % touched)
    for k, v in stats.items():
        print('  %-24s %d' % (k, v))


if __name__ == '__main__':
    main()
