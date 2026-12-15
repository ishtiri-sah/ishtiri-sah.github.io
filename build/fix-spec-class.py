#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Give every product page's spec table the `spec` class (fixed columns, full-row zebra).

A spec table is a .cmp table with no <thead>: it is the two-column "المواصفات المنشورة"
block. Comparison tables keep the header row and are left alone. Idempotent.

    python3 build/fix-spec-class.py [--apply]
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
PAT = re.compile(r'<table class="cmp"><tbody>')

changed = 0
scanned = 0
for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
    if os.path.basename(path) == 'index.html':
        continue
    scanned += 1
    page = open(path, encoding='utf-8').read()
    if 'class="cmp spec"' in page:
        continue
    new = PAT.sub('<table class="cmp spec"><tbody>', page)
    if new == page:
        continue
    changed += 1
    print(('fixed ' if APPLY else 'would fix ') + os.path.relpath(path, ROOT))
    if APPLY:
        open(path, 'w', encoding='utf-8').write(new)
print(f'{scanned} product pages scanned · {changed} spec tables without the spec class')
