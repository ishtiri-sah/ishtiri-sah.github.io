#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A relative path that does not resolve is rebuilt from the page's real depth.

main, 30 Dec: brand indexes at prices/appliances/tvs/samsung/ carried `../../search.js`, one
level short of the file at the root. The template that writes them counted the depth by hand.
This does not guess a new location: it takes the file name the link already names, looks for
that file at the site root, and writes the prefix the page's own depth requires. Anything it
cannot resolve that way is left alone and reported, so the gate keeps seeing it.

    python3 build/fix-relative-paths.py [--apply]
"""
import glob
import os
import posixpath
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
LINK = re.compile(r'((?:href|src)=")([^"]+)(")')


def main():
    fixed = left = 0
    scope = [a for a in sys.argv[1:] if not a.startswith('-')] or ['.']
    files = []
    for base in scope:
        if os.path.isfile(base):
            files.append(base)
        else:
            files += glob.glob(os.path.join(base, '**', '*.html'), recursive=True)
    for page in sorted(set(files)):
        if page.startswith(('.git', 'node_modules')):
            continue
        depth = len(os.path.dirname(page).split(os.sep)) if os.path.dirname(page) else 0
        text = open(page, encoding='utf-8').read()
        out = text

        def sub(m):
            nonlocal fixed, left
            u = m.group(2)
            if u.startswith(('http', '//', 'mailto:', 'tel:', 'data:', '#', '/')):
                return m.group(0)
            target = posixpath.normpath(posixpath.join(posixpath.dirname(page), u))
            if os.path.exists(target.split('#')[0].split('?')[0]):
                return m.group(0)
            base = posixpath.basename(u.split('#')[0].split('?')[0])
            if base and os.path.exists(base):
                new = ('../' * depth) + base
                fixed += 1
                return m.group(1) + new + m.group(3)
            left += 1
            return m.group(0)

        out = LINK.sub(sub, out)
        if APPLY and out != text:
            open(page, 'w', encoding='utf-8').write(out)
    print('relative paths: %d rebuilt from the root · %d unresolved%s'
          % (fixed, left, '' if APPLY else ' [dry]'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
