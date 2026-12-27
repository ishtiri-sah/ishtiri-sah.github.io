#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""An offer without a price is not an offer, and Google rejects the whole Product for it.

main, 26 Dec: «مفيش سعر منشور → مفيش offers خالص. ومتطلعش أبدًا offers من غير price وpriceCurrency
وavailability وurl كاملين.» When a read withdraws a price the page hides it, but the structured data
kept an offers block with fields missing — Search Console reports those pages as invalid Product
snippets, which costs the rich result and the clicks that come with it.

This pass removes `offers` from any Product node whose offer is missing one of the four required
fields. It never invents a price: a page with no complete offer simply stops claiming one.

    python3 build/fix-incomplete-offers.py [--apply]
"""
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from offerrules import is_valid_offer, valid_offers  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
LD = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)
# the definition lives in build/offerrules.py so the writing pass and the gate cannot disagree


def clean(node):
    """Drop offers that are not complete. Returns True when something changed."""
    changed = False
    if isinstance(node, dict):
        if node.get('@type') == 'Product' and 'offers' in node:
            off = node['offers']
            offers = off if isinstance(off, list) else [off]
            keep = [o for o in offers if is_valid_offer(o)]
            if not keep:
                node.pop('offers')
                changed = True
            elif len(keep) != len(offers):
                node['offers'] = keep
                changed = True
        for v in list(node.values()):
            changed = clean(v) or changed
    elif isinstance(node, list):
        for v in node:
            changed = clean(v) or changed
    return changed


def demote(node):
    """A ListItem may not point at a Product that cannot pass: drop the item, keep the name."""
    changed = False
    if isinstance(node, dict):
        if node.get('@type') == 'ListItem' and isinstance(node.get('item'), dict):
            it = node['item']
            if it.get('@type') == 'Product' and not valid_offers(it):
                node.pop('item')
                changed = True
        for v in list(node.values()):
            changed = demote(v) or changed
    elif isinstance(node, list):
        for v in node:
            changed = demote(v) or changed
    return changed


def purge(node):
    """Remove Product nodes that cannot pass, wherever they sit. Returns (node, changed)."""
    changed = False
    if isinstance(node, dict):
        if node.get('@type') == 'Product' and not valid_offers(node):
            return None, True
        for k, v in list(node.items()):
            nv, ch = purge(v)
            changed = changed or ch
            if nv is None:
                node.pop(k)
            else:
                node[k] = nv
        return node, changed
    if isinstance(node, list):
        keep = []
        for v in node:
            nv, ch = purge(v)
            changed = changed or ch
            if nv is not None:
                keep.append(nv)
        return keep, changed
    return node, changed


def main():
    touched = 0
    for p in sorted(glob.glob('**/*.html', recursive=True)):
        if p.startswith(('build/', '_site/')):
            continue
        s = open(p, encoding='utf-8', errors='ignore').read()
        if '"Product"' not in s:
            continue
        out = s
        for m in LD.finditer(s):
            try:
                data = json.loads(m.group(2))
            except Exception:
                continue
            changed = clean(data)
            changed = demote(data) or changed
            data, purged = purge(data)
            changed = changed or purged
            if not changed:
                continue
            if data is None or data == []:
                out = out.replace(m.group(0), '', 1)
                continue
            new = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
            out = out.replace(m.group(0), m.group(1) + new + m.group(3), 1)
        if out != s:
            touched += 1
            if APPLY:
                open(p, 'w', encoding='utf-8').write(out)
    print('incomplete offers removed: %d page(s)%s' % (touched, '' if APPLY else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
