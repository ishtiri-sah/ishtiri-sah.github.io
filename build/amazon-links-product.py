#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A product with a page on Amazon links that page; a search link is for what has no page.

main, 25 Dec: the site went from 29 product links to none — every /dp/ASIN was rewritten as
/s?k=ASIN. A search link lands on a list, converts far worse, and is not what a reader wants when
the exact model is one click away.

This puts back /dp/ASIN?tag=... for every ASIN whose record in build/verified-asins.json says we
can vouch for it: verified-available, and unverified whose title read matched the page. An ASIN
recorded as verified-unavailable, or one whose title read names a different part code, keeps the
search link — a product link is a promise about one exact model.

    python3 build/amazon-links-product.py [--apply]
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
TAG = 'ishtirisah-21'  # the tag every existing link on the site carries (1,466 of them)
FILE = os.path.join(ROOT, 'build', 'verified-asins.json')
SEARCH = re.compile(r'https://www\.amazon\.eg/s\?k=([A-Z0-9]{10})(?![A-Za-z0-9])(?:[?&]tag=[^"&]*)?')


def usable():
    data = json.load(open(FILE, encoding='utf-8')).get('asins', {})
    out = set()
    for asin, rec in data.items():
        status = rec.get('status')
        if status == 'verified-available':
            out.add(asin)
        elif status == 'unverified' and not rec.get('note'):
            out.add(asin)
    return out


def main():
    ok = usable()
    pages = links = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.startswith(('build/', '.git/')):
            continue
        text = open(path, encoding='utf-8').read()
        if 'amazon.eg/s?k=' not in text:
            continue
        hits = [a for a in SEARCH.findall(text) if a in ok]
        if not hits:
            continue
        new = SEARCH.sub(lambda m: ('https://www.amazon.eg/dp/%s?tag=%s' % (m.group(1), TAG))
                         if m.group(1) in ok else m.group(0), text)
        if new != text:
            pages += 1
            links += len(hits)
            print('%s: %d product link(s) restored' % (rel, len(hits)))
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
    print('amazon product links: %d link(s) on %d page(s) restored%s'
          % (links, pages, '' if APPLY else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
