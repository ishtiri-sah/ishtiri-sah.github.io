#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Put the store link in the row itself, next to the price and the day it was read.

A reader who arrives on a section index is one click from the shop, and today that click goes
through our product page first. The row already shows the model, the price and the read date;
this adds the store's own link to the same cell, so the price, its date and the way to buy sit
together and the reader knows what they are clicking before they click it.

The URL is never composed here: it is the one the product page itself links to with class="pbtn",
so the row can only point where that page already points.

    python3 build/add-row-buy-links.py [--apply]
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
ROW = re.compile(r'<tr[^>]*>.*?</tr>', re.S)
LINK = re.compile(r'<a href="([^"#]+\.html)"')
PBTN = re.compile(r'<a class="pbtn"[^>]*href="(https?://[^"]+)"')
PRICE_CELL = re.compile(r'(<(?:td|th)[^>]*(?:class="num"|data-label="السعر")[^>]*>)(.*?)(</(?:td|th)>)', re.S)


STORE_NAMES = (('2b.com.eg', '2B'), ('raneen.com', 'رنين'), ('btech.com', 'B.TECH'),
               ('samsung.com', 'سامسونج مصر'), ('fresh.com.eg', 'فريش'), ('lg.com', 'LG'))


def store_label(url):
    for host, name in STORE_NAMES:
        if host in url:
            return name
    return 'المتجر'


def store_url(target):
    try:
        t = open(target, encoding='utf-8', errors='replace').read()
    except OSError:
        return None
    m = PBTN.search(t)
    return m.group(1) if m else None


def main():
    changed_rows = 0
    pages = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', 'index.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        t = open(path, encoding='utf-8').read()
        orig = t
        t = re.sub(r'\s*<a class="rowbuy"[^>]*>[^<]*</a>', '', t)  # rewrite in place, same shape
        new = t
        n = 0
        for row in ROW.findall(t):
            if 'rowbuy' in row:
                continue
            link = LINK.search(row)
            if not link:
                continue
            target = os.path.normpath(os.path.join(os.path.dirname(path), link.group(1)))
            url = store_url(target)
            if not url:
                continue
            def add(m):
                return (m.group(1) + m.group(2) +
                        ' <a class="rowbuy" href="%s" target="_blank" rel="noopener">شوفه على %s</a>'
                        % (url, store_label(url)) +
                        m.group(3))
            fixed = PRICE_CELL.sub(add, row, count=1)
            if fixed != row:
                new = new.replace(row, fixed, 1)
                n += 1
        if new != orig:
            pages += 1
            changed_rows += n
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
    print('row buy links: %d rows across %d indexes%s'
          % (changed_rows, pages, '' if APPLY else ' [dry]'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
