#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every product page gets a link from its own section index, and every section shows its comparisons.

A product page that its own section index does not list is reachable only through sitemap.html and
the sitemap — and the sitemap is not a link graph, so Google has no reason to crawl it. This adds a
plain list of the pages the index table left out, plus up to three comparison pages whose products
live in that section, using each target page's own h1 as the link text. Nothing is invented: the
title comes from the page, the section comes from the folder, the comparison link comes from the
comparison page's own links.

Idempotent: the block lives between markers and is rewritten in place.
Run from the repo root: python3 build/section-more-links.py [--apply]
"""
import glob
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
OPEN, CLOSE = '<!--more-links-->', '<!--/more-links-->'


def title_of(path):
    s = open(path, encoding='utf-8', errors='ignore').read()
    h1 = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)
    t = re.sub('<[^>]+>', '', h1.group(1)) if h1 else ''
    if not t:
        m = re.search(r'<title>(.*?)</title>', s, re.S)
        t = m.group(1) if m else os.path.basename(path)
    return html.unescape(t.split('|')[0]).strip()


def is_stub(path):
    head = open(path, encoding='utf-8', errors='ignore').read()[:1200]
    return 'http-equiv="refresh"' in head


def links_in(s):
    return set(re.findall(r'href="([^"#?]+)"', s))


# which section each product page belongs to, and which comparisons cover that section
prod_sections = {}
for p in glob.glob('prices/**/*.html', recursive=True):
    if os.path.basename(p) == 'index.html' or is_stub(p):
        continue
    prod_sections[p] = os.path.dirname(p)

guides = {}
for p in sorted(glob.glob('p*.html')):
    if is_stub(p):
        continue
    ls = links_in(open(p, encoding='utf-8', errors='ignore').read())
    secs = {os.path.dirname(x) for x in prod_sections if os.path.basename(x) in ls}
    if secs:
        guides[p] = secs

comp_links = {}
for p in sorted(glob.glob('c*.html')):
    if is_stub(p):
        continue
    comp_links[p] = links_in(open(p, encoding='utf-8', errors='ignore').read())

changed = 0
for idx in sorted(glob.glob('prices/**/index.html', recursive=True)):
    d = os.path.dirname(idx)
    if d == 'prices':
        continue
    sibs = sorted(p for p, sec in prod_sections.items() if sec == d)
    if not sibs:
        continue
    s = open(idx, encoding='utf-8').read()
    if OPEN in s:  # measure the page as it is without our own block, or the block removes itself
        i0, j0 = s.find(OPEN), s.find(CLOSE) + len(CLOSE)
        if s[j0:j0 + 1] == '\n':
            j0 += 1
        s = s[:i0] + s[j0:]
    have = links_in(s)
    missing = [p for p in sibs if os.path.basename(p) not in have]
    gds = sorted(g for g, secs in guides.items() if d in secs and g not in have)[:2]
    comps = [c for c, ls in comp_links.items()
             if any(os.path.basename(p) in ls for p in sibs) and c not in have]
    comps = sorted(comps, key=lambda c: -sum(1 for p in sibs if os.path.basename(p) in comp_links[c]))[:3]
    if not missing and not comps and not gds:
        before = open(idx, encoding='utf-8').read()
        if s != before:
            if APPLY:
                open(idx, 'w', encoding='utf-8').write(s)
            print('  ', idx)
            changed += 1
        continue
    parts = ['<div class="wrap" id="more">']
    if missing:
        parts.append('<div class="sec-h"><h2>باقي موديلات القسم</h2></div>')
        parts.append('<p class="note">%d موديل في القسم مش في الجدول فوق، وكل واحد بسعره وتاريخ قرايته:</p>'
                     % len(missing))
        parts.append('<ul>' + ''.join(
            '<li><a href="%s">%s</a></li>' % (os.path.basename(p), title_of(p)) for p in missing) + '</ul>')
    if gds:
        parts.append('<div class="sec-h"><h2>دليل شراء القسم</h2></div>')
        parts.append('<ul>' + ''.join('<li><a href="../../%s">%s</a></li>' % (g, title_of(g)) for g in gds) + '</ul>')
    if comps:
        parts.append('<div class="sec-h"><h2>مقارنات في القسم ده</h2></div>')
        parts.append('<ul>' + ''.join('<li><a href="../../%s">%s</a></li>' % (c, title_of(c)) for c in comps) + '</ul>')
    parts.append('</div>')
    block = OPEN + ''.join(parts) + CLOSE
    i = s.find('<footer class="f">')
    if i < 0:
        continue
    s = s[:i] + block + '\n' + s[i:]
    before = open(idx, encoding='utf-8').read()
    if s == before:
        continue
    print('  ', idx)
    if APPLY:
        open(idx, 'w', encoding='utf-8').write(s)
    changed += 1

print('section indexes updated: %d%s' % (changed, '' if APPLY else ' [dry]'))
