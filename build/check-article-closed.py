#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: every <article> a page opens, the page closes.

Main, 23 Dec: 37 pages never closed their <article> and the browser was quietly doing it for them.
A page whose markup is only right because the browser guessed is a page every other tool has to
guess about too — build/render-faq.py was the first to trip over it.

Script blocks are masked first: a JSON-LD string that mentions the word is not a tag.

    python3 build/check-article-closed.py
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = re.compile(r'<script\b.*?</script>', re.S)


def main():
    faults = []
    checked = 0
    for p in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        if rel.startswith(('build/', '.git/')):
            continue
        checked += 1
        h = SCRIPT.sub(' ', open(p, encoding='utf-8').read())
        opened = len(re.findall(r'<article\b', h))
        closed = len(re.findall(r'</article>', h))
        if opened != closed:
            faults.append('%s: %d <article> opened, %d closed' % (rel, opened, closed))
    if faults:
        print('articles closed: %d fault(s) on %d pages' % (len(faults), checked))
        for f in faults[:15]:
            print('  ' + f)
        return 1
    print('articles closed: %d pages, every <article> is closed' % checked)
    return 0


if __name__ == '__main__':
    sys.exit(main())
