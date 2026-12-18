#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The one command that regenerates everything derived and proves the site is consistent.

    python3 build/finish.py

Run it after any content change and before any push. It rewrites only derived output —
sitemaps, the home hero's numbers, the search index, the all-products page, the HTML sitemap —
then runs every gate. A hand-written number in index.html does not survive it: the hero is
written from the same page counter the sitemaps use, and check-hero fails if they ever differ.
"""
import os
import subprocess
import sys

STEPS = [
    ('sitemaps', ['build/build-sitemaps.py']),
    ('all-products page', ['build/build-all-products.py']),
    ('html sitemap', ['build/build-html-sitemap.py']),
    ('comps page', ['build/sync-comps.py']),
    ('guide price lines', ['build/add-guide-prices.py', '--apply']),
    ('index title claims', ['build/fix-index-claims.py', '--apply']),
    ('amazon on product pages', ['build/add-amazon-all.py', '--apply']),
    ('search index', ['build/build-search-index.py']),
    ('index read dates', ['build/hub-read-dates.py', '--apply']),
    ('section depth', ['build/section-depth.py', '--apply']),
    ('card dates', ['build/card-dates.py', '--apply']),
    ('page dates', ['build/page-dates.py', '--apply']),
    ('hero facts', ['build/fix-hero-facts.py', '--apply']),
    ('unavailable notices', ['build/mark-unavailable.py', '--apply']),
    ('home trust block', ['build/add-home-trust.py']),
    ('ga4 tag', ['build/ga-tag.py', '--apply']),
    ('indexnow ping', ['build/submit-indexnow.py']),
    ('model code direction', ['build/normalize-model-bidi.py']),
    # not a gate: an identical price block can be real, so this only reports
    ('duplicate price blocks', ['build/check-dup-prices.py']),
]
GATES = [
    ('hero + sitemap count', ['build/check-hero.py']),
    ('page shell + disclosure', ['build/check-shell.py']),
    ('one document per page', ['build/check-single-doc.py']),
    ('no throwaway paths', ['build/check-hardcoded-paths.py']),
    ('index title claims', ['build/check-index-claims.py']),
    ('no amazon prices', ['build/check-amazon-prices.py']),
    ('cards', ['build/check-cards.py']),
    ('page IDs', ['build/check-page-ids.py']),
    ('page dates', ['build/check-dates.py']),
    ('price dates', ['build/check-prices.py']),
    ('hub read dates', ['build/check-hub-dates.py']),
    ('models', ['build/check-models.py']),
]


def run(label, cmd):
    r = subprocess.run([sys.executable] + cmd, capture_output=True, text=True)
    tail = (r.stdout or r.stderr).strip().splitlines()
    print('%-22s %s' % (label, tail[-1] if tail else ('ok' if r.returncode == 0 else 'failed')))
    return r.returncode


def present(steps):
    """A gate another agent owns may not be in the tree yet; skip it until it lands."""
    out = []
    for label, cmd in steps:
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), cmd[0])
        if os.path.exists(path):
            out.append((label, cmd))
        else:
            print('%-22s not in the tree yet — skipped' % label)
    return out


def main():
    failed = [l for l, c in present(STEPS) if run(l, c) != 0]
    print('-' * 60)
    bad = [l for l, c in present(GATES) if run('gate: ' + l, c) != 0]
    if failed or bad:
        print('FAILED:', ', '.join(failed + bad))
        return 1
    print('site is consistent')
    return 0


if __name__ == '__main__':
    sys.exit(main())
