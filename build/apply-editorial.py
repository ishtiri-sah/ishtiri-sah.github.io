#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Put the written product copy on its page, and keep it there on every run.

    python3 build/apply-editorial.py [--apply]

The copy lives in build/data/editorial.json, keyed by page path. It is inserted right before the
footer, inside <!--editorial:start--> markers, so a re-run replaces the block instead of stacking
another one. No price may appear in this text: prices come from the read, with their date.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'build', 'data', 'editorial.json')
APPLY = '--apply' in sys.argv
START = '<!--editorial:start-->'
END = '<!--editorial:end-->'
PRICE = re.compile(r'[\d,]{3,}\s*(?:جنيه|ج\.م)')


def main():
    data = json.load(open(DATA, encoding='utf-8'))
    bad = [k for k, v in data.items() if PRICE.search(v)]
    if bad:
        print('refused: price inside editorial copy:', ', '.join(bad))
        return 1
    changed = 0
    for rel, block in sorted(data.items()):
        path = os.path.join(ROOT, rel)
        s = open(path, encoding='utf-8').read()
        s = re.sub(re.escape(START) + '.*?' + re.escape(END), '', s, flags=re.S)
        i = s.find('<footer')
        if i < 0:
            print('no footer:', rel)
            continue
        # inside the page's own content wrapper, not after it: the block has to keep the
        # container's width and padding, so it goes before the closing divs
        j = s.rfind('</div></div>', 0, i)
        at = j if j >= 0 and i - j < 200 else i
        s = s[:at] + START + block + END + s[at:]
        if APPLY:
            open(path, 'w', encoding='utf-8').write(s)
        changed += 1
    print('editorial blocks %s: %d pages' % ('written' if APPLY else 'would write', changed))
    return 0


if __name__ == '__main__':
    sys.exit(main())
