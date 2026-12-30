#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every internal link on the site opens a page that exists, and no href carries an escape.

main, 30 Dec: 16 internal links on 17 pages answered 404 because the «أقرب منافس» block was
injected with escaped quotes - `href=\\"/prices/...\\"` - so the browser asked for a path with a
backslash in it. A link that 404s is worse than no link: the reader was promised the next model
and got a dead end.

Two faults, both fatal:
  * a backslash inside href/src - the writer escaped HTML it was supposed to inject raw;
  * an internal href or src whose target is not in the tree.

    python3 build/check-internal-links.py [dir ...]   # no args: the whole site
"""
import glob
import os
import posixpath
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
ESCAPED = re.compile(r'(?:href|src)="[^"]*\\\\?["\']')
BACKSLASH = re.compile(r'(?:href|src)="([^"]*\\[^"]*)"')
LINK = re.compile(r'(?:href|src)="([^"]+)"')


def pages(scope):
    out = []
    for base in scope:
        if os.path.isfile(base):
            out.append(base)
        else:
            out += [p for p in glob.glob(os.path.join(base, '**', '*.html'), recursive=True)]
    return sorted(set(out))


def main():
    scope = sys.argv[1:] or ['.']
    checked = escaped = missing = 0
    bad = []
    for page in pages(scope):
        try:
            text = open(page, encoding='utf-8').read()
        except OSError:
            continue
        # a href inside a <script> is a template the browser fills in, not a link on the page
        text = re.sub(r'<script\b.*?</script>', ' ', text, flags=re.S)
        for m in BACKSLASH.finditer(text):
            escaped += 1
            bad.append('%s: escaped href/src %r' % (page, m.group(1)[:70]))
        for m in LINK.finditer(text):
            u = m.group(1)
            if u.startswith(('http', '//', 'mailto:', 'tel:', 'data:', '#')):
                continue
            checked += 1
            if u.startswith('/'):
                target = u.lstrip('/')
            else:
                target = posixpath.normpath(posixpath.join(posixpath.dirname(page), u))
            target = target.split('#')[0].split('?')[0]
            if target.endswith('/') or target == '':
                target = os.path.join(target, 'index.html')
            if not os.path.exists(target):
                missing += 1
                bad.append('%s: %s -> no such page' % (page, u))
    for line in bad[:25]:
        print(line)
    print('internal links: %d checked on %d page(s) · %d escaped · %d pointing nowhere'
          % (checked, len(pages(scope)), escaped, missing))
    if checked == 0:
        print('no internal link found - refusing to pass on nothing')
        return 1
    return 1 if (escaped or missing) else 0


if __name__ == '__main__':
    sys.exit(main())
