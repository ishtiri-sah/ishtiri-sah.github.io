#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every product page a visitor can buy from must be in a sitemap.

The gate starts from the product page list, not from the sitemap: a page missing from the
sitemap is the fault, and reading the sitemap first would never see it.

A product page counts when it is a real page under prices/ (not an index, not a noindex
redirect stub) whose canonical points at itself. A page whose canonical points somewhere
else is that other page's duplicate and is out of scope here.

    python3 build/check-sitemap-coverage.py
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://ishtiri-sah.github.io/'
CANON = re.compile(r'<link rel="canonical" href="([^"]+)"')


def sitemap_urls():
    urls = set()
    for p in glob.glob(os.path.join(ROOT, 'sitemap*.xml')):
        for loc in re.findall(r'<loc>([^<]+)</loc>', open(p, encoding='utf-8').read()):
            urls.add(loc.strip())
    return urls


def main():
    have = sitemap_urls()
    missing = []
    products = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.endswith('index.html'):
            continue
        h = open(path, encoding='utf-8').read()
        if 'http-equiv="refresh"' in h:
            continue
        m = CANON.search(h)
        if not m:
            continue
        canon = m.group(1).strip()
        if not canon.startswith('http'):
            continue
        if canon != SITE + rel:
            continue
        products += 1
        if canon not in have:
            missing.append(rel)
    for r in missing:
        print('not in any sitemap: ' + r)
    print('sitemap coverage: %d self-canonical product pages, %d missing, %d urls in the sitemaps'
          % (products, len(missing), len(have)))
    return 1 if missing else 0


if __name__ == '__main__':
    sys.exit(main())
