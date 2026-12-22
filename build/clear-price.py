#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page whose shop link opens another product has no price of its own.

The daily reader followed the page's buy link, landed on a different product's shop page and wrote
that product's price onto this page every morning. The number was never this product's, so it goes:
the page stays live, says the store no longer lists it, and shows the current alternative instead.

    python3 build/clear-price.py --pages prices/storage/ssd/gigabyte-gp-vsd1tb.html [--apply]
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
PLACEHOLDER = 'السعر بيتغير · راجع المتجر'


def main():
    apply = '--apply' in sys.argv
    pages = []
    for i, a in enumerate(sys.argv):
        if a == '--pages' and i + 1 < len(sys.argv):
            pages = [p.strip().lstrip('/') for p in sys.argv[i + 1].split(',') if p.strip()]
    if not pages:
        print('need --pages')
        return 2
    changed = 0
    for rel in pages:
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            print('missing page', rel)
            continue
        t = open(path, encoding='utf-8').read()
        new = t
        # 1. the price itself
        new = re.sub(r'(class="pnum"[^>]*>)\s*[^<]*', lambda m: m.group(1) + PLACEHOLDER, new, count=1)
        # 2. the strikethrough price and its percentage
        new = re.sub(r'<span class="pold">.*?</span>', '', new, count=1, flags=re.S)
        new = re.sub(r'قبل الخصم\s*[\d,]+\s*جنيه</s>\s*·\s*خصم\s*\d+%', '', new, count=1)
        new = re.sub(r'<span class="disc-ar">[^<]*</span>', '', new, count=1)
        # 3. the source line keeps the read date and says the store dropped it
        def src(m):
            line = m.group(0)
            line = re.sub(r'[\d,]+\s*جنيه', '', line)
            line = re.sub(r'(باقي [^·<]{1,20}وقت القراءة|متوفر وقت القراءة)', 'المنتج مش معروض للبيع دلوقتي', line)
            return line
        new = re.sub(r'<p class="psrc">.*?</p>', src, new, count=1, flags=re.S)
        # 4. structured data must not carry a price this page cannot back
        new = re.sub(r',?\s*"price":\s*"[^"]*"', '', new)
        new = re.sub(r',?\s*"priceCurrency":\s*"[^"]*"', '', new)
        # 5. the price history block is a record of a number that was never this product's
        new = re.sub(r'<!--history:start-->.*?<!--history:end-->', '', new, flags=re.S)
        # 6. the meta description quotes the same number, and only it: a page-wide sweep would
        #    eat the alternative block's prices and every card that is not this product
        def meta(m):
            return re.sub(r'[\d,]+\s*جنيه', 'سعر متغيّر', m.group(0))
        new = re.sub(r'<meta name="description" content="[^"]*"', meta, new, count=1)
        new = re.sub(r'<meta property="og:description" content="[^"]*"', meta, new, count=1)
        new = re.sub(r'<meta name="twitter:description" content="[^"]*"', meta, new, count=1)
        if new != t:
            changed += 1
            if apply:
                open(path, 'w', encoding='utf-8').write(new)
    # the reads behind those numbers were reads of another product: the log keeps them out
    if apply and os.path.exists(LOG):
        keep, dropped = [], 0
        for line in open(LOG, encoding='utf-8'):
            try:
                o = json.loads(line)
            except ValueError:
                keep.append(line)
                continue
            if o.get('page') in pages:
                dropped += 1
                continue
            keep.append(line)
        with open(LOG, 'w', encoding='utf-8') as fh:
            fh.writelines(keep)
        print('history rows dropped: %d' % dropped)
    print('pages cleared: %d of %d%s' % (changed, len(pages), '' if apply else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
