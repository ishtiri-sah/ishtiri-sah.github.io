#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a product link proven dead must not be published again.

Main, 23 Dec, after four guides linked to 2b URLs that now open «نتائج البحث عن: …»: a dead
product link breaks in the reader's face and nothing in the build noticed.

2b answers every request from a script with HTTP 403, so the build cannot tell a live product
page from a dead one by fetching it - a network check here would fail all 200 links and teach
everyone to ignore the gate. What the build CAN hold is the list of links a browser has already
proven dead: build/data/dead-product-links.json. This gate fails while any page still links one.

The read rounds add to that file: whenever a link opens a search page instead of a product, it
is recorded there with the date it was seen, and the gate keeps failing until the page is fixed.
An intentional search link (the amazon.eg /s?k=…&tag=… ones) is not a product link and is
never recorded or checked.

    python3 build/check-product-links.py
"""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEAD = os.path.join(ROOT, 'build', 'data', 'dead-product-links.json')


def main():
    if not os.path.exists(DEAD):
        print('product links: no dead-link list yet (build/data/dead-product-links.json)')
        return 0
    dead = json.load(open(DEAD, encoding='utf-8'))
    urls = {k: v for k, v in dead.items() if v.get('reason')}
    faults = []
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.startswith(('build/', '.git/')):
            continue
        text = open(path, encoding='utf-8', errors='replace').read()
        for url, meta in urls.items():
            if url in text:
                faults.append('%s still links %s (%s, seen %s)'
                              % (rel, url, meta['reason'], meta.get('at', '?')))
    if faults:
        print('product links: %d published link(s) known dead' % len(faults))
        for f in faults[:15]:
            print('  ' + f)
        return 1
    print('product links: %d known-dead link(s) recorded, none published' % len(urls))
    return 0


if __name__ == '__main__':
    sys.exit(main())
