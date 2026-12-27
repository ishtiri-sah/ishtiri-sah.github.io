#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild camera spec values as clean Arabic: «٤٨ ميجابكسل، فتحة f/1.6 + ١٢ ميجابكسل، فتحة f/2.2».

The merchant's own text arrives glued and half-translated («48 ميجابكسل ( فتحة عدسة f/1.6 ) , g 12…»,
«SL 3D, (depth/biometrics sensor)»). This reads the numbers that matter — megapixels and aperture —
and writes them back in one consistent Arabic shape. A cell it cannot parse is left untouched.

    python3 build/clean-camera-specs.py [--apply]
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
AR = '٠١٢٣٤٥٦٧٨٩'
TABLE = re.compile(r'<table class="cmp spec"><tbody>.*?</tbody></table>', re.S)
ROW = re.compile(r'(<tr><th>)(.*?)(</th><td>)(.*?)(</td></tr>)', re.S)
MP = re.compile(r'(\d+(?:\.\d+)?)\s*ميجا\s*ب[كیي]سل')
AP = re.compile(r'[fF]\s*/?\s*(\d+(?:\.\d+)?)')


def ar_num(s):
    return ''.join(AR[int(c)] if c.isdigit() else c for c in s)


def clean(value):
    plain = re.sub(r'<[^>]+>', ' ', value)
    mps = MP.findall(plain)
    if not mps:
        return None
    aps = AP.findall(plain)
    parts = []
    for i, mp in enumerate(mps):
        bit = ar_num(mp) + ' ميجابكسل'
        if i < len(aps):
            bit += '، فتحة f/' + aps[i]
        parts.append(bit)
    return ' + '.join(parts)


def main():
    pages = cells = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        page = open(path, encoding='utf-8').read()
        m = TABLE.search(page)
        if not m:
            continue
        table, n = m.group(0), 0

        def repl(mm):
            nonlocal n
            label = re.sub(r'<[^>]+>', '', mm.group(2))
            if 'كاميرا' not in label:
                return mm.group(0)
            new = clean(mm.group(4))
            if not new or new == re.sub(r'<[^>]+>', '', mm.group(4)):
                return mm.group(0)
            n += 1
            return mm.group(1) + mm.group(2) + mm.group(3) + new + mm.group(5)

        new_table = ROW.sub(repl, table)
        if new_table == table:
            continue
        pages += 1
        cells += n
        if APPLY:
            open(path, 'w', encoding='utf-8').write(page[:m.start()] + new_table + page[m.end():])
    print(('cleaned ' if APPLY else 'would clean ') + f'{pages} pages · {cells} camera values')


if __name__ == '__main__':
    main()
