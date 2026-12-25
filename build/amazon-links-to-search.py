#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every Amazon link on the site is a search link, as methodology.html now states.

main, 25 Dec: the static page promises «لينك بحث على أمازون من غير أي سعر» and 12 pages still
carried /dp/ASIN product links. The ASIN is kept — it drives the search — but the link is the
search form, which is what the page says it is.

    python3 build/amazon-links-to-search.py [--apply]
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
DP = re.compile(r'https://(?:www\.)?amazon\.eg/dp/([A-Z0-9]{10})')


def main():
    pages = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.startswith(('build/', '.git/')):
            continue
        h = open(path, encoding='utf-8').read()
        if 'amazon.eg/dp/' not in h:
            continue
        new = DP.sub(lambda m: 'https://www.amazon.eg/s?k=%s' % m.group(1), h)
        if new != h:
            pages += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
    print('amazon product links turned into searches: %d page(s) %s'
          % (pages, 'written' if APPLY else '(dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
