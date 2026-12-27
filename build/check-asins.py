#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Refuse an Amazon product link the site cannot vouch for.

A search link (/s?k=) lands on something related, which is honest. A product link (/dp/ASIN)
is a promise about one exact model. On 21 Dec one of them pointed at a different phone that
was also unavailable, so a dp link now needs a record in build/verified-asins.json, written
from amazon.eg itself.

Three states:
  verified-available    the title and stock were read and it is purchasable -> the link stays
  verified-unavailable  it was read and nobody can buy it -> FAIL, the card goes back to a
                        search link (remove it from DIRECT in build/fix-amazon-blocks.py and
                        build/add-amazon-all.py, then rerun with --apply)
  unverified            linked but the read did not settle it -> WARNING, and a FAILURE once
                        checked_at is more than 7 days old

A verified read older than 30 days warns: price and stock move.

    python3 build/check-asins.py
"""
import glob
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.path.join(ROOT, 'build', 'verified-asins.json')
STALE_DAYS = 30
UNVERIFIED_GRACE_DAYS = 7
ASIN = re.compile(r'amazon\.[a-z.]{2,6}/(?:dp|gp/product)/([A-Z0-9]{10})')


def when_of(rec):
    try:
        w = datetime.fromisoformat(rec.get('checked_at', ''))
    except Exception:
        return None
    return w if w.tzinfo else w.replace(tzinfo=timezone.utc)


def main():
    data = json.load(open(FILE, encoding='utf-8'))
    known = data.get('asins', {})
    now = datetime.now(timezone.utc)
    unknown, unavailable, warnings = [], [], []

    # what the site actually links comes first: a record for an ASIN nobody links is history,
    # not a fault
    linked = {}
    for path in glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True):
        if '/.git/' in path:
            continue
        text = open(path, encoding='utf-8', errors='ignore').read()
        hits = ASIN.findall(text)
        if not hits:
            continue
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        for asin in set(hits):
            linked.setdefault(asin, []).append(rel)

    for asin, rec in sorted(known.items()):
        st = (rec.get('status') or 'unverified').lower()
        page = rec.get('page') or '?'
        w = when_of(rec)
        on_site = asin in linked
        if w is None:
            warnings.append('%s on %s: checked_at missing or unreadable' % (asin, page))
            continue
        age = now - w
        if st == 'verified-unavailable':
            if on_site:
                unavailable.append((asin, ', '.join(linked[asin])))
        elif st == 'unverified' and on_site:
            if age > timedelta(days=UNVERIFIED_GRACE_DAYS):
                unavailable.append((asin, ', '.join(linked[asin]) +
                                    ' (unverified for %d days)' % age.days))
            else:
                warnings.append('%s on %s: unverified, %d day(s) left before this becomes a '
                                'failure — read its title and stock on amazon.eg'
                                % (asin, page, UNVERIFIED_GRACE_DAYS - age.days))
        elif st == 'verified-available' and age > timedelta(days=STALE_DAYS):
            warnings.append('%s on %s: last verified %s — older than %d days'
                            % (asin, page, rec.get('checked_at', '')[:10], STALE_DAYS))

    for asin, rels in sorted(linked.items()):
        if asin not in known:
            for rel in rels:
                unknown.append((asin, rel))

    pages = len({r for rels in linked.values() for r in rels})

    bad = len(unknown) + len(unavailable)
    states = {}
    for rec in known.values():
        s = (rec.get('status') or 'unverified').lower()
        states[s] = states.get(s, 0) + 1
    if bad:
        print('amazon asins: %d verified-available, %d verified-unavailable, %d unverified · '
              '%d pages linked · %d faults · %d warnings'
              % (states.get('verified-available', 0), states.get('verified-unavailable', 0),
                 states.get('unverified', 0), pages, bad, len(warnings)))
        return 1
    print('amazon asins: %d verified-available, %d verified-unavailable, %d unverified · '
          '%d pages linked · 0 faults · %d warnings'
          % (states.get('verified-available', 0), states.get('verified-unavailable', 0),
             states.get('unverified', 0), pages, len(warnings)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
