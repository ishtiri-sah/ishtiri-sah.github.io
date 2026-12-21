#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: an Amazon search link never claims to be the product.

A `s?k=` link opens a results page. Calling it «شوف الموديل ده» on a page that sells is a false
claim about where the click lands. A `/dp/ASIN` link really is the model and may say so.

    python3 build/check-amazon-labels.py
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINK = re.compile(r'<a href="([^"]*amazon\.eg[^"]*)"[^>]*>([^<]*)</a>')


def main():
    checked = 0
    search = 0
    product = 0
    bad = []
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        if '/.git/' in path:
            continue
        checked += 1
        t = open(path, encoding='utf-8').read()
        if 'amazon.eg' not in t:
            continue
        for m in LINK.finditer(t):
            href, label = m.group(1), m.group(2)
            if '/s?k=' in href:
                search += 1
                if 'الموديل ده' in label or 'الجهاز ده' in label:
                    bad.append((os.path.relpath(path, ROOT).replace(os.sep, '/'), label.strip()[:40]))
            elif '/dp/' in href:
                product += 1
    for p, l in bad[:10]:
        print('%s: search link labelled «%s»' % (p, l))
    print('amazon labels: %d pages checked · %d search links · %d product links · %d search links '
          'claiming to be the model' % (checked, search, product, len(bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
