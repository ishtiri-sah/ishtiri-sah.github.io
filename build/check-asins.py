#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Refuse an Amazon product link the site cannot vouch for.

A search link (/s?k=) always lands on something related. A product link (/dp/ASIN) is a
promise about one exact model, and on 21 Dec one of them pointed at a different phone that
was also unavailable. So: a dp/ASIN may appear only when build/verified-asins.json records
its title, capacity and availability as read on amazon.eg itself, with the date of that read.

    python3 build/check-asins.py

Fails on: an ASIN on a page that is not in the file; an entry whose availability is
"unavailable". Warns on: an entry whose availability is not a clear "in stock"; a read older
than 30 days (price and stock move).
"""
import glob
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'build', 'data')
FILE = os.path.join(ROOT, 'build', 'verified-asins.json')
STALE_DAYS = 30
ASIN = re.compile(r'amazon\.[a-z.]{2,6}/(?:dp|gp/product)/([A-Z0-9]{10})')


def main():
    data = json.load(open(FILE, encoding='utf-8'))
    known = data.get('asins', {})
    now = datetime.now(timezone.utc)
    unknown, unavailable, warnings = [], [], []

    for entry, rec in sorted(known.items()):
        av = (rec.get('availability') or '').lower()
        if av == 'unavailable':
            unavailable.append((entry, rec.get('page', '?')))
        elif av != 'in stock':
            warnings.append('%s on %s: availability reads %r — re-read the page'
                            % (entry, rec.get('page', '?'), av))
        try:
            when = datetime.fromisoformat(rec['checked_at'])
        except Exception:
            warnings.append('%s: checked_at is missing or unreadable' % entry)
            continue
        if when.tzinfo is None:
            when = when.replace(tzinfo=timezone.utc)
        if now - when > timedelta(days=STALE_DAYS):
            warnings.append('%s on %s: last verified %s — older than %d days'
                            % (entry, rec.get('page', '?'), rec['checked_at'][:10], STALE_DAYS))

    pages = 0
    for path in glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True):
        if '/.git/' in path:
            continue
        text = open(path, encoding='utf-8', errors='ignore').read()
        hits = ASIN.findall(text)
        if not hits:
            continue
        pages += 1
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        for asin in sorted(set(hits)):
            if asin not in known:
                unknown.append((asin, rel))
            elif (known[asin].get('availability') or '').lower() == 'unavailable':
                unavailable.append((asin, rel))

    for asin, rel in unknown:
        print('FAIL %s: %s links a product page no verified read covers — add it to '
              'build/verified-asins.json after reading the title on amazon.eg, or put the '
              'page back on its search link' % (asin, rel))
    for asin, rel in unavailable:
        print('FAIL %s: %s links an ASIN recorded as unavailable — revert it to the search '
              'link (remove it from DIRECT in build/add-amazon-all.py and rerun with --apply)'
              % (asin, rel))
    for w in warnings:
        print('WARN ' + w)

    bad = len(unknown) + len(unavailable)
    if bad:
        print('amazon asins: %d asins verified, %d pages linked, %d faults'
              % (len(known), pages, bad))
        return 1
    print('amazon asins: %d asins verified, %d pages linked, 0 faults, %d warnings'
          % (len(known), pages, len(warnings)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
