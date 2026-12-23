#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: everything the sitemap promises must be a live, indexable page.

Google said «Sitemap could not be read» on a file that is valid XML, 200, ASCII and small, and
its Last read moved to today, so the question moved to what is inside it: a URL that 404s or a
page marked noindex is enough to get a sitemap rejected. This checks the file's own promises
against the pages in the repo:

  * every <loc> is absolute https on our domain,
  * every <loc> is a file that exists (so it serves 200),
  * no page behind a <loc> carries noindex,
  * no URL appears twice across the sitemaps,
  * every <lastmod> is YYYY-MM-DD,
  * the index lists only sitemaps that exist.

The live status of every URL was swept once by hand on 20 Dec (990/990 answered 200); a build
gate cannot make 990 requests, so it checks the same facts from the files that serve them.

    python3 build/check-sitemap-urls.py
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://ishtiri-sah.github.io/'
NOINDEX = re.compile(r'<meta name="robots" content="[^"]*noindex')


def locs(path):
    return re.findall(r'<loc>(.*?)</loc>', open(path, encoding='utf-8').read())


def lastmods(path):
    return re.findall(r'<lastmod>(.*?)</lastmod>', open(path, encoding='utf-8').read())


def main():
    faults = []
    index = os.path.join(ROOT, 'sitemap.xml')
    if not os.path.exists(index):
        print('no sitemap.xml index')
        return 1
    children = locs(index)
    for c in children:
        if not c.startswith(BASE):
            faults.append('index: %s is not an absolute https URL on our domain' % c)
            continue
        f = os.path.join(ROOT, c[len(BASE):])
        if not os.path.exists(f):
            faults.append('index: %s does not exist' % c)
    for lm in lastmods(index):
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', lm):
            faults.append('index: lastmod «%s» is not YYYY-MM-DD' % lm)

    # main, 23 Dec: sitemap-all.xml is a complete flat mirror of every other sitemap, submitted
    # by hand because Google could not read the index. Its whole point is to repeat the URLs, so
    # the one-URL-one-sitemap rule does not apply to it: it is checked for live, indexable pages
    # and nothing else.
    MIRROR = 'sitemap-all.xml'
    seen = {}
    total = 0
    for sm in sorted(glob.glob(os.path.join(ROOT, 'sitemap-*.xml'))):
        rel = os.path.relpath(sm, ROOT)
        for lm in lastmods(sm):
            if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', lm):
                faults.append('%s: lastmod «%s» is not YYYY-MM-DD' % (rel, lm))
        for u in locs(sm):
            total += 1
            if not u.startswith(BASE):
                faults.append('%s: %s is not absolute https on our domain' % (rel, u))
                continue
            if u in seen:
                if rel != MIRROR:
                    faults.append('%s: %s is already in %s' % (rel, u, seen[u]))
                continue
            if rel != MIRROR:
                seen[u] = rel
            path = os.path.join(ROOT, u[len(BASE):])
            if u.endswith('/'):
                path = os.path.join(path, 'index.html')
            if not os.path.exists(path):
                faults.append('%s: %s has no file, so it cannot serve 200' % (rel, u))
                continue
            if NOINDEX.search(open(path, encoding='utf-8', errors='replace').read()):
                faults.append('%s: %s is noindex and must not be in a sitemap' % (rel, u))
    for f in faults[:20]:
        print(f)
    print('%d URLs across %d sitemaps · %d faults' % (total, len(children), len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
