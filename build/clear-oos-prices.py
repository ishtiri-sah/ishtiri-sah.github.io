#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A product that is not in stock shows no price at all.

Main's rule (22 Dec): an unavailable product carries no price — not a dated one, not an old one.
It keeps its page, its specs and its place in search, and says «غير متوفر حاليًا» where the price
was. This reverses the earlier build step that put out-of-stock prices back.

    python3 build/clear-oos-prices.py [--apply]
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
OOS = ('غير متوفر حاليًا', 'غير متوفر حاليآ', 'مش متوفر حاليًا', 'نفدت الكمية')


def main():
    changed = []
    for p in glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True):
        if p.endswith('index.html'):
            continue
        s = open(p, encoding='utf-8').read()
        if 'class="pnum"' not in s or 'data-noprice="1"' in s:
            continue
        if not any(w in s for w in OOS):
            continue
        rel = os.path.relpath(p, ROOT)
        new = re.sub(r'<p class="pnum"[^>]*>.*?</p>',
                     '<p class="pnum" data-noprice="1">غير متوفر حاليًا · راجع المتجر</p>',
                     s, count=1, flags=re.S)
        new = re.sub(r'<p class="psrc">.*?</p>',
                     '<p class="psrc">المنتج مش متوفر دلوقتي على المتجر، فمفيش سعر منشور عليه.</p>',
                     new, count=1, flags=re.S)
        new = re.sub(r'<span class="pold">.*?</span>', '', new, count=1, flags=re.S)
        # a page with no visible price must not claim one in its structured data either
        new = re.sub(r',\s*"price":\s*"?[\d.]+"?', '', new, count=1)
        new = re.sub(r'"price":\s*"?[\d.]+"?,?\s*', '', new, count=1)
        if new != s:
            changed.append(rel)
            if APPLY:
                open(p, 'w', encoding='utf-8').write(new)
    print('out-of-stock prices: %d pages %s' % (len(changed), 'cleared' if APPLY else 'to clear'))
    for c in changed[:10]:
        print(' ', c)


if __name__ == '__main__':
    main()
