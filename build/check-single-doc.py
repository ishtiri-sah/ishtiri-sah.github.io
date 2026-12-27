#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One page = one document. Fail the build if any page holds a second <html>, <head> or <body>.

What went wrong on 17 December 2026: a section builder took an index page as its shell and
wrote a whole new document inside it, so five indexes shipped 32 documents each — the reader
saw the same page repeated, with a stray doctype printed between the copies, and the file grew
to 300–780 KB. Nothing in the build noticed, because every gate looked at the page's text, not
at how many documents the text was made of.

    python3 build/check-single-doc.py      # exit 1 on a fault
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC = re.compile(r'<html[\s>]', re.I)
HEAD = re.compile(r'<head[\s>]', re.I)
BODY = re.compile(r'<body[\s>]', re.I)
DOCTYPE = re.compile(r'<!doctype', re.I)


def pages():
    out = sorted(glob.glob(os.path.join(ROOT, '*.html')))
    out += sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True))
    out += sorted(glob.glob(os.path.join(ROOT, 'guides', '**', '*.html'), recursive=True))
    return out


def main():
    faults = []
    for path in pages():
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        t = open(path, encoding='utf-8', errors='replace').read()
        n = dict(doctype=len(DOCTYPE.findall(t)), html=len(DOC.findall(t)),
                 head=len(HEAD.findall(t)), body=len(BODY.findall(t)))
        if max(n['html'], n['head'], n['body']) > 1 or n['doctype'] > 1:
            size = os.path.getsize(path)
            faults.append((rel, size, n))
    faults.sort(key=lambda f: -f[1])
    for rel, size, n in faults:
        print('%s: %d documents in one file (%d KB) — html=%d head=%d body=%d doctype=%d'
              % (rel, max(n['html'], n['head'], n['body']), size // 1024,
                 n['html'], n['head'], n['body'], n['doctype']))
    print('%d pages checked · %d faults' % (len(pages()), len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
