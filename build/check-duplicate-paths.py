#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: one product, one path.

Main, 1 Jan 2027: "زوّد بوابة تفشل البناء لو أي منتج بقى ليه مسارين". A product reachable at two
URLs splits its own signals: the two pages compete, neither accumulates links, and Google picks
whichever it likes — the "Alternative page with proper canonical tag" reason it named on 27 Dec.

The rule, applied to every page under prices/ and the root product pages:
  1. a page that is not a redirect must be its own canonical;
  2. no two pages may share a file name (the same product filed in two sections);
  3. a redirect must point at a page that exists, so no URL ends in a 404.

The three charger pages are the one recorded exception: they are the same product as their
accessories twin and say so in their canonical, and main decided on 1 Jan to keep them rather than
delete them. They are named here, with the date, so the exception is visible instead of silent.

    python3 build/check-duplicate-paths.py
"""
import concurrent.futures
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
BASE = 'https://ishtiri-sah.github.io/'
EXCEPTIONS = {
    'prices/chargers/raneen-devia-ec309-type-c-cable-extreme-speed-100w-1-5m-black.html':
        'same product as the accessories page; main kept it on 1 Jan 2027',
    'prices/chargers/raneen-devia-ec317-smart-series-type-c-to-type-c-cable-1-5m-100w-5a-white.html':
        'same product as the accessories page; main kept it on 1 Jan 2027',
    'prices/chargers/raneen-keendex-type-c-to-lighting-cable-120w-1m-kx3338-white.html':
        'same product as the accessories page; main kept it on 1 Jan 2027',
}


def pages():
    out = []
    for dp, dn, fn in os.walk('.'):
        dn[:] = [d for d in dn if d not in {'.git', 'assets', 'img', 'node_modules', 'downloads'}]
        for f in fn:
            if f.endswith('.html'):
                rel = os.path.join(dp, f)[2:].replace(os.sep, '/')
                if rel.startswith('prices/') or '/' not in rel:
                    out.append(rel)
    return out


def url_of(rel):
    if rel == 'index.html':
        return BASE
    if rel.endswith('/index.html'):
        return BASE + rel[:-len('index.html')]
    return BASE + rel


def load(rel):
    try:
        return rel, open(rel, encoding='utf-8', errors='ignore').read(8000)
    except OSError:
        return rel, ''


def main():
    rels = pages()
    with concurrent.futures.ThreadPoolExecutor(max_workers=24) as pool:
        loaded = dict(pool.map(load, rels))
    faults = []
    by_slug = {}
    for rel, s in loaded.items():
        if not s:
            continue
        head = s[:1500].lower()
        is_redirect = 'http-equiv="refresh"' in head or 'location.replace(' in s
        m = re.search(r'<link rel="canonical" href="([^"]+)"', s)
        canon = m.group(1).strip() if m else ''
        if is_redirect:
            # where does it send the reader, and is that a real page?
            t = re.search(r'url=([^"\'>\s]+)', s, re.I) or re.search(r'location\.replace\([\'"]([^\'"]+)', s)
            if t:
                target = t.group(1).strip()
                root_relative = target.startswith((BASE, '/'))
                if target.startswith(BASE):
                    target = target[len(BASE):]
                if not target.startswith(('http', '//')):
                    if root_relative:
                        path = target.lstrip('/')
                    else:
                        path = os.path.normpath(os.path.join(os.path.dirname(rel), target)).replace(os.sep, '/')
                    if path.endswith('/'):
                        path += 'index.html'
                    if not os.path.exists(path):
                        faults.append('%s: redirect target does not exist (%s)' % (rel, target))
            continue
        if canon and canon.rstrip('/') != url_of(rel).rstrip('/') and rel not in EXCEPTIONS:
            faults.append('%s: canonical names %s but the page is not a redirect' % (rel, canon))
        slug = os.path.basename(rel)
        if slug != 'index.html':
            by_slug.setdefault(slug, []).append(rel)
    for slug, rels2 in sorted(by_slug.items()):
        if len(rels2) > 1:
            faults.append('%s: same file name in %d places: %s' % (slug, len(rels2), ', '.join(sorted(rels2))))
    for f in faults[:20]:
        print(f)
    print('duplicate paths: %d pages checked · %d exceptions · %d faults'
          % (len(loaded), len(EXCEPTIONS), len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
