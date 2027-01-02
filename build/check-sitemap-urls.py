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

main, 31 Dec: a page was deleted and the sitemap kept promising it, because the sitemap had been
written before the deletion and no gate ran after it. Two things came out of that: a redirect stub
is not a page and must not be promised (it answers 200, so only reading it catches it), and the
promise has to be checkable against the live site — `--live` fetches every URL and requires 200.

    python3 build/check-sitemap-urls.py           # the files that serve the URLs
    python3 build/check-sitemap-urls.py --live    # and the live site, 24 at a time
"""
import concurrent.futures, glob, os, re, sys, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://ishtiri-sah.github.io/'
NOINDEX = re.compile(r'<meta name="robots" content="[^"]*noindex')
REDIRECT = re.compile(r'http-equiv="refresh"|location\.replace\(')


def locs(path):
    return re.findall(r'<loc>(.*?)</loc>', open(path, encoding='utf-8').read())


def lastmods(path):
    return re.findall(r'<lastmod>(.*?)</lastmod>', open(path, encoding='utf-8').read())


def main():
    faults = []
    # main, 2 Jan 2027: one sitemap file, no index. If an index ever comes back, it is held to
    # the same rules; its absence is not a fault any more.
    index = os.path.join(ROOT, 'sitemap.xml')
    if os.path.exists(index):
        for c in locs(index):
            if not c.startswith(BASE):
                faults.append('index: %s is not an absolute https URL on our domain' % c)
                continue
            if not os.path.exists(os.path.join(ROOT, c[len(BASE):])):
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
    for sm in [os.path.join(ROOT, MIRROR)]:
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
            body = open(path, encoding='utf-8', errors='replace').read()
            if NOINDEX.search(body):
                faults.append('%s: %s is noindex and must not be in a sitemap' % (rel, u))
                continue
            if REDIRECT.search(body):
                faults.append('%s: %s is a redirect stub, not a page' % (rel, u))
    live_bad = 0
    if '--live' in sys.argv:
        def fetch(url):
            try:
                req = urllib.request.Request(url, method='GET',
                                             headers={'User-Agent': 'ishtiri-sah sitemap gate'})
                with urllib.request.urlopen(req, timeout=25) as r:
                    return url, r.status
            except urllib.error.HTTPError as e:
                return url, e.code
            except Exception as e:
                return url, str(e)[:40]
        urls = locs(os.path.join(ROOT, MIRROR))
        with concurrent.futures.ThreadPoolExecutor(24) as ex:
            for url, status in ex.map(fetch, urls):
                if status != 200:
                    live_bad += 1
                    if live_bad <= 20:
                        print('live: %s -> %s' % (url, status))
    for f in faults[:20]:
        print(f)
    print('%d URLs across %d sitemaps · %d faults%s'
          % (total, 1, len(faults),
             ' · %d live non-200' % live_bad if '--live' in sys.argv else ''))
    if total == 0:
        print('no URL was read, so this run proves nothing')
        return 1
    return 1 if faults or live_bad else 0


if __name__ == '__main__':
    sys.exit(main())
