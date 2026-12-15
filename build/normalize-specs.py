#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Normalize spec-table values: Arabic warranty wording and Arabic spelling.

Rules (site-wide, agreed with the owner):
  * a warranty reads «سنة واحدة» / «سنتان» / «٣ سنين» / «١٨ شهر», never "1 Year"/"2 Years".
  * Arabic words are spelled properly: شريحة، بوصة، واحدة — not شريحه / بوصه / واحده.
Only the text inside a spec table (table.cmp.spec) is touched. Idempotent.

    python3 build/normalize-specs.py [--apply] [--check]
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
CHECK = '--check' in sys.argv

TABLE = re.compile(r'<table class="cmp spec"><tbody>.*?</tbody></table>', re.S)
CELL = re.compile(r'(<td>)(.*?)(</td>)', re.S)

WORDS = [('شريحه', 'شريحة'), ('بوصه', 'بوصة'), ('واحده', 'واحدة'),
         ('كاميره', 'كاميرا'), ('بطاريه', 'بطارية'), ('سنه', 'سنة')]

AR = '٠١٢٣٤٥٦٧٨٩'


def warranty(v):
    m = re.fullmatch(r'\s*(\d+)\s*Years?\s*', v)
    if not m:
        return v
    n = int(m.group(1))
    if n == 1:
        return 'سنة واحدة'
    if n == 2:
        return 'سنتان'
    return ''.join(AR[int(c)] for c in str(n)) + ' سنين'


def fix_value(v):
    plain = re.sub(r'<[^>]+>', '', v)
    new = warranty(plain)
    for a, b in WORDS:
        new = new.replace(a, b)
    if new == plain:
        return v
    return new


def main():
    pages, cells, bad = 0, 0, []
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        page = open(path, encoding='utf-8').read()
        m = TABLE.search(page)
        if not m:
            continue
        table = m.group(0)
        if CHECK:
            if re.search(r'\bYears?\b', table):
                bad.append(os.path.relpath(path, ROOT))
            continue
        changed = [0]

        def repl(mm):
            new = fix_value(mm.group(2))
            if new != mm.group(2):
                changed[0] += 1
            return mm.group(1) + new + mm.group(3)

        new_table = CELL.sub(repl, table)
        if new_table == table:
            continue
        pages += 1
        cells += changed[0]
        if APPLY:
            open(path, 'w', encoding='utf-8').write(page[:m.start()] + new_table + page[m.end():])
    if CHECK:
        for b in bad:
            print('ENGLISH WARRANTY IN SPEC TABLE: ' + b)
        print(f'{len(bad)} pages still show an English warranty')
        return 1 if bad else 0
    print(('fixed ' if APPLY else 'would fix ') + f'{pages} pages · {cells} values')


if __name__ == '__main__':
    sys.exit(main() or 0)
