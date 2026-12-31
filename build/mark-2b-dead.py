#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page whose 2b source is dead keeps its dated price and loses the way to buy.

Main's rule (22 Dec): the page stays (people search the model by name), the dead link goes, the
page says «المنتج مش متاح دلوقتي على المتجر», and the structured data stops declaring a url that
no longer exists and stops claiming InStock.

    python3 build/mark-2b-dead.py [--apply]
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from barelabel import strip  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
DEAD = os.path.join(ROOT, 'build', 'data', '2b-dead.json')
NOTE = ('<p class="oosnote" style="color:#b45309;font-weight:600">'
        'المنتج مش متاح دلوقتي على المتجر · السعر اللي فوق آخر سعر مقروء</p>')


def main():
    if not os.path.exists(DEAD):
        print('dead 2b links: no sweep recorded yet · 0 pages')
        return 0
    dead = [d['url'] if isinstance(d, dict) else d for d in json.load(open(DEAD, encoding='utf-8'))]
    changed = []
    for p in sorted(__import__('glob').glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        s = open(p, encoding='utf-8').read()
        if not any(u in s for u in dead):
            continue
        new = s
        for u in dead:
            # the link goes, and so does its label: unwrapping the anchor to its text left
            # «شوف المنتج على 2B» printed as plain text, one more copy on every build
            new = re.sub(r'<a([^>]*)href="%s"([^>]*)>.*?</a>' % re.escape(u), '', new, flags=re.S)
            new = re.sub(r',\s*"url":\s*"%s"' % re.escape(u), '', new)
            new = new.replace('"%s"' % u, '""')
        new = new.replace('https://schema.org/InStock', 'https://schema.org/OutOfStock')
        new = strip(new)
        if 'المنتج مش متاح دلوقتي على المتجر' not in new and 'class="pnum"' in new:
            new = re.sub(r'(<p class="pnum"[^>]*>.*?</p>)', r'\1' + NOTE, new, count=1, flags=re.S)
        if new != s:
            changed.append(os.path.relpath(p, ROOT))
            if APPLY:
                open(p, 'w', encoding='utf-8').write(new)
    print('dead 2b links: %d pages %s' % (len(changed), 'treated' if APPLY else 'to treat'))
    for c in changed[:10]:
        print(' ', c)
    return 0


if __name__ == '__main__':
    sys.exit(main())
