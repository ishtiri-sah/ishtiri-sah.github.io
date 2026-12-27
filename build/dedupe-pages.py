#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One product, one page in the index.

A store product that two pages both sell at the same price is a duplicate: Google picks one and
leaves the other, and a site that offers many near-identical pages gets «crawled, currently not
indexed» across the board. The duplicate stays live for a reader who lands on it, points its
canonical at the page we keep, and carries noindex,follow so it leaves the sitemap.

Data: build/data/duplicate-pages.json — {"dropped page": "kept page"}

    python3 build/dedupe-pages.py [--apply]
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://ishtiri-sah.github.io/'
APPLY = '--apply' in sys.argv
DATA = os.path.join(ROOT, 'build', 'data', 'duplicate-pages.json')
ROBOTS = '<meta name="robots" content="noindex,follow">'


def main():
    pairs = json.load(open(DATA, encoding='utf-8'))
    done = 0
    for dropped, kept in pairs.items():
        path = os.path.join(ROOT, dropped)
        if not os.path.exists(path):
            print('%s: missing' % dropped)
            continue
        t = open(path, encoding='utf-8').read()
        new = re.sub(r'<link rel="canonical" href="[^"]*">',
                     '<link rel="canonical" href="%s%s">' % (BASE, kept), t, count=1)
        if new == t:
            new = t.replace('</head>', '<link rel="canonical" href="%s%s">\n</head>' % (BASE, kept), 1)
        if 'content="noindex' not in new:
            new = re.sub(r'<meta name="robots" content="[^"]*">', ROBOTS, new, count=1)
            if 'content="noindex' not in new:
                new = new.replace('</head>', ROBOTS + '\n</head>', 1)
        if new != t:
            done += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
    print('duplicate pages: %d pairs · %d %s' % (len(pairs), done, 'written' if APPLY else '[dry]'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
