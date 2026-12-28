#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every section folder is linked from /prices/.

main, 28 Dec: each new section the expansion agent generates arrives with its pages and its
index, and /prices/ does not know about it. The link is not decoration: the section index is the
only way a crawler reaches the products, and check-sections-in-prices fails without it.

    python3 build/link-section-folders.py [--apply]
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
HUB = 'prices/index.html'
LIST = re.compile(r'(<ul[^>]*>)(.*?)(</ul>)', re.S)


def label(index_path):
    t = open(index_path, encoding='utf-8').read()
    h = re.search(r'<h1[^>]*>(.*?)</h1>', t, re.S)
    name = re.sub(r'<[^>]+>', '', h.group(1)).strip() if h else ''
    return name or os.path.basename(os.path.dirname(index_path))


def main():
    hub = open(HUB, encoding='utf-8').read()
    folders = sorted({os.path.basename(os.path.dirname(p))
                      for p in glob.glob('prices/*/index.html')})
    missing = [f for f in folders if ('href="%s/"' % f) not in hub]
    if not missing:
        print('section folders: all %d linked from /prices/' % len(folders))
        return 0
    # the section list is the <ul> that already carries section links
    best = None
    for m in LIST.finditer(hub):
        items = m.group(2).count('<li>')
        hrefs = len(re.findall(r'href="[a-z0-9-]+/"', m.group(2)))
        if items and hrefs == items and (best is None or items > best[1]):
            best = (m, items)
    if not best:
        print('section folders: no section list found in %s' % HUB)
        return 1
    m = best[0]
    add = ''.join('<li><a href="%s/">%s</a></li>' % (f, label(os.path.join('prices', f, 'index.html')))
                  for f in missing)
    hub = hub[:m.end(2)] + add + hub[m.end(2):]
    print('section folders: %d linked from /prices/ (%s)' % (len(missing), ', '.join(missing)))
    if APPLY:
        open(HUB, 'w', encoding='utf-8').write(hub)
    return 0


if __name__ == '__main__':
    sys.exit(main())
