#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Take the long dash out of the site's text.

«—» reads as a print habit, not a shop's voice, and it showed up in price boxes, hub intros and
product prose. Every spaced long dash becomes «·» (a separator that keeps the two halves apart),
and a long dash with no spaces becomes «،» (it was standing in for a comma).

Idempotent: a file with no long dash is left untouched, so a second run writes nothing.
Run from the repo root: python3 build/normalize-dashes.py [--apply]
"""
import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
changed = 0
for path in sorted(glob.glob('**/*.html', recursive=True)):
    s = open(path, encoding='utf-8').read()
    if '—' not in s:
        continue
    t = s.replace(' — ', ' · ').replace('—', '،')
    if t == s:
        continue
    if APPLY:
        open(path, 'w', encoding='utf-8').write(t)
    changed += 1
print('pages with a long dash rewritten: %d%s' % (changed, '' if APPLY else ' [dry]'))
