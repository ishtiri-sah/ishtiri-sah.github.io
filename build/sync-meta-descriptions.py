#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One description per page: the meta description is the source, the social ones copy it.

A cloned template left «أسعار 7 سماعة وسبيكر في مصر» in og:description and twitter:description
of pages about fans, printers, routers and blenders, while the <meta name="description"> on the
same page was correct. Three descriptions for one page is how they drifted apart in the first
place, so this pass makes the visible one the only one and copies it everywhere.

    python3 build/sync-meta-descriptions.py [--apply]
"""
import glob
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
META = re.compile(r'<meta name="description" content="([^"]*)"')
OG = re.compile(r'(<meta property="og:description" content=")([^"]*)(")')
TW = re.compile(r'(<meta name="twitter:description" content=")([^"]*)(")')


def main():
    changed = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.startswith(('build/', 'img/')):
            continue
        t = open(path, encoding='utf-8').read()
        m = META.search(t)
        if not m:
            continue
        want = m.group(1)
        if len(want) < 20:
            continue
        new = OG.sub(lambda x: x.group(1) + want + x.group(3), t)
        new = TW.sub(lambda x: x.group(1) + want + x.group(3), new)
        if new != t:
            changed += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
    print('meta descriptions: %d pages %s' % (changed, 'synced' if APPLY else '[dry]'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
