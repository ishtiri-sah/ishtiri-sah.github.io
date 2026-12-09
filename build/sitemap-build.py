# -*- coding: utf-8 -*-
"""Rebuild sitemap.xml and sitemap-2026.xml from the files on disk.

The sitemap is derived, never hand-edited: every .html file in the site root
(except 404.html, which is not indexable) plus every .html file under prices/.
index.html maps to the root URL. Run this after any build that adds pages, so a
batch script can never leave pages out of the submitted maps.

    python3 build/sitemap-build.py [lastmod]
"""
import os, sys, glob

ROOT = '/tmp/site'
BASE = 'https://ishtiri-sah.github.io/'
LASTMOD = sys.argv[1] if len(sys.argv) > 1 else '2026-12-09'

urls = []
for p in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
    name = os.path.basename(p)
    if name == '404.html':
        continue
    urls.append('' if name == 'index.html' else name)
for p in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
    rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
    if rel.endswith('/index.html'):
        rel = rel[:-len('index.html')]  # directory index: canonical URL ends with a slash
    urls.append(rel)

urls = sorted(set(urls), key=lambda u: (u != '', u))
body = ''.join('<url><loc>%s%s</loc><lastmod>%s</lastmod></url>' % (BASE, u, LASTMOD) for u in urls)
xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
       '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + body + '</urlset>\n')

for name in ('sitemap.xml', 'sitemap-2026.xml'):
    path = os.path.join(ROOT, name)
    old = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
    if old.strip() == xml.strip():
        print(name, 'unchanged', len(urls))
        continue
    open(path, 'w', encoding='utf-8').write(xml)
    print(name, 'written', len(urls))

print('total urls:', len(urls))
