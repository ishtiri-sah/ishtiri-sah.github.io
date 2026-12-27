#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Add page entries to search-index.json for pages this task publishes.

build/search-index.py used to derive the JSON from a `var idx=[...]` array inside
index.html. The home page no longer carries that array, so that script now exits with
"search index not found" — and the header search reads search-index.json only.

This script keeps search-index.json correct without touching index.html: for each page
path it takes the page's own <title> and meta description (the same two fields the old
array carried: t = title, k = title + description) and appends the entry unless the URL
is already listed. Idempotent, so it is safe to re-run after every batch.

    python3 build/add-search-entries.py prices/mobiles/infinix-note-edge-2b.html ...
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(ROOT, 'search-index.json')


def entry_for(rel):
    h = open(os.path.join(ROOT, rel), encoding='utf-8').read()
    title = html.unescape(re.findall(r'<title>(.*?)</title>', h)[0]).strip()
    desc = re.findall(r'<meta name="description" content="(.*?)"', h)
    desc = html.unescape(desc[0]).strip() if desc else ''
    return {'t': title, 'u': rel, 'k': (title + ' ' + desc).strip()}


def main():
    pages = [p for p in sys.argv[1:] if p.endswith('.html')]
    if not pages:
        sys.exit('usage: build/add-search-entries.py <page.html> ...')
    data = json.load(open(IDX, encoding='utf-8'))
    at = {e['u']: i for i, e in enumerate(data)}
    added = updated = 0
    for rel in pages:
        if rel in at:
            # main, 23 Dec: c55 was rebuilt and the search still offered its old title. An entry
            # that exists is not automatically right, so a page named here is refreshed.
            new = entry_for(rel)
            if data[at[rel]] != new:
                data[at[rel]] = new
                updated += 1
            continue
        data.append(entry_for(rel))
        at[rel] = len(data) - 1
        added += 1
    if added or updated:
        json.dump(data, open(IDX, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'search-index.json: {added} added, {updated} refreshed, {len(data)} entries')


if __name__ == '__main__':
    main()
