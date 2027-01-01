#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: every page states its own URL as canonical, and nothing in the sitemap contradicts it.

Search Console mailed on 27 Dec 2026 that pages were not indexed because of "Alternative page with
proper canonical tag". Two faults cause that and both are checked here: a page with no canonical at
all, and a page listed in a sitemap while its canonical names a different page — the sitemap then
promises a page the page itself disowns. A redirect stub carries no canonical of its own and is
skipped. 404.html is skipped: it is the error page, not a page.

    python3 build/check-canonical-self.py
"""
import concurrent.futures
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {'.git', 'assets', 'img', 'node_modules', 'downloads'}
BASE = 'https://ishtiri-sah.github.io/'
SKIP_FILES = {'404.html'}


def own(rel):
    if rel == 'index.html':
        return BASE
    if rel.endswith('/index.html'):
        return BASE + rel[:-len('index.html')]
    return BASE + rel


def read(rel):
    try:
        return rel, open(os.path.join(ROOT, rel), encoding='utf-8', errors='ignore').read(8000)
    except OSError:
        return rel, ''


def main():
    files = []
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        files.extend(os.path.relpath(os.path.join(dp, f), ROOT).replace(os.sep, '/')
                     for f in fn if f.endswith('.html'))
    with concurrent.futures.ThreadPoolExecutor(max_workers=24) as pool:
        loaded = dict(pool.map(read, files))
    faults, checked = [], 0
    for rel, s in loaded.items():
        if rel in SKIP_FILES or 'http-equiv="refresh"' in s[:1500].lower():
            continue
        checked += 1
        m = re.search(r'<link rel="canonical" href="([^"]+)"', s)
        if not m:
            faults.append((rel, 'no canonical'))
        elif m.group(1).rstrip('/') != own(rel).rstrip('/'):
            faults.append((rel, 'canonical -> ' + m.group(1)))
    sm = os.path.join(ROOT, 'sitemap-all.xml')
    listed = set()
    if os.path.exists(sm):
        for u in re.findall(r'<loc>([^<]+)</loc>', open(sm, encoding='utf-8').read()):
            rel = u.replace(BASE, '') or 'index.html'
            listed.add(rel + 'index.html' if rel.endswith('/') else rel)
    hard = [(r, w) for r, w in faults if r in listed or w == 'no canonical']
    for rel, why in hard:
        print('%s: %s%s' % (rel, why, ' (listed in the sitemap)' if rel in listed else ''))
    print('canonical: %d pages checked | %d not self-canonical | %d of them in the sitemap | '
          '%d faults' % (checked, len(faults), len([1 for r, _ in faults if r in listed]), len(hard)))
    for rel, why in faults[:10]:
        if (rel, why) not in hard:
            print('  note (duplicate product, not in the sitemap): %s -> %s' % (rel, why.split('-> ')[-1]))
    return 1 if hard else 0


if __name__ == '__main__':
    sys.exit(main())
