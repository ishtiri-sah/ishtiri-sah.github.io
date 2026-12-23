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
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from markers import PROTECTED  # noqa: E402  the empty-cell marker is data, not punctuation


def normalize(s):
    """Prose dashes only. The empty-cell marker and its written name are protected."""
    spans = []

    def keep(m):
        spans.append(m.group(0))
        return '\ue000%d\ue001' % (len(spans) - 1)

    out = s
    for pattern in PROTECTED:
        out = pattern.sub(keep, out)
    out = out.replace(' — ', ' · ').replace('—', '،')
    for i, value in enumerate(spans):
        out = out.replace('\ue000%d\ue001' % i, value)
    return out


APPLY = '--apply' in sys.argv
changed = 0
for path in sorted(glob.glob('**/*.html', recursive=True)):
    s = open(path, encoding='utf-8').read()
    if '—' not in s:
        continue
    t = normalize(s)
    if t == s:
        continue
    if APPLY:
        open(path, 'w', encoding='utf-8').write(t)
    changed += 1
print('pages with a long dash rewritten: %d%s' % (changed, '' if APPLY else ' [dry]'))
