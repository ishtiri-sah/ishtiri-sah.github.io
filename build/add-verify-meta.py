#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Site-ownership meta tags, kept in one place.

Admitad (Mitgo) verifies the publisher's ad space by finding a meta tag on the site. The token is a
fact about the account, not about any page, so it lives in build/data/verify-meta.json and this pass
puts it in the <head> of every page. Idempotent: a page that already carries the tag is untouched,
and a tag whose token changed is replaced rather than duplicated.

    python3 build/add-verify-meta.py [--apply]
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
DATA = 'build/data/verify-meta.json'


def main():
    if not os.path.exists(DATA):
        print('verify meta: no data file')
        return 0
    tags = json.load(open(DATA, encoding='utf-8'))
    pages = []
    for root, dirs, files in os.walk('.'):
        dirs[:] = [d for d in dirs if d not in ('.git', 'build', '_site', 'node_modules')]
        for f in files:
            if f.endswith('.html'):
                pages.append(os.path.join(root, f)[2:])
    written = 0
    for page in sorted(pages):
        s = open(page, encoding='utf-8').read()
        new = s
        for name, token in tags.items():
            tag = '<meta name="%s" content="%s" />' % (name, token)
            pat = re.compile(r'<meta[^>]+name=["\']%s["\'][^>]*>' % re.escape(name), re.I)
            if pat.search(new):
                if token in pat.search(new).group(0):
                    continue
                new = pat.sub(tag, new, count=1)
            else:
                if '</head>' not in new:
                    continue
                new = new.replace('</head>', tag + '</head>', 1)
        if new != s:
            written += 1
            if APPLY:
                open(page, 'w', encoding='utf-8').write(new)
    print('verify meta: %d page(s) %s' % (written, 'written' if APPLY else '(dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
