#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Insert the editorial note for a product page, once.

The note is the 150 words a reader needs that the shop's own page never says: who the
product is for, who should skip it, and what to compare it against. It lives in
build/data/product-notes.json keyed by page path, and this script writes it into the page
between two markers so a second run replaces it instead of adding a second copy.

    python3 build/apply-product-notes.py
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOTES = os.path.join(ROOT, 'build', 'data', 'product-notes.json')
START = '<!-- note:start -->'
END = '<!-- note:end -->'


def main():
    notes = json.load(open(NOTES, encoding='utf-8'))
    # A mojibake character means the Arabic was damaged in transit: refuse to publish it.
    broken = [k for k, v in notes.items() if '\ufffd' in v]
    if broken:
        for k in broken:
            print('MOJIBAKE (U+FFFD) in', k)
        print('%d note(s) contain a replacement character; nothing was applied.' % len(broken))
        return 1
    done = 0
    for rel, html_block in notes.items():
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            print('missing page:', rel)
            continue
        page = open(path, encoding='utf-8').read()
        block = START + html_block + END
        if START in page:
            page = re.sub(re.escape(START) + '.*?' + re.escape(END), block, page, flags=re.S)
        else:
            m = re.search(r'<div class="sec-h"><h2>قبل ما تحسم</h2></div>', page)
            if not m:
                print('no anchor in', rel)
                continue
            page = page[:m.start()] + block + page[m.start():]
        open(path, 'w', encoding='utf-8').write(page)
        done += 1
    print('notes applied:', done)


if __name__ == '__main__':
    import sys
    sys.exit(main() or 0)
