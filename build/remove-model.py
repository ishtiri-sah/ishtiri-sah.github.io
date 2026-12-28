#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A model that leaves the store leaves the site completely.

main, 28 Dec: a refresh patch that drops a dead model broke four gates at once, because the
model is referenced from five places: its own page, its section data file, the section index
row, the brand sub-index, and articles/sitemap pages that link to it. Removing it from one
place and not the others is what turns a correct deletion into a red build.

Two modes:
  --slug SLUG [--apply]   remove one model everywhere
  --sweep [--apply]       remove every row/link that points at a page which no longer exists
                          (this is the safety net for any patch that deletes pages)

    python3 build/remove-model.py --sweep            # report only
    python3 build/remove-model.py --sweep --apply
    python3 build/remove-model.py --slug lg-mh8265-42-2b --apply
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
SLUG = None
if '--slug' in sys.argv:
    SLUG = sys.argv[sys.argv.index('--slug') + 1]
SWEEP = '--sweep' in sys.argv

HREF = re.compile(r'href="([^"#?]+\.html)[^"]*"')
# an element that wraps a single row of a list or a table
WRAP = ('<li', '<tr')


def page_for(slug):
    hits = [p for p in glob.glob('prices/*/%s.html' % slug) + glob.glob('prices/*/*/%s.html' % slug)]
    return hits[0] if hits else None


def all_pages():
    return [p for p in glob.glob('**/*.html', recursive=True) if '/.git/' not in p]


def dead_targets():
    """a link target that is missing both where the page points and anywhere else in the tree"""
    on_disk = set()
    for p in all_pages():
        on_disk.add(os.path.basename(p))
    dead = set()
    for p in all_pages():
        base = os.path.dirname(p)
        try:
            s = open(p, encoding='utf-8').read()
        except OSError:
            continue
        for href in HREF.findall(s):
            if href.startswith(('http://', 'https://', '//', 'mailto:')):
                continue
            target = os.path.normpath(os.path.join(base, href))
            name = os.path.basename(target)
            if not os.path.exists(target) and name not in on_disk:
                dead.add(name)
    return dead


def drop_rows(text, needles):
    """remove the row/list-item that carries any needle, then any bare anchor left behind"""
    if not needles:
        return text
    for n in needles:
        pat_row = re.compile(r'<(li|tr)[^>]*>(?:(?!</\1>).)*?%s(?:(?!</\1>).)*?</\1>' % re.escape(n), re.S)
        text = pat_row.sub('', text)
        pat_a = re.compile(r'<a [^>]*%s[^>]*>(?:(?!</a>).)*?</a>' % re.escape(n), re.S)
        text = pat_a.sub('', text)
    return re.sub(r'\n{3,}', '\n\n', text)


def drop_empty_brand_pages(apply):
    """a brand sub-index with no product left is deleted, and its own links go with it"""
    gone = []
    for idx in glob.glob('prices/*/*/index.html'):
        s = open(idx, encoding='utf-8').read()
        base = os.path.dirname(idx)
        live = []
        for h in HREF.findall(s):
            if h.startswith(('http://', 'https://', '//', 'mailto:', '/')):
                continue
            t = os.path.normpath(os.path.join(base, h))
            if t == os.path.normpath(idx) or not os.path.exists(t):
                continue
            # a product page, not another index
            if os.path.basename(t) != 'index.html':
                live.append(t)
        if not live:
            gone.append(idx)
    return gone


def main():
    if not SLUG and not SWEEP:
        print('remove-model: pass --slug SLUG or --sweep')
        return 2
    needles = set()
    removed_pages = []
    if SLUG:
        page = page_for(SLUG)
        if page:
            removed_pages.append(page)
        needles.add(SLUG)
    if SWEEP:
        needles |= dead_targets()

    touched = []
    for p in all_pages():
        try:
            s = open(p, encoding='utf-8').read()
        except OSError:
            continue
        new = drop_rows(s, needles)
        if new != s:
            touched.append(p)
            if APPLY:
                open(p, 'w', encoding='utf-8').write(new)

    for page in removed_pages:
        if APPLY and os.path.exists(page):
            os.remove(page)
            print('removed page', page)

    if SLUG:
        for f in glob.glob('build/data/section-*.json'):
            try:
                d = json.load(open(f, encoding='utf-8'))
            except ValueError:
                continue
            if not isinstance(d, list):
                continue
            keep = [r for r in d if isinstance(r, dict) and r.get('slug') != SLUG]
            if len(keep) != len(d):
                if APPLY:
                    json.dump(keep, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
                print('section data: %s lost %d record(s)' % (f, len(d) - len(keep)))

    empty = drop_empty_brand_pages(APPLY)
    for e in empty:
        print('empty brand page', e, '(delete it in the same patch)' if not APPLY else '')
        if APPLY and os.path.exists(e):
            os.remove(e)

    print('remove-model: %d page(s) %s' % (len(touched), 'cleaned' if APPLY else 'to clean'))
    for t in touched[:12]:
        print(' ', t)
    return 0


if __name__ == '__main__':
    sys.exit(main())
