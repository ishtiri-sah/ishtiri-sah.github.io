#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A comparison page's FAQ answers questions about the products on that page, or not at all.

Main, 23 Dec: an ItemList or FAQ name that is not a card on the page fails the page. The ItemList
is rebuilt from the cards by sync-itemlist.py; this is the other half. A question whose answer
names a model the page does not compare has no business in the page's structured data — it was
written for an earlier version of the comparison — so the pair comes out.

It is the gate's rule applied as a writer: same module, same tokens (build/cardnames.py). A page
with nothing foreign is untouched, so a re-run is a no-op.

    python3 build/drop-foreign-faq.py [--apply]
"""
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cardnames import cards, faq_entries, foreign_tokens  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)


def main():
    dropped = pages = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
        rel = os.path.basename(path)
        h = open(path, encoding='utf-8').read()
        names = cards(h)
        if not names:
            continue
        cardtext = ' '.join(names)

        def fix(m):
            nonlocal dropped
            try:
                obj = json.loads(m.group(1))
            except ValueError:
                return m.group(0)
            if not isinstance(obj, dict) or obj.get('@type') != 'FAQPage':
                return m.group(0)
            keep = []
            for q in obj.get('mainEntity', []):
                text = (q.get('name') or '') + ' ' + ((q.get('acceptedAnswer') or {}).get('text') or '')
                if foreign_tokens(text, cardtext):
                    dropped += 1
                    continue
                keep.append(q)
            if len(keep) == len(obj.get('mainEntity', [])):
                return m.group(0)
            obj['mainEntity'] = keep
            return ('<script type="application/ld+json">'
                    + json.dumps(obj, ensure_ascii=False) + '</script>')

        new = LD.sub(fix, h)
        if new != h:
            pages += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
            print(('dropped from ' if APPLY else 'would drop from ') + rel)
    print('foreign faq: %d question(s) on %d page(s) %s'
          % (dropped, pages, 'removed' if APPLY else '[dry]'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
