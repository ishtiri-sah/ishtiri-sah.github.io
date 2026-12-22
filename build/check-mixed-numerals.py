#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a number is written in one numeral system, never in two glued together.

Main, 22 Dec: the iPhone 15 page read «(٦٣٬63,299 جنيه بعد خصم من ٨٩٬٣٩٩)» — Arabic digits, an
Arabic thousands separator, then the same number again in Latin digits. The visitor sees a broken
number. 41 pages carried the same shape, all from one generator that prefixed the Arabic-formatted
price to the Latin one.

The test is narrow on purpose: only a digit run in one system immediately followed by a thousands
separator and a digit of the other system. A page may use Arabic digits in one sentence and Latin in
another; that is style, not corruption.

    python3 build/check-mixed-numerals.py
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = '٠١٢٣٤٥٦٧٨٩'
MIXED = re.compile(r'[%s][٬,][0-9]|[0-9][٬,][%s]|[%s][0-9]|[0-9][%s]' % (AR, AR, AR, AR))


def main():
    faults = []
    pages = 0
    for p in glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True):
        s = open(p, encoding='utf-8').read()
        pages += 1
        for m in MIXED.finditer(s):
            snippet = re.sub(r'\s+', ' ', s[max(0, m.start() - 40):m.end() + 40])
            faults.append('%s: %r in …%s…' % (os.path.relpath(p, ROOT), m.group(0), snippet))
    for f in faults[:15]:
        print(f)
    print('mixed numerals: %d pages checked · %d faults' % (pages, len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
