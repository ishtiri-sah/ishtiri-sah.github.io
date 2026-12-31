#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page that was deleted or renamed takes the sitemaps with it, in the same run.

main, 31 Dec: `samsung-bottom-mount-freezer-344l.html` was deleted at c0cf008 and `sitemap-all.xml`
kept promising it for a day, because the sitemaps are written by the build and the deletion was a
targeted patch that never ran the build. Google was handed a URL that answers 404.

So this is the step every delete or rename runs before it exits: regenerate the sitemaps from the
tree, rebuild the human sitemap, and then run the gate that reads every promise back and faults on
a URL with no page behind it (and on a redirect stub, which answers 200 but is not a page).

    python3 build/after-move.py
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

STEPS = [
    ('sitemaps', ['build/build-sitemaps.py']),
    ('html sitemap', ['build/build-html-sitemap.py']),
    ('sitemap gate', ['build/check-sitemap-urls.py']),
]


def run():
    """Returns the labels that failed; empty means the sitemaps agree with the tree again."""
    bad = []
    for label, cmd in STEPS:
        r = subprocess.run([sys.executable] + cmd, cwd=ROOT, capture_output=True, text=True)
        tail = (r.stdout or r.stderr).strip().splitlines()
        print('after-move %-14s %s' % (label, tail[-1] if tail else ('ok' if r.returncode == 0 else 'failed')))
        if r.returncode != 0:
            bad.append(label)
    if bad:
        print('after-move: the sitemaps do not agree with the tree — fix this before the patch ends')
    return bad


if __name__ == '__main__':
    sys.exit(1 if run() else 0)
