#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The schema names the seller the page itself names.

Main, 23 Dec: a page whose read line says `cairotrading` must not tell Google the seller is
«رنين». One field, one source: the page's own seller line feeds offers.seller.name.

    python3 build/sync-schema-seller.py [--apply]
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
LINE = re.compile(r'([A-Za-z][A-Za-z0-9._-]{2,})\s*·\s*(?:متوفر|غير متوفر|مش متوفر)')
BLOCK = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)
changed = 0


def fix_page(text):
    m = LINE.search(text)
    if not m:
        return text, None
    seller = m.group(1)
    hit = {'n': 0}

    def sub(block):
        head, body, tail = block.group(1), block.group(2), block.group(3)
        try:
            data = json.loads(body)
        except Exception:
            return block.group(0)
        nodes = [data] if isinstance(data, dict) else data
        touched = False
        for node in nodes:
            if not isinstance(node, dict) or node.get('@type') != 'Product':
                continue
            offers = node.get('offers')
            offers = offers if isinstance(offers, list) else [offers] if isinstance(offers, dict) else []
            for offer in offers:
                s = offer.get('seller')
                if isinstance(s, dict):
                    if s.get('name') != seller:
                        s['name'] = seller
                        touched = True
                elif s != seller:
                    offer['seller'] = {'@type': 'Organization', 'name': seller}
                    touched = True
        if not touched:
            return block.group(0)
        hit['n'] += 1
        return head + json.dumps(data, ensure_ascii=False) + tail

    new = BLOCK.sub(sub, text)
    return new, seller if hit['n'] else None


for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
    text = open(path, encoding='utf-8').read()
    new, seller = fix_page(text)
    if new != text:
        changed += 1
        if APPLY:
            open(path, 'w', encoding='utf-8').write(new)
print('pages whose schema seller follows the page: %d%s' % (changed, '' if APPLY else ' [dry]'))
