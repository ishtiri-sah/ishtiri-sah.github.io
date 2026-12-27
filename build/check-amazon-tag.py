#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every Amazon link on the site carries the site's own affiliate tag, and only that tag.

This is the money gate. A link with no tag, or with a tag that is not ours, sends the commission
somewhere else and looks exactly like a working link: nothing on the page, nothing in the build,
nothing in a report. On 25 Dec a restore pass wrote «istirisah-21» — one letter from the real tag —
onto 28 links, and 18 links in the dishwashers section had no tag at all.

    python3 build/check-amazon-tag.py
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAG = 'ishtirisah-21'
AMZ = re.compile(r'https://(?:www\.)?amazon\.[a-z.]{2,6}/[^"\s<]*')
TAGS = re.compile(r'[?&]tag=([^"&\s]*)')


def main():
    faults = []
    pages = links = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.startswith(('build/', '.git/')):
            continue
        text = open(path, encoding='utf-8', errors='replace').read()
        if 'amazon.' not in text:
            continue
        pages += 1
        for url in AMZ.findall(text):
            links += 1
            tags = TAGS.findall(url)
            if not tags:
                faults.append('%s: amazon link carries no tag (%s)' % (rel, url[:70]))
            elif len(set(tags)) > 1:
                faults.append('%s: amazon link carries two tags (%s)' % (rel, url[:70]))
            elif tags[0] != TAG:
                faults.append('%s: amazon link carries «%s», not «%s» (%s)'
                              % (rel, tags[0], TAG, url[:60]))
    print('amazon tag: %d link(s) on %d page(s) · %d fault(s)' % (links, pages, len(faults)))
    for f in faults[:15]:
        print('  ' + f)
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
