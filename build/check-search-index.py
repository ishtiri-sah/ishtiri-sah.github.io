#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: every page the sitemap promises is also in the site's own search index.

Main, 23 Dec: three pages were in the sitemap and missing from search-index.json, so a reader
searching the site could not find them — a page nobody can find has no reason to exist. The
check starts from the sitemap, not from the index, because a page missing from the index is the
fault and reading the index first would never see it.

    python3 build/check-search-index.py
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://ishtiri-sah.github.io/'


def rel_path(url):
    if url.rstrip('/') == BASE.rstrip('/'):
        return ''
    path = url[len(BASE):] if url.startswith(BASE) else url
    if path.endswith('/'):
        path += 'index.html'
    return path


def main():
    index = json.load(open(os.path.join(ROOT, 'search-index.json'), encoding='utf-8'))
    listed = {rel_path(e.get('u', '')) for e in index}
    missing = []
    for f in glob.glob(os.path.join(ROOT, 'sitemap*.xml')):
        for loc in re.findall(r'<loc>([^<]+)</loc>', open(f, encoding='utf-8').read()):
            path = rel_path(loc.strip())
            if path.endswith('.xml'):
                continue        # a sitemap listing its children is not a page
            if path and path not in listed:
                missing.append(path)
    if missing:
        print('search index: %d page(s) in the sitemap are not searchable' % len(missing))
        for m in sorted(missing)[:15]:
            print('  ' + m)
        return 1
    print('search index: every sitemap page is searchable (%d entries)' % len(listed))
    return 0


if __name__ == '__main__':
    sys.exit(main())
