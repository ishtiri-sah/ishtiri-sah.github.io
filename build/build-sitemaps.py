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


def lastmod(path):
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
    files = {}
    for name, rels in (('sitemap-main.xml', front), ('sitemap-2026.xml', rest)):
        files[name] = [(r, lastmod(os.path.join(ROOT, r))) for r in rels]
        open(os.path.join(ROOT, name), 'w', encoding='utf-8').write(urlset(files[name]))
    stamp = datetime.date.today().isoformat()
    idx = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for name in files:
        idx.append('<sitemap><loc>%s%s</loc><lastmod>%s</lastmod></sitemap>' % (BASE, name, stamp))
    idx.append('</sitemapindex>')
    open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8').write('\n'.join(idx) + '\n')
    print('main %d · 2026 %d · total %d' % (len(files['sitemap-main.xml']),
                                           len(files['sitemap-2026.xml']),
                                           sum(len(v) for v in files.values())))


if __name__ == '__main__':
    main()
