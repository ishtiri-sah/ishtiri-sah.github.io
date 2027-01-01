#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: every page carries the signup, and no page carries the mailbox.

Main, 1 Jan 2027: one email signup on every page, inside the price block, and the address it posts
to is the site's own Google account — which must never appear in a page's source. A page without
the block is a page with no way back; a page with the address in it is the mailbox handed to
scrapers.

    python3 build/check-subscribe.py
"""
import concurrent.futures
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
SKIP_DIRS = {'.git', 'assets', 'img', 'node_modules', 'downloads', 'build'}
MAILBOX = 'mbbm3945@gmail.com'
FORM = 'docs.google.com/forms/d/e/'
faults = []


def read(rel):
    try:
        return rel, open(rel, encoding='utf-8', errors='ignore').read()
    except OSError:
        return rel, ''


def main():
    files = []
    for dp, dn, fn in os.walk('.'):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        files.extend(os.path.join(dp, f)[2:].replace(os.sep, '/') for f in fn if f.endswith('.html'))
    with concurrent.futures.ThreadPoolExecutor(max_workers=24) as pool:
        loaded = dict(pool.map(read, files))
    checked = missing = dupes = 0
    for rel, s in loaded.items():
        if not s or 'http-equiv="refresh"' in s[:1200].lower() or 'location.replace(' in s[:2000]:
            continue
        checked += 1
        n = s.count('<!--subscribe:start-->')
        if n == 0:
            missing += 1
            faults.append('%s: no signup block' % rel)
        elif n > 1:
            dupes += 1
            faults.append('%s: %d signup blocks' % (rel, n))
        elif FORM not in s:
            faults.append('%s: signup block has no form endpoint' % rel)
        if MAILBOX in s:
            faults.append('%s: the mailbox is in the page source' % rel)
        low = s.lower()
        for dead in ('formsubmit.co', 'formspree.io'):
            if dead in low:
                faults.append('%s: still points at %s' % (rel, dead))
    for f in faults[:20]:
        print(f)
    print('subscribe: %d pages checked · %d missing · %d duplicated · %d faults'
          % (checked, missing, dupes, len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
