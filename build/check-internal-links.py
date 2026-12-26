#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every page on the site is two clicks from the home page, and no page is orphaned.

Google crawls by following links, so a page nothing links to is a page nobody finds — the sitemap
alone does not fix it. Measured from the files: internal links only (relative or root-relative,
no external, no anchors), home page as the root.

    404.html is not content and is not counted (main, 25 Dec).

    python3 build/check-internal-links.py [--verbose]
"""
import glob
import os
import re
import sys
from collections import defaultdict, deque

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HREF = re.compile(r'href="([^"]+)"')
SKIP = {'404.html'}


def graph():
    pages = [os.path.relpath(p, ROOT).replace(os.sep, '/')
             for p in glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)
             if '/build/' not in p and '/img/' not in p and '/.git/' not in p]
    pages = [p for p in pages if os.path.basename(p) not in SKIP]
    pageset = set(pages)
    out, inbound = defaultdict(set), defaultdict(int)
    for p in pages:
        s = open(os.path.join(ROOT, p), encoding='utf-8', errors='replace').read()
        base = os.path.dirname(p)
        for h in HREF.findall(s):
            if h.startswith(('http://', 'https://', 'mailto:', '#', 'tel:')):
                continue
            h = h.split('#')[0].split('?')[0]
            if not (h.endswith('.html') or h.endswith('/')):
                continue
            is_dir = h.endswith('/')
            t = os.path.normpath(os.path.join(base, h)).replace(os.sep, '/')
            if is_dir:
                t += '/index.html'
            if t in pageset and t != p:
                out[p].add(t)
                inbound[t] += 1
    return pages, out, inbound


def main():
    verbose = '--verbose' in sys.argv
    pages, out, inbound = graph()
    depth = {'index.html': 0}
    q = deque(['index.html'])
    while q:
        u = q.popleft()
        for v in out.get(u, ()):
            if v not in depth:
                depth[v] = depth[u] + 1
                q.append(v)
    # a family kept out of the navigation on purpose is still offered to Google through the
    # sitemap; those pages are counted apart, never hidden inside the reachable number
    listed = set()
    for sm in glob.glob(os.path.join(ROOT, 'sitemap*.xml')):
        for u in re.findall(r'<loc>([^<]+)</loc>', open(sm, encoding='utf-8').read()):
            u = u.replace('https://ishtiri-sah.github.io/', '')
            if u.endswith('/') or u == '':
                u += 'index.html'
            listed.add(u)
    unreachable = [p for p in pages if p not in depth]
    sitemap_only = [p for p in unreachable if p in listed]
    unreachable = [p for p in unreachable if p not in listed]
    deep = [p for p in pages if depth.get(p, 99) > 2]
    orphans = [p for p in pages if p != 'index.html' and inbound.get(p, 0) == 0]
    print('internal links: %d pages · %d reachable in <=2 clicks · %d deeper · %d unreachable · %d orphans'
          % (len(pages), sum(1 for p in pages if depth.get(p, 99) <= 2), len(deep), len(unreachable), len(orphans)))
    if sitemap_only:
        print('  sitemap-only (deliberately outside the navigation): %d -> %s'
              % (len(sitemap_only), ', '.join(sorted(sitemap_only)[:6])))
    if verbose:
        for p in sorted(unreachable)[:20]:
            print('  unreachable: ' + p)
        for p in sorted(orphans)[:20]:
            print('  orphan: ' + p)
    bad = len(unreachable) + len(orphans) + len(deep)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
