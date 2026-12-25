#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: no two pages may share a title, and none may share a description.

149 pages were titled alike in 58 groups: three Samsung A07 phones (128/4, 128/6, 256/8) all
said «سعر موبايل سمارت سامسونج جلاكسى A07 في مصر», and five pages carried no model at all.
Google picks one of a group and drops the rest, so the pages that differ only by their h1 were
competing with each other instead of being indexed.

A noindex page is not competing for a result, so redirect stubs are out of scope.

    python3 build/check-dup-meta.py     # exit 1 on a duplicate
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOINDEX = re.compile(r'<meta name="robots" content="[^"]*noindex')


def main():
    titles, descs = {}, {}
    twice = []
    for p in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        if rel.startswith(('build/', 'img/')):
            continue
        text = open(p, encoding='utf-8', errors='replace').read()
        if NOINDEX.search(text):
            continue
        # a page that declares another page as its canonical is not a competitor for that
        # description: it is the same product pointing at its own original (main, 25 Dec)
        c = re.search(r'<link rel="canonical" href="([^"]+)"', text)
        if c:
            here = 'https://ishtiri-sah.github.io/' + rel
            if c.group(1).rstrip('/') != here.rstrip('/'):
                continue
        m = re.search(r'<title>(.*?)</title>', text, re.S)
        if m:
            t = re.sub(r'\s+', ' ', m.group(1)).strip()
            titles.setdefault(t, []).append(rel)
        d = re.search(r'<meta name="description" content="([^"]*)"', text)
        if d:
            # an ampersand escaped twice reads «&amp;amp;» to the visitor. fix-dup-meta.py reads
            # the description back from the page, so this grew one layer per build until 25 Dec.
            if '&amp;amp;' in d.group(1):
                twice.append(rel)
            descs.setdefault(d.group(1).strip(), []).append(rel)

    faults = 0
    for rel in sorted(set(twice)):
        faults += 1
        print('description escaped twice: %s' % rel)
    for t, pages in titles.items():
        if len(pages) > 1:
            faults += 1
            print('title shared by %d pages: «%s» — %s' % (len(pages), t[:70], ', '.join(pages[:4])))
    for d, pages in descs.items():
        if len(pages) > 1:
            faults += 1
            print('description shared by %d pages: «%s» — %s' % (len(pages), d[:70], ', '.join(pages[:4])))
    print('%d pages checked · %d duplicate groups' % (len(titles), faults))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
