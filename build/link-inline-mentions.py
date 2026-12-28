#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A product a page mentions in its own prose gets a link on that mention.

main, 28 Dec: the A17 and A17-vs-A36 pages rank around position 10 with impressions and no
clicks, and the fix that moves position is links, not a rewritten title. The pages that talk
about A17 in their text (A26 5G, A37 5G, A17 5G) mostly listed it in a sidebar and never
linked it where the reader meets the name.

Only a model code that names exactly one page in the same folder is linked, only the first
mention in a paragraph, and never inside an existing link.

    python3 build/link-inline-mentions.py --folder prices/mobiles [--apply]
"""
import argparse
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

ap = argparse.ArgumentParser()
ap.add_argument('--folder', required=True)
ap.add_argument('--apply', action='store_true')
a = ap.parse_args()

TITLE = re.compile(r'<title>(.*?)</title>', re.S)
CODE = re.compile(r'\b([A-Z]{1,3}\d{2,4}[A-Z]?)\b')


def text(s):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', s)).strip()


pages = [p for p in sorted(glob.glob(os.path.join(a.folder, '*.html')))
         if not p.endswith('index.html')]
by_code = {}
for p in pages:
    t = open(p, encoding='utf-8').read()
    m = TITLE.search(t)
    for code in set(CODE.findall(text(m.group(1)) if m else '')):
        by_code.setdefault(code, []).append(p)
unique = {c: ps[0] for c, ps in by_code.items() if len(ps) == 1}

added = 0
for p in pages:
    t = open(p, encoding='utf-8').read()
    before = t
    for code, target in sorted(unique.items()):
        if target == p:
            continue
        if ('href="%s"' % os.path.basename(target)) in t or ('href="/%s"' % target) in t:
            continue
        # first mention inside a paragraph, outside any existing link
        for pm in re.finditer(r'<p[^>]*>(.*?)</p>', t, re.S):
            body = pm.group(1)
            if '<a ' in body:
                continue
            mm = re.search(r'(?<![\w>])%s(?![\w<])' % re.escape(code), body)
            if not mm:
                continue
            new_body = (body[:mm.start()]
                        + '<a href="%s">%s</a>' % (os.path.basename(target), code)
                        + body[mm.end():])
            t = t[:pm.start(1)] + new_body + t[pm.end(1):]
            added += 1
            break
    if t != before:
        print('%s: linked' % os.path.basename(p))
        if a.apply:
            open(p, 'w', encoding='utf-8').write(t)
print('%s: %d mention(s) linked in %s' % ('applied' if a.apply else 'dry run', added, a.folder))
