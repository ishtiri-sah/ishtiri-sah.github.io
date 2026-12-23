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


def collect():
    front, rest = [], []
    for p in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        if rel == '404.html':
            continue
        if is_redirect(p) or is_noindex(p):
            continue
        if rel in FRONT or rel.startswith('cat-'):
            front.append(rel)
        else:
            rest.append(rel)
    for p in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        if is_redirect(p) or is_noindex(p):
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


def main():
    front, rest = collect()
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
    # the index's lastmod is the newest lastmod inside each child, not the day we ran the build:
    # a lastmod that is always today is a lastmod Google learns to ignore
    idx = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for name, rows in files.items():
        child = max((lm for _, lm in rows), default=datetime.date.today().isoformat())
        idx.append('<sitemap><loc>%s%s</loc><lastmod>%s</lastmod></sitemap>' % (BASE, name, child))
    idx.append('</sitemapindex>')
    open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8').write('\n'.join(idx) + '\n')
    print('main %d · %d children · total %d URLs'
          % (len(files['sitemap-main.xml']), len(files),
             sum(len(v) for v in files.values())))


if __name__ == '__main__':
    main()
