#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate at the writer, not at the page.

Main, 23 Dec: a pass that rewrote dashes refilled 127 empty comparison cells with «،» on a
single build, and turned the written name of the marker into a comma. Repairing the pages each
time is the defect the gates exist to prevent, so this gate builds a sample cell, runs the
text pass over it, and reads the cell back. Then it checks the pages for the two symptoms.

  python3 build/check-cell-marker.py     # exits non-zero on any fault
"""
import glob
import importlib.util
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'build'))
from markers import EMPTY  # noqa: E402

spec = importlib.util.spec_from_file_location(
    'normalize_dashes', os.path.join(ROOT, 'build', 'normalize-dashes.py'))
nd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nd)

SAMPLE = ('<table><tbody><tr><td data-label="الضمان">%s</td>'
          '<td>سعر — عالي</td></tr></tbody></table>' % EMPTY)
EXPECT = ('<table><tbody><tr><td data-label="الضمان">%s</td>'
          '<td>سعر · عالي</td></tr></tbody></table>' % EMPTY)

faults = []
if nd.normalize(SAMPLE) != EXPECT:
    faults.append('the dash pass rewrites an empty cell: %r' % nd.normalize(SAMPLE))
if nd.normalize('الشرطة (%s) معناها' % EMPTY) != 'الشرطة (%s) معناها' % EMPTY:
    faults.append('the dash pass rewrites the written name of the marker')
if nd.normalize('نص—نص') != 'نص،نص':
    faults.append('the dash pass no longer turns a joined dash into a comma')

cells = re.compile(r'<t[dh][^>]*>\s*([^\s<]*)\s*</t[dh]>')
pages = 0
for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
    rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
    if rel.startswith(('build/', '.git/')):
        continue
    pages += 1
    text = open(path, encoding='utf-8').read()
    for m in cells.finditer(text):
        inner = m.group(1)
        if inner and inner != EMPTY and not re.search(r'[\w٠-٩]', inner) and inner != '#':
            faults.append('%s: a cell holds only %r' % (rel, inner))
    if 'الشرطة (،)' in text:
        faults.append('%s: the marker is written as a comma in prose' % rel)

if faults:
    print('cell marker: %d fault(s) over %d pages' % (len(faults), pages))
    for f in faults[:15]:
        print('  ' + f)
    sys.exit(1)
print('cell marker: the pass leaves %r alone, %d pages clean' % (EMPTY, pages))
