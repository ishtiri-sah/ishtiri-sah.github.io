#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read-only: does each storage page describe the kind of product its model code is?

    python3 build/audit-product-types.py

A code names a product family: SDCZ is a USB flash drive, SDC/SDSQ a memory card,
SDSSDE/SXS/CT/GP-VSD an SSD, WDB/25M3 a hard disk. The page must not call it something
else, and it must sit in the section that matches. Nothing is written.
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CODE = [
    (r'SDCZ', 'usb'), (r'SDSQ|SDCS|SDC\b|SDHC|SDXC', 'card'),
    (r'SDSSD|SXS1000|CT1000|GP-VSD|X9', 'ssd'),
    (r'WDB|WDBYFT|25M3|STOREJET', 'hdd'),
    (r'DTX|DTSE|DTXM|JUMPDRIVE|LJDD|LJDM|RU0', 'usb'),
]
WORDS = [
    ('كارت', 'card'), ('microsd', 'card'), ('ميموري كارد', 'card'),
    ('فلاشة', 'usb'), ('فلاش', 'usb'), ('usb flash', 'usb'), ('jumpdrive', 'usb'),
    ('ssd', 'ssd'), ('هارد', 'hdd'), ('hdd', 'hdd'),
]
SECTION = {'microsd': 'card', 'ssd': None, 'usb': 'usb'}


def kind_from_code(text):
    t = text.upper()
    for pat, kind in CODE:
        if re.search(pat, t):
            return kind
    return None


def kind_from_words(text):
    t = text.lower()
    for w, kind in WORDS:
        if w in t:
            return kind
    return None


def main():
    bad = 0
    for f in sorted(glob.glob(os.path.join(ROOT, 'prices', 'storage', '*', '*.html'))):
        if os.path.basename(f) == 'index.html':
            continue
        rel = os.path.relpath(f, ROOT)
        s = open(f, encoding='utf-8').read()
        h1 = re.search(r'<h1>(.*?)</h1>', s, re.S)
        h1 = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', h1.group(1))) if h1 else ''
        code_kind = kind_from_code(rel)
        said = kind_from_words(h1)
        section = rel.split('/')[2]
        want = SECTION.get(section)
        flags = []
        if code_kind and said and code_kind != said:
            flags.append('says %s, code is %s' % (said, code_kind))
        if code_kind and want and code_kind != want and not (want == 'card' and code_kind == 'card'):
            if not (section == 'ssd' and code_kind in ('ssd', 'hdd')):
                flags.append('in %s section but code is %s' % (section, code_kind))
        if flags:
            bad += 1
            print('%s | %s' % (rel, '; '.join(flags)))
    print('---')
    print('%d storage pages flagged' % bad)


if __name__ == '__main__':
    main()
