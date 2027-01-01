#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: no page in the sitemap is a page nothing links to.

Main, 1 Jan 2027: "صفحات يتيمة = صفحات مش هتتفهرس". Google crawls this site successfully — 437
requests in 90 days, 98% answered 200 — yet 36 of 1,581 pages are indexed. A page with no inbound
internal link is one the crawl never reaches, so it is a publish fault, not a style note.

    python3 build/check-orphan-pages.py
"""
import concurrent.futures
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {'.git', 'assets', 'img', 'node_modules', 'downloads'}


def read(path):
    try:
        return path, open(path, encoding='utf-8', errors='ignore').read()
    except OSError:
        return path, ''


def target(href, base):
    h = href.split('#')[0].split('?')[0]
    if not h or h.startswith(('http', '//', 'mailto:', 'tel:', 'javascript:', 'data:')):
        return None
    t = h.lstrip('/') if h.startswith('/') else os.path.normpath(os.path.join(base, h))
    return t + 'index.html' if t.endswith('/') else t


def main():
    files = []
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        files.extend(os.path.relpath(os.path.join(dp, f), ROOT).replace(os.sep, '/')
                     for f in fn if f.endswith('.html'))
    with concurrent.futures.ThreadPoolExecutor(max_workers=24) as pool:
        loaded = {rel: body for rel, body in
                  zip(files, pool.map(lambda p: read(os.path.join(ROOT, p))[1], files))}
    fileset = set(files)
    inbound = {p: 0 for p in files}
    for p, s in loaded.items():
        base = os.path.dirname(p)
        for href in re.findall(r'href="([^"]+)"', s):
            t = target(href, base)
            if t in fileset:
                inbound[t] += 1
    sm_path = os.path.join(ROOT, 'sitemap-all.xml')
    urls = []
    if os.path.exists(sm_path):
        for u in re.findall(r'<loc>([^<]+)</loc>', open(sm_path, encoding='utf-8').read()):
            p = u.replace('https://ishtiri-sah.github.io/', '') or 'index.html'
            urls.append(p + 'index.html' if p.endswith('/') else p)
    orphans = [p for p in urls if inbound.get(p, 0) == 0]
    for p in orphans[:15]:
        print('%s: no inbound internal link' % p)
    print('orphan pages: %d sitemap urls checked · %d with no inbound link' % (len(urls), len(orphans)))
    return 1 if orphans else 0


if __name__ == '__main__':
    sys.exit(main())
