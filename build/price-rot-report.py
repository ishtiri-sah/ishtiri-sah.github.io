#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Which product pages are showing a price nobody has re-read in a while.

Main, 1 Jan 2027: the Monday wake stops reading prices — reading belongs to another agent — but a
stale price on the page is still our fault, so the wake lists the rot instead of hiding it: every
page whose newest logged read is older than 14 days, oldest first.

Read-only. It never edits a page, never reads a store, and never writes to price-history.

    python3 build/price-rot-report.py [--days 14] [--limit 40]
"""
import datetime
import json
import sys

SRC = 'build/data/price-history.jsonl'
MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
          'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}


def parse(s):
    s = (s or '').strip()
    if not s:
        return None
    try:
        return datetime.date.fromisoformat(s[:10])
    except ValueError:
        pass
    parts = s.replace('،', ' ').split()
    for i in range(len(parts) - 2):
        if parts[i].isdigit() and parts[i + 1] in MONTHS and parts[i + 2].isdigit():
            return datetime.date(int(parts[i + 2]), MONTHS[parts[i + 1]], int(parts[i]))
    return None


def main():
    days = 14
    limit = 40
    argv = sys.argv[1:]
    if '--days' in argv:
        days = int(argv[argv.index('--days') + 1])
    if '--limit' in argv:
        limit = int(argv[argv.index('--limit') + 1])
    newest = {}
    for line in open(SRC, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if row.get('available') is False:
            continue
        d = parse(row.get('read_at'))
        if not d:
            continue
        page = row.get('page') or ''
        if page and (page not in newest or d > newest[page][0]):
            newest[page] = (d, row.get('price'), row.get('store'))
    today = datetime.date.today()
    rot = sorted(((today - d).days, page, d, price) for page, (d, price, _) in newest.items()
                 if (today - d).days > days)
    print('price rot: %d pages with a dated price · %d older than %d days'
          % (len(newest), len(rot), days))
    if rot:
        print('oldest first (days old | read on | price | page):')
        for age, page, d, price in rot[:limit]:
            print('%4d | %s | %s | %s' % (age, d.isoformat(), price, page))
        if len(rot) > limit:
            print('... and %d more' % (len(rot) - limit))
    return 0


if __name__ == '__main__':
    sys.exit(main())
