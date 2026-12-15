#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The one command that regenerates everything derived and proves the site is consistent.

    python3 build/finish.py

Run it after any content change and before any push. It rewrites only derived output —
sitemaps, the home hero's numbers, the search index, the all-products page, the HTML sitemap —
then runs every gate. A hand-written number in index.html does not survive it: the hero is
written from the same page counter the sitemaps use, and check-hero fails if they ever differ.
"""
import subprocess
import sys

STEPS = [
    ('sitemaps', ['build/build-sitemaps.py']),
    ('all-products page', ['build/build-all-products.py']),
    ('html sitemap', ['build/build-html-sitemap.py']),
    ('search index', ['build/build-search-index.py']),
    ('index read dates', ['build/hub-read-dates.py', '--apply']),
    ('section depth', ['build/section-depth.py', '--apply']),
    ('card dates', ['build/card-dates.py', '--apply']),
    ('hero facts', ['build/fix-hero-facts.py', '--apply']),
]
GATES = [
    ('hero + sitemap count', ['build/check-hero.py']),
    ('cards', ['build/check-cards.py']),
    ('price dates', ['build/check-prices.py']),
]


def run(label, cmd):
    r = subprocess.run([sys.executable] + cmd, capture_output=True, text=True)
    tail = (r.stdout or r.stderr).strip().splitlines()
    print('%-22s %s' % (label, tail[-1] if tail else ('ok' if r.returncode == 0 else 'failed')))
    return r.returncode


def main():
    failed = [l for l, c in STEPS if run(l, c) != 0]
    print('-' * 60)
    bad = [l for l, c in GATES if run('gate: ' + l, c) != 0]
    if failed or bad:
        print('FAILED:', ', '.join(failed + bad))
        return 1
    print('site is consistent')
    return 0


if __name__ == '__main__':
    sys.exit(main())
