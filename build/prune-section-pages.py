#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Delete a section page whose product is no longer in the section's data.

The generators only write: a row removed from the data left its page on the site as an orphan
carrying the price of a product that no longer exists. One power bank had to be deleted by hand
on 21 Dec. This is the step that makes an exclusion actually remove the page.

Every entry names the data file and the folder its pages live in; the slugs come from the data,
so a page is deleted only when its own section's data no longer lists it.

    python3 build/prune-section-pages.py [--apply]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
SECTIONS = [
    ('build/data/accessories-raneen.json', 'prices/accessories'),
    # only the folders the Raneen generator writes: prices/watches/*.html at the top level are
    # the five 2B watches and belong to a different data file
    ('build/data/watches-raneen.json', 'prices/watches/men'),
    ('build/data/watches-raneen.json', 'prices/watches/women'),
    ('build/data/watches-raneen.json', 'prices/watches/smart'),
]


def slugs_from(path):
    data = json.load(open(os.path.join(ROOT, path), encoding='utf-8'))
    rows = data['rows'] if isinstance(data, dict) else data
    return {r['slug'] for r in rows if r.get('slug')}


def main():
    removed = 0
    for data_file, folder in SECTIONS:
        src = os.path.join(ROOT, data_file)
        if not os.path.exists(src):
            print('%s: no data file, skipped' % folder)
            continue
        keep = slugs_from(data_file)
        if not keep:
            print('%s: data has no slugs, nothing pruned' % folder)
            continue
        base = os.path.join(ROOT, folder)
        for dirpath, _, files in os.walk(base):
            for name in files:
                if not name.endswith('.html') or name == 'index.html':
                    continue
                if name[:-len('.html')] in keep:
                    continue
                path = os.path.join(dirpath, name)
                rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
                print('prune %s (not in %s)' % (rel, data_file))
                removed += 1
                if APPLY:
                    os.remove(path)
    print('pruned %d page(s)%s' % (removed, '' if APPLY else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
