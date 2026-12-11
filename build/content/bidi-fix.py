#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Isolate Latin and numeric tokens inside Arabic table cells.

An Arabic cell that carries a Latin model name ("إتش بي 15-fd1062ne، كور ألترا 7")
reorders under bidi: the model flips and the comma jumps to the front. Wrapping each
Latin/number run in <span class="ltr"> keeps the token in its own left-to-right island
and leaves the punctuation in the Arabic flow.

Run after every generator and before sitemap-build.py:
    python3 build/content/bidi-fix.py
It is idempotent: a cell that already carries a .ltr span is left alone.
"""
import glob, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

CELL = re.compile(r'(<t[dh]\b[^>]*>)(.*?)(</t[dh]>)', re.S)
TAG = re.compile(r'<[^>]+>')
ARABIC = re.compile(r'[\u0600-\u06FF]')
TOKEN = re.compile(r'[A-Za-z0-9][A-Za-z0-9\-_.+/]*(?:,\d+)*'
                   r'(?:\s+[A-Za-z0-9][A-Za-z0-9\-_.+/]*(?:,\d+)*)*')


def fix_segment(text):
    if not ARABIC.search(text) or not TOKEN.search(text):
        return text
    return TOKEN.sub(lambda m: '<span class="ltr">%s</span>' % m.group(0), text)


def fix_cell(m):
    open_t, body, close_t = m.group(1), m.group(2), m.group(3)
    if 'class="ltr"' in body:
        return m.group(0)
    out = []
    for part in re.split(r'(<[^>]+>)', body):
        out.append(part if part.startswith('<') else fix_segment(part))
    return open_t + "".join(out) + close_t


def main():
    changed = 0
    for path in sorted(glob.glob('**/*.html', recursive=True)):
        if path.startswith(('node_modules/', 'build/')):
            continue
        s = open(path, encoding='utf-8').read()
        new = CELL.sub(fix_cell, s)
        if new != s:
            open(path, 'w', encoding='utf-8').write(new)
            changed += 1
    print("bidi-fix: %d files changed" % changed)


if __name__ == "__main__":
    main()
