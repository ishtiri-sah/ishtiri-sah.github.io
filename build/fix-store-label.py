#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The store named on a page is the store the price was read from, and the button goes there.

main, 31 Dec: 144 pages said «السعر على 2B» while the read log says the number came from رنين and the
button already went to raneen.com — so the label was the lie, not the link. A price attributed to
the wrong shop is worse than no price: the reader compares 2B's price to 2B's page and finds another
number.

The log is the record. This reads the page's newest row in build/data/price-history.jsonl and makes
the page say what that row says: the store name on the label, on the source line, on the button, and
the button's href when it points somewhere else.

    python3 build/fix-store-label.py            # report only
    python3 build/fix-store-label.py --apply
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv

LABEL = re.compile(r'(class="plab">السعر على )(?:آخر سعر مقروء على )?([^<]*)')
PSRC = re.compile(r'(class="psrc">)([^<·]*)·')
BTN = re.compile(r'<a class="pbtn" href="([^"]+)"([^>]*)>([^<]*)</a>')

# how each store is written on a page, and the host its product link lives on
STORES = {
    'رنين': ('رنين', 'raneen.com'),
    'raneen': ('رنين', 'raneen.com'),
    '2b': ('2B', '2b.com.eg'),
    '2B': ('2B', '2b.com.eg'),
    'سامسونج مصر': ('سامسونج مصر', 'samsung.com'),
    'متجر سامسونج مصر': ('سامسونج مصر', 'samsung.com'),
    'samsung': ('سامسونج مصر', 'samsung.com'),
    'btech': ('btech', 'btech.com'),
    'نون': ('نون', 'noon.com'),
}


def store_of(name):
    if not name:
        return None
    key = name.strip()
    for k, v in STORES.items():
        if k.lower() == key.lower():
            return v
    return None


def newest_by_page():
    out = {}
    for line in open(os.path.join(ROOT, 'build', 'data', 'price-history.jsonl'), encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        page = r.get('page')
        if not page:
            continue
        prev = out.get(page)
        if prev is None or (r.get('read_at') or '') >= (prev.get('read_at') or ''):
            out[page] = r
    return out


def main():
    log = newest_by_page()
    fixed = mismatched = 0
    skipped = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        if path.endswith('index.html'):
            continue
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        rec = log.get(rel)
        if not rec:
            continue
        store = store_of(rec.get('store'))
        if not store:
            continue
        want_label, want_host = store
        text = open(path, encoding='utf-8').read()
        lab = LABEL.search(text)
        if not lab:
            continue
        have = lab.group(2).strip()
        btn = BTN.search(text)
        src = (rec.get('source') or '').strip()
        url_ok = bool(btn) and want_host in btn.group(1)
        label_ok = have == want_label
        if label_ok and url_ok:
            continue
        if not label_ok:
            mismatched += 1
        new = text
        if not label_ok:
            new = LABEL.sub(lambda m: m.group(1) + want_label, new, count=1)
            new = PSRC.sub(lambda m: m.group(1) + want_label + ' ·', new, count=1)
        if not url_ok and src and want_host in src:
            if btn:
                new = BTN.sub(lambda m: '<a class="pbtn" href="%s"%s>شوف المنتج على %s</a>'
                              % (src, m.group(2), want_label), new, count=1)
            else:
                # no button at all: the box ends before the closing tag, put one there
                new = re.sub(r'(<p class="psrc">.*?</p>)(</div>)',
                             lambda m: m.group(1) + '<a class="pbtn" href="%s" target="_blank" '
                             'rel="noopener">شوف المنتج على %s</a>' % (src, want_label) + m.group(2),
                             new, count=1, flags=re.S)
        elif not url_ok:
            skipped.append('%s: log says %s but the record has no link for it' % (rel, want_label))
            continue
        if new != text:
            fixed += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
    for s in skipped[:10]:
        print('SKIP ' + s)
    print('store label: %d page(s) %s · %d had the wrong store name · %d with no link in the record'
          % (fixed, 'rewritten' if APPLY else 'to rewrite', mismatched, len(skipped)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
