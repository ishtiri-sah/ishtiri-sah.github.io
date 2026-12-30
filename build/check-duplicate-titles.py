#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""No two pages on the site carry the same <title>.

main, 30 Dec: 27 watch pages shared 12 titles. The store names three colours of one watch with
the same words, and the builder cut the differing part off the end of the title, so a reader
searching one of them could not tell which page was which.

    python3 build/check-duplicate-titles.py [dir ...]   # no args: the whole site
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
TITLE = re.compile(r'<title>(.*?)</title>', re.S)


def main():
    scope = sys.argv[1:] or ['.']
    seen = {}
    dups = []
    n = 0
    files = []
    for base in scope:
        if os.path.isfile(base):
            files.append(base)
        else:
            files += glob.glob(os.path.join(base, '**', '*.html'), recursive=True)
    for page in sorted(set(files)):
        try:
            m = TITLE.search(open(page, encoding='utf-8').read())
        except OSError:
            continue
        if not m:
            continue
        t = m.group(1).strip()
        if 'اتنقلت' in t and 'http-equiv' in open(page, encoding='utf-8').read()[:800]:
            continue  # a moved-page stub redirects; it is not a result anyone searches for
        n += 1
        if t in seen:
            dups.append((t, seen[t], page))
        else:
            seen[t] = page
    for t, a, b in dups[:20]:
        print('same title: %r on %s and %s' % (t[:70], a, b))
    print('titles: %d page(s) · %d duplicate(s)' % (n, len(dups)))
    if n == 0:
        print('no page found - refusing to pass on nothing')
        return 1
    return 1 if dups else 0


if __name__ == '__main__':
    sys.exit(main())
