#!/usr/bin/env python3
"""Queue the sentences that claim one thing decides another, so a person can check them.

Main, 22 Dec: "والدقة بتحدد قد إيه تقدر تقرا وش أو نمرة عربية" was on a camera page. Resolution
helps; distance, light and mounting angle matter as much or more. A sentence of the shape "X
بتحدد Y" or "X هو اللي بيحدد" is a technical claim, and a technical claim needs a source.

This is a review queue, not a refusal: it writes build/data/absolute-claims.json and prints the
count, and the build carries on. The point is that the list exists and gets opened.
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'build', 'data', 'absolute-claims.json')
PATTERNS = [
    ('بتحدد', re.compile(r'بتحدد')),
    ('هو اللي بيحدد', re.compile(r'هو اللي بيحدد')),
    ('الوحيد اللي', re.compile(r'الوحيد اللي')),
]


def main():
    rows = []
    pages = set()
    for p in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)
                    + glob.glob(os.path.join(ROOT, '*.html'))):
        rel = os.path.relpath(p, ROOT)
        html = open(p, encoding='utf-8').read()
        text = re.sub(r'<[^>]+>', ' ', html)
        text = re.sub(r'\s+', ' ', text)
        for label, rx in PATTERNS:
            for m in rx.finditer(text):
                rows.append({'page': rel, 'pattern': label,
                             'sentence': text[max(0, m.start() - 90):m.start() + 110].strip()})
                pages.add(rel)
    json.dump(rows, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('absolute claims: %d sentence(s) on %d page(s) queued for review in build/data/absolute-claims.json'
          % (len(rows), len(pages)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
