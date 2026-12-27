#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A table row that opens with a cell, and a close tag with nothing to close.

Main, 23 Dec: 219 pages carry a markup fault that close-open-tags.py cannot repair by adding a
closer, because the fault is the other way round — 211 rows that begin with <th>/<td> and never
open a <tr>, and 397 </div> (plus one </article>) that close something already closed.

Both are fixed at the cause, not papered over: a row gets its <tr>, and an extra closer goes. The
browser already does both of these silently, so the proof of a correct repair is that the page
renders exactly as it did — main's condition: «قبل أي حذف، صوّر الصفحة قبل وبعد، ولو فيه أي فرق في
الرندر غير إصلاح الماركب، ارجع.» verify-markup-fix.py takes the two pictures.

    python3 build/fix-markup-faults.py [--apply | --check]
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from importlib import util as _util  # noqa: E402

_spec = _util.spec_from_file_location('co', os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                         'close-open-tags.py'))
co = _util.module_from_spec(_spec)
_spec.loader.exec_module(co)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
CHECK = '--check' in sys.argv
ONLY = set()
if '--only' in sys.argv:
    for a in sys.argv[sys.argv.index('--only') + 1:]:
        if a.startswith('--'):
            break
        ONLY.add(a)
TAG = re.compile(r'<(/?)([a-zA-Z][a-zA-Z0-9]*)([^>]*?)(/?)>')
CELL = {'td', 'th'}


def row_repairs(h):
    """[(insert_at, '<tr>')] for every cell that starts a row nobody opened."""
    masked = co._masked(h)
    out = []
    row_open = False
    for m in TAG.finditer(masked):
        closing, name = m.group(1), m.group(2).lower()
        if name == 'tr':
            row_open = not closing
        elif name in CELL and not closing and not row_open:
            out.append(m.start())
            row_open = True
    return out


def main():
    pages = 0
    rows = strays = 0
    for p in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        if rel.startswith(('build/', '.git/')):
            continue
        if ONLY and rel not in ONLY:
            continue
        h = open(p, encoding='utf-8').read()
        faults = co.faults(h)
        if not faults:
            continue
        edits = []          # (position, length_to_delete, text_to_insert)
        for at, miss in faults:
            if miss and miss[0].startswith('(stray'):
                m = TAG.match(h, at)
                if not m or m.group(2).lower() in CELL:
                    continue        # a stray </tr> is fixed by opening its row, below
                edits.append((at, m.end() - at, ''))
                strays += 1
        for at in row_repairs(h):
            edits.append((at, 0, '<tr>'))
            rows += 1
        if not edits:
            continue
        pages += 1
        print(('fixing %-3d edit(s) in ' % len(edits)) + rel)
        for at, cut, text in sorted(edits, reverse=True):
            h = h[:at] + text + h[at + cut:]
        if co.faults(h):
            print('SKIPPED %s: still unbalanced after the repair' % rel)
            pages -= 1
            continue
        if APPLY:
            open(p, 'w', encoding='utf-8').write(h)
    print('markup faults: %d page(s), %d row(s) opened, %d stray closer(s) removed%s'
          % (pages, rows, strays, '' if APPLY else ' (dry run)'))
    if CHECK:
        return 1 if pages else 0
    return 0


if __name__ == '__main__':
    sys.exit(main())
