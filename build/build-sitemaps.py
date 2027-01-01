#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Write sitemap.xml as a sitemap index over two child sitemaps.

Search Console kept answering "Couldn't fetch" for three files that were byte-identical
copies of one another. An index is the shape Google documents: the parent lists the
children, and each child holds a real, non-overlapping slice of the site.

  sitemap-main.xml  the front of the site: home, category hubs, comparisons, prices hubs
  sitemap-2026.xml  every guide and product page (c*.html, p*.html, prices/**)

    python3 build/build-sitemaps.py
"""
import datetime
import glob
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'https://ishtiri-sah.github.io/'

FRONT = {'index.html', 'comps.html', 'phones.html', 'about.html', 'credits.html',
         'methodology.html', 'sitemap.html', 'contact.html'}


def is_noindex(path):
    try:
        return 'content="noindex' in open(path, encoding='utf-8').read()
    except OSError:
        return False


def is_redirect(path):
    try:
        t = open(path, encoding='utf-8').read()
        # a moved page is still a redirect whether it moves with a meta refresh or with
        # location.replace — both point at the real page and neither belongs in a sitemap
        return 'http-equiv="refresh"' in t or 'location.replace(' in t
    except OSError:
        return False


MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
          'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
STAMP = re.compile(r'(?:آخر تحديث(?: للمحتوى)?:?|مقروءة?)\s*(\d{1,2})\s+(' + '|'.join(MONTHS) + r')\s+(\d{4})')


def lastmod(path):
    """The day the page says it changed, not the day the file was written.

    A checkout touches every file's mtime, so an mtime-based sitemap tells Google that all 425
    pages changed today, every day — and a lastmod that is always today is a lastmod Google
    learns to ignore. The page's own update line is the honest answer; a page without one falls
    back to the file's mtime.
    """
    try:
        text = open(path, encoding='utf-8', errors='replace').read()
    except OSError:
        return datetime.date.fromtimestamp(os.path.getmtime(path)).isoformat()
    found = []
    for d, m, y in STAMP.findall(text):
        try:
            found.append(datetime.date(int(y), MONTHS[m], int(d)))
        except Exception:
            pass
    if found:
        return max(found).isoformat()
    return datetime.date.fromtimestamp(os.path.getmtime(path)).isoformat()


CANON = re.compile(r'<link rel="canonical" href="([^"]+)"')


def points_elsewhere(path):
    """True when the page's canonical names a different URL.

    Such a page is not offered to Google: the sitemap asks for it to be indexed while the page
    itself says "index that other one instead", and check-canonical fails the build for it. The
    duplicate resolution left three charger pages canonically pointing at their accessories
    original, and a plain glob put them straight back into the sitemap.
    """
    m = CANON.search(open(path, encoding='utf-8', errors='replace').read())
    if not m:
        return False
    return m.group(1).rstrip('/') != loc(os.path.relpath(path, ROOT).replace(os.sep, '/')).rstrip('/')


def collect():
    front, rest = [], []
    for p in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        if rel == '404.html':
            continue
        if is_redirect(p) or is_noindex(p) or points_elsewhere(p):
            continue
        if rel in FRONT or rel.startswith('cat-'):
            front.append(rel)
        else:
            rest.append(rel)
    # main, 26 Dec: the Jumia family has no place in the site's navigation - a Jumia link must not
    # sit next to an Amazon one - so the sitemap is how Google finds it, and it is listed here.
    for p in sorted(glob.glob(os.path.join(ROOT, 'jumia', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        if is_redirect(p) or is_noindex(p) or points_elsewhere(p):
            continue
        rest.append(rel)
    # main, 27 Dec: the Amazon-picks pages are a clean Amazon surface with no price anywhere;
    # nothing on a priced page links them, so the sitemap is how Google finds them
    for p in sorted(glob.glob(os.path.join(ROOT, 'amazon', '*.html'))):
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        if is_redirect(p) or is_noindex(p) or points_elsewhere(p):
            continue
        rest.append(rel)
    # main, 1 Jan 2027: the twelve articles moved from Blogger into /blog/ on the site's own
    # domain, so they are part of the site Google is offered, not a separate property.
    # main, 1 Jan 2027: the page a sponsor reads.
    for p in sorted(glob.glob(os.path.join(ROOT, 'sponsors', '*.html'))):
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        if is_redirect(p) or is_noindex(p) or points_elsewhere(p):
            continue
        if rel == 'sponsors/index.html':
            front.append(rel)
        else:
            rest.append(rel)
    for p in sorted(glob.glob(os.path.join(ROOT, 'blog', '*.html'))):
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        if is_redirect(p) or is_noindex(p) or points_elsewhere(p):
            continue
        if rel == 'blog/index.html':
            front.append(rel)
        else:
            rest.append(rel)
    for p in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        if is_redirect(p) or is_noindex(p) or points_elsewhere(p):
            continue
        if os.path.basename(rel) == 'index.html' and rel.count('/') == 1:
            front.append(rel)
        else:
            rest.append(rel)
    return front, rest


def loc(rel):
    """The canonical form: a directory page is listed as the directory, matching its <link rel=canonical>."""
    if rel == 'index.html':
        return BASE
    if rel.endswith('/index.html'):
        return BASE + rel[:-len('index.html')]
    return BASE + rel


def urlset(entries):
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for rel, lm in entries:
        out.append('<url><loc>%s</loc><lastmod>%s</lastmod></url>' % (loc(rel), lm))
    out.append('</urlset>')
    return '\n'.join(out) + '\n'


def self_canonical(rel):
    """A sitemap must not list a page whose canonical points somewhere else.

    Google's 27 Dec 2026 mail named "Alternative page with proper canonical tag" as a reason pages
    are not indexed. A URL listed in a sitemap while its own <link rel=canonical> names another
    page is that exact case: the sitemap is promising a page the page itself disowns. Three
    chargers pages are the same product as their accessories twins and say so; they leave the
    sitemap and keep their canonical (main, 1 Jan 2027).
    """
    path = os.path.join(ROOT, rel)
    try:
        head = open(path, encoding='utf-8', errors='ignore').read(6000)
    except OSError:
        return False
    if 'http-equiv="refresh"' in head[:1500].lower():
        return False
    m = re.search(r'<link rel="canonical" href="([^"]+)"', head)
    if not m:
        return True
    return m.group(1).rstrip('/') == loc(rel).rstrip('/')


def main():
    front, rest = collect()
    dropped = [r for r in front + rest if not self_canonical(r)]
    front = [r for r in front if r not in dropped]
    rest = [r for r in rest if r not in dropped]
    if dropped:
        print('not in the sitemap (canonical points elsewhere):', ', '.join(dropped))
    assert not (set(front) & set(rest)), 'a URL may not be in both child sitemaps'
    # Google has never read this sitemap: its "last read" is empty while the file answers 200
    # with a valid urlset. One 1,438-URL child is the only shape it has ever been offered, so
    # the site is served as several smaller children instead: a different request, a different
    # chance of getting through. 300 URLs each keeps every file small and quick to fetch.
    CHUNK = 300
    files = {'sitemap-main.xml': [(r, lastmod(os.path.join(ROOT, r))) for r in front]}
    for i in range(0, len(rest), CHUNK):
        name = 'sitemap-2026-%d.xml' % (i // CHUNK + 1)
        files[name] = [(r, lastmod(os.path.join(ROOT, r))) for r in rest[i:i + CHUNK]]
    # a child from an older run must not linger in the folder and get listed or checked
    keep = set(files)
    for old in glob.glob(os.path.join(ROOT, 'sitemap-2026*.xml')):
        if os.path.basename(old) not in keep:
            os.remove(old)
    for name, rows in files.items():
        open(os.path.join(ROOT, name), 'w', encoding='utf-8').write(urlset(rows))
    # main, 25 Dec: one sitemap only. Google has never read any of the shapes it was offered
    # (four overlapping submissions, "Couldn't fetch", 0 discovered pages), and the product
    # pages are "unknown to Google" with "No referring sitemaps detected". So the index now
    # points at the flat sitemap-all.xml alone; the chunked children stay on disk for the HTML
    # sitemap page and the live checks, but Google is offered exactly one file.
    flat = [(r, lastmod(os.path.join(ROOT, r))) for r in front] + \
           [(r, lastmod(os.path.join(ROOT, r))) for r in rest]
    assert len(flat) == len(set(r for r, _ in flat)), 'a URL may not appear twice in the flat sitemap'
    assert flat, 'refusing to write an empty sitemap'
    open(os.path.join(ROOT, 'sitemap-all.xml'), 'w', encoding='utf-8').write(urlset(flat))
    # the index's lastmod is the newest lastmod inside what it lists, not the day we ran the
    # build: a lastmod that is always today is a lastmod Google learns to ignore
    # main, 28 Dec: four submissions, every one of them "Couldn't fetch", 36 of 1,524 pages
    # indexed. The index is offered as several small children now (300 URLs each, under the
    # 500 asked for) instead of one 202 KB file: a different request, and a failure in one
    # child no longer hides the rest. sitemap-all.xml stays on disk for the live checks.
    idx = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for name, rows in sorted(files.items()):
        idx.append('<sitemap><loc>%s%s</loc><lastmod>%s</lastmod></sitemap>'
                   % (BASE, name, max((lm for _, lm in rows), default=datetime.date.today().isoformat())))
    idx.append('</sitemapindex>')
    open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8').write('\n'.join(idx) + '\n')
    print('main %d · %d children · total %d URLs'
          % (len(files['sitemap-main.xml']), len(files),
             sum(len(v) for v in files.values())))


if __name__ == '__main__':
    main()
