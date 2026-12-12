# -*- coding: utf-8 -*-
"""Rebuild sitemap.xml and sitemap-main.xml (identical bytes) from the files on disk.

Every .html file in the site root (except 404.html) plus every .html under prices/.
index.html maps to the root URL. lastmod is the date of the last git commit that
touched each file, so Google can tell new pages from old ones.

    python3 /tmp/site-internal/build/sitemap-build.py
"""
import os, subprocess, glob

import os as _os; ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
BASE = 'https://ishtiri-sah.github.io/'


def git_date(relpath):
    try:
        out = subprocess.check_output(
            ['git', 'log', '-1', '--format=%ad', '--date=short', '--', relpath],
            cwd=ROOT, text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:
        out = ''
    return out or '2026-12-09'


urls = []
for p in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
    name = os.path.basename(p)
    if name == '404.html':
        continue
    urls.append(('' if name == 'index.html' else name, name))
for p in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
    rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
    if rel.endswith('/index.html'):
        rel = rel[:-len('index.html')]
    urls.append((rel, os.path.relpath(p, ROOT).replace(os.sep, '/')))

seen, rows = set(), []
for url, rel in sorted(urls, key=lambda u: (u[0] != '', u[0])):
    if url in seen:
        continue
    seen.add(url)
    rows.append('<url><loc>%s%s</loc><lastmod>%s</lastmod></url>' % (BASE, url, git_date(rel)))

xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
       '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(rows) + '</urlset>\n')
# Three identical files, same bytes: /sitemap.xml, /sitemap-main.xml, /sitemap-2026.xml.
# Google failed to read /sitemap.xml, so Search Console is given /sitemap-main.xml instead.
# They must never diverge: always written together, from the same string.
for name in ('sitemap.xml', 'sitemap-main.xml', 'sitemap-2026.xml'):
    path = os.path.join(ROOT, name)
    old = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
    if old.strip() == xml.strip():
        print(name, 'unchanged', len(rows))
    else:
        open(path, 'w', encoding='utf-8').write(xml)
        print(name, 'written', len(rows))
print('total urls:', len(rows))
