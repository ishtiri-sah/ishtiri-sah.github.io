#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a comparison-table cell holds a value or «—», never a lone punctuation mark.

Main, 23 Dec, after two cells in c88's comparison table rendered as a bare Arabic comma: a
reader sees a mark that means nothing, a screen reader reads it as punctuation, and the page
looks broken. The site's own convention for "the maker does not publish this" is «—», explained
by the note under the table.

    python3 build/check-table-cells.py
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLE = re.compile(r'<table class="cmp">[\s\S]*?</table>')
CELL = re.compile(r'<td[^>]*>([\s\S]*?)</td>')
MEANINGFUL = re.compile(r'[0-9A-Za-z\u0621-\u064A]')


def main():
    faults = []
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.startswith(('build/', '.git/')):
            continue
        text = open(path, encoding='utf-8', errors='replace').read()
        for table in TABLE.findall(text):
            for cell in CELL.findall(table):
                plain = re.sub(r'<[^>]+>', '', cell).strip()
                if plain in ('', '—', '-'):
                    continue
                if not MEANINGFUL.search(plain):
                    faults.append('%s: a table cell holds only %r' % (rel, plain[:12]))
                    break
    if faults:
        print('table cells: %d page(s) with a cell that holds no value' % len(faults))
        for f in faults[:10]:
            print('  ' + f)
        return 1
    print('table cells: every comparison cell holds a value or —')
    return 0


if __name__ == '__main__':
    sys.exit(main())
