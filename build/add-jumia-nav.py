#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One footer entry for the Jumia family, so its pages are not orphans.

A page nobody links to is a page Google never reads. The price pages stay the price pages: this
adds one anchor to the footer nav of every page, pointing at /jumia/. Idempotent.

    python3 build/add-jumia-nav.py [--apply]
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
ANCHOR = '<a href="/jumia/">جوميا</a>'
PAT = re.compile(r'(<a href="(?:\.\./)*sitemap\.html">خريطة الموقع</a>)')
done = 0
for path in glob.glob('*.html') + glob.glob('*/*.html') + glob.glob('*/*/*.html'):
    t = open(path, encoding='utf-8').read()
    if '/jumia/">جوميا</a>' in t or 'class="f"' not in t:
        continue
    new, n = PAT.subn(lambda m: m.group(1) + ' | ' + ANCHOR, t, count=1)
    if not n:
        continue
    done += 1
    if APPLY:
        open(path, 'w', encoding='utf-8').write(new)
print('jumia nav: %d page(s) %s' % (done, 'updated' if APPLY else 'would change'))
