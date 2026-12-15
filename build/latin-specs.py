#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Spec tables read in Latin digits, and a battery line that makes sense.

Two rules the owner set:
  * every number inside a spec table is Latin (8, 128, 3561) — prices and body text are
    not touched, only table.cmp.spec cells.
  * a battery value is ordered capacity → chemistry → removable, e.g.
    «3561 مللي أمبير، ليثيوم أيون، غير قابلة للإزالة». A clause nobody can check
    («4.5 واط سلكي عكسي») is dropped instead of shipped.

    python3 build/latin-specs.py [--apply] [--check]
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
CHECK = '--check' in sys.argv
AR = '٠١٢٣٤٥٦٧٨٩'
TABLE = re.compile(r'<table class="cmp spec"><tbody>.*?</tbody></table>', re.S)
ROW = re.compile(r'(<tr><th>)(.*?)(</th><td>)(.*?)(</td></tr>)', re.S)


def latin(s):
    return ''.join(str(AR.index(c)) if c in AR else c for c in s)


def battery(v):
    plain = re.sub(r'<[^>]+>', '', v)
    cap = re.search(r'(\d[\d,]*)\s*مللي\s*أمبير', plain)
    if not cap:
        return None
    chem = ''
    for k in ('ليثيوم أيون', 'ليثيوم بوليمر', 'ليثيوم'):
        if k in plain:
            chem = k
            break
    parts = [cap.group(1) + ' مللي أمبير']
    if chem:
        parts.append(chem)
    if 'غير قابلة للإزالة' in plain:
        parts.append('غير قابلة للإزالة')
    elif 'قابلة للإزالة' in plain:
        parts.append('قابلة للإزالة')
    for clause in re.split(r'[،,+]', plain):
        c = clause.strip()
        # keep a charging clause the reader can act on; a reverse-charging wattage nobody
        # can verify («4.5 واط سلكي عكسي») is what the owner asked to drop
        if 'وات' in c and 'عكسي' not in c and 'مللي' not in c:
            parts.append(c)
    return '، '.join(parts)


def main():
    pages = changed = 0
    ar_bad = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        page = open(path, encoding='utf-8').read()
        m = TABLE.search(page)
        if not m:
            continue
        table, n = m.group(0), 0
        if CHECK:
            if any(c in AR for c in re.sub(r'<[^>]+>', '', table)):
                ar_bad.append(os.path.relpath(path, ROOT))
            continue

        def repl(mm):
            nonlocal n
            label = re.sub(r'<[^>]+>', '', mm.group(2))
            val = mm.group(4)
            new = val
            if 'بطاري' in label:
                b = battery(val)
                if b:
                    new = b
            new = latin(new)
            if new != val:
                n += 1
            return mm.group(1) + mm.group(2) + mm.group(3) + new + mm.group(5)

        new_table = ROW.sub(repl, table)
        if new_table == table:
            continue
        pages += 1
        changed += n
        if APPLY:
            open(path, 'w', encoding='utf-8').write(page[:m.start()] + new_table + page[m.end():])
    if CHECK:
        for b in ar_bad:
            print('ARABIC DIGITS IN SPEC TABLE: ' + b)
        print(f'{len(ar_bad)} pages still show Arabic digits in a spec table')
        return 1 if ar_bad else 0
    print(('fixed ' if APPLY else 'would fix ') + f'{pages} pages · {changed} values')


if __name__ == '__main__':
    main()
