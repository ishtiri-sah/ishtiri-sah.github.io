#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fail the build when a page repeats a section heading, or prints a folder slug as one.

Two faults, one family:

  1. prices/index.html carried 31 copies of <h2>home</h2>. section-products.py prepends a
     heading for each redirect-stub section it lists on the hub, and its replacement matched
     the marked block only — so every build added one more heading above the block it rewrote.
     A reader saw a stack of the same word; nothing on the page changed except the noise.
  2. the heading it wrote was the folder name, not the Arabic label, so the word «home» sat
     on an Arabic page.

The rule: one section, one heading, and the heading is the label a reader can read.

    python3 build/check-duplicate-headings.py
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = re.compile(r'<div class="sec-h"[^>]*>\s*<h2[^>]*>(.*?)</h2>', re.S)


def slugs():
    out = set()
    for d in glob.glob(os.path.join(ROOT, 'prices', '*')):
        if os.path.isdir(d):
            out.add(os.path.basename(d).lower())
    for d in glob.glob(os.path.join(ROOT, 'prices', '*', '*')):
        if os.path.isdir(d):
            out.add(os.path.basename(d).lower())
    return out


def main():
    known = slugs()
    faults = []
    checked = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        if os.sep + '.git' + os.sep in path:
            continue
        try:
            html = open(path, encoding='utf-8', errors='replace').read()
        except OSError:
            continue
        heads = [re.sub(r'\s+', ' ', x).strip() for x in H.findall(html)]
        if not heads:
            continue
        checked += 1
        rel = os.path.relpath(path, ROOT)
        seen = {}
        for t in heads:
            seen[t] = seen.get(t, 0) + 1
        for t, n in seen.items():
            if n > 1:
                faults.append('%s: the heading «%s» appears %d times' % (rel, t[:40], n))
        for t in seen:
            if t and t.lower() in known and all(ord(c) < 128 for c in t):
                faults.append('%s: the heading «%s» is a folder name, not a label' % (rel, t))
    print('duplicate headings: %d page(s) with a section heading, %d fault(s)' % (checked, len(faults)))
    for f in faults[:20]:
        print('  ' + f)
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
