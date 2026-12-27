#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every branch of the price tree is linked from the page above it, and from the prices index.

Google finds pages by following links. 35 branch pages had no link pointing at them at all: they
existed in the sitemap and nowhere else, which is why a sitemap of 1,497 produced 30 indexed
pages. This writes one list of branches on prices/index.html (so every branch is two clicks from
the home page) and a small list of its own children on every branch page.

    python3 build/link-branches.py [--apply]
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
START, END = '<!--branches:start-->', '<!--branches:end-->'
TITLE = re.compile(r'<h1[^>]*>(.*?)</h1>', re.S)
BLOCK = re.compile(re.escape(START) + '.*?' + re.escape(END), re.S)


def title_of(path):
    s = open(path, encoding='utf-8').read()
    m = TITLE.search(s)
    if not m:
        return None
    t = re.sub(r'<[^>]+>', '', m.group(1))
    return re.sub(r'\s+', ' ', t).strip()


def write(path, children, rel_prefix):
    s = open(path, encoding='utf-8').read()
    items = ''.join('<li><a href="%s">%s</a></li>' % (rel_prefix + c[0], c[1]) for c in children)
    block = '%s<div class="branches"><h2>فروع القسم</h2><ul>%s</ul></div>%s' % (START, items, END)
    if BLOCK.search(s):
        s2 = BLOCK.sub(block, s, count=1)
    else:
        i = s.rfind('</div></footer>')
        if i < 0:
            i = s.rfind('</body>')
        s2 = s[:i] + block + s[i:]
    if s2 != s and APPLY:
        open(path, 'w', encoding='utf-8').write(s2)
    return s2 != s


def main():
    branches = [p for p in glob.glob(os.path.join(ROOT, 'prices', '**', 'index.html'), recursive=True)
                if os.path.relpath(p, ROOT) != 'prices/index.html']
    changed = 0
    # the prices index links every branch: home -> prices -> branch is two clicks
    kids = []
    for b in branches:
        rel = os.path.relpath(b, os.path.join(ROOT, 'prices')).replace(os.sep, '/')
        t = title_of(b) or rel
        kids.append((rel, t))
    kids.sort()
    if write(os.path.join(ROOT, 'prices', 'index.html'), kids, ''):
        changed += 1
    # every branch links its own children
    for b in branches:
        rel_b = os.path.relpath(b, ROOT).replace(os.sep, '/')
        parent_dir = os.path.dirname(b)
        children = []
        for c in branches:
            if os.path.dirname(c) == parent_dir and c != b:
                children.append((os.path.basename(os.path.dirname(c)) + '/index.html', title_of(c) or ''))
        if not children:
            continue
        children.sort()
        if write(b, children, ''):
            changed += 1
    print('branches linked: %d page(s) %s' % (changed, 'written' if APPLY else 'would change'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
