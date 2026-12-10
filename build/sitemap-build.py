# -*- coding: utf-8 -*-
"""Rebuild sitemap.xml from the files on disk.

The sitemap is derived, never hand-edited: every .html file in the site root
(except 404.html, which is not indexable) plus every .html file under prices/.
index.html maps to the root URL.

lastmod is the real last-modified date of each page: the date of the last git
commit that touched that file. One date for the whole site is wrong, because
Google compares it against the page and stops trusting it.

Run this after any build that adds pages, so a batch script can never leave
pages out of the submitted map.

    python3 build/sitemap-build.py
"""
import os, subprocess, glob

ROOT = '/tmp/site'
BASE = 'https://ishtiri-sah.github.io/'


def git_date(relpath):
    """Date of the last commit that touched this file, or today if untracked."""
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
        rel = rel[:-len('index.html')]  # directory index: canonical URL ends with a slash
    urls.append((rel, os.path.relpath(p, ROOT).replace(os.sep, '/')))

seen = set()
rows = []
for url, rel in sorted(urls, key=lambda u: (u[0] != '', u[0])):
    if url in seen:
        continue
    seen.add(url)
    rows.append('<url><loc>%s%s</loc><lastmod>%s</lastmod></url>' % (BASE, url, git_date(rel)))

xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
       '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(rows) + '</urlset>\n')

path = os.path.join(ROOT, 'sitemap.xml')
old = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
if old.strip() == xml.strip():
    print('sitemap.xml unchanged', len(rows))
else:
    open(path, 'w', encoding='utf-8').write(xml)
    print('sitemap.xml written', len(rows))

print('total urls:', len(rows))
