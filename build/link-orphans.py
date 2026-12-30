#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every product page must be reachable from its own section index.

A page nobody links from its hub is a page only the sitemap can find, and discovery is this
site's weakest point. This appends one marked block to each section index listing every product
page in that folder, so a page added by any generator is linked without anyone remembering to.
The block is rebuilt from the folder each run, so a removed page leaves no dead link.

    python3 build/link-orphans.py --apply
    python3 build/check-inbound.py     # the gate (runs inside build/finish.py)
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
START, END = '<!--allmodels:start-->', '<!--allmodels:end-->'


def title_of(path):
    t = open(path, encoding='utf-8').read()
    m = re.search(r'<title>([^<]*)', t)
    return (m.group(1).split('|')[0].strip() if m else os.path.basename(path))


def main():
    written = 0
    # every folder index, not just the first level: prices/watches/women and the heater
    # sub-branches have their own indexes and their products were reachable only from the sitemap
    for hub in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', 'index.html'), recursive=True)):
        folder = os.path.dirname(hub)
        pages = sorted(p for p in glob.glob(os.path.join(folder, '*.html'))
                       if os.path.basename(p) != 'index.html')
        if not pages:
            continue
        t = open(hub, encoding='utf-8').read()
        items = ''.join('<li><a href="%s">%s</a></li>'
                        % (os.path.basename(p), title_of(p).replace('سعر ', '').replace(' في مصر', ''))
                        for p in pages)
        block = (START + '<div class="sec-h"><h2>كل الموديلات في القسم</h2></div>'
                 '<ul class="allmodels">' + items + '</ul>' + END)
        if START in t:
            new = re.sub(re.escape(START) + '.*?' + re.escape(END), block, t, flags=re.S)
        else:
            i = t.rfind('</body>')
            new = t[:i] + block + '\n' + t[i:] if i > 0 else t + block
        if new != t:
            written += 1
            if APPLY:
                open(hub, 'w', encoding='utf-8').write(new)
    print('section indexes: %d %s a model list' % (written, 'written' if APPLY else 'need'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
