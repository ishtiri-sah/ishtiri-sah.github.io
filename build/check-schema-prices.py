#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A price in a page's structured data must be the price on that page's card.

main, 28 Dec: «خلّي البوابات تتأكد إن مفيش رقم سعر في السكيما أو الـFAQ مختلف عن الكارت.»
The writer (sync-schema-prices.py) and this gate ask the same function, so they cannot
disagree about what the right number is.

    python3 build/check-schema-prices.py
"""
import glob, importlib.util, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location('ssp', os.path.join(ROOT, 'build', 'sync-schema-prices.py'))
ssp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ssp)
LD = ssp.LD
MONEY = ssp.MONEY
DIFF = ssp.DIFF


def faults(path):
    t = open(path, encoding='utf-8').read()
    cards = ssp.cards_of(t)
    if len(cards) < 2:
        return []
    out = []
    for m in LD.finditer(t):
        try:
            obj = json.loads(m.group(1))
        except ValueError:
            continue

        def walk(node):
            if isinstance(node, dict):
                for k, v in list(node.items()):
                    if k in ('text', 'name') and isinstance(v, str) and MONEY.search(v):
                        new, ch = ssp.fix_text(v, cards)
                        if ch:
                            out.append('%s: «%s»' % (os.path.basename(path), v[:70]))
                        named = [p for name, p in cards if name.split()[0] in v]
                        if DIFF.search(v) and len(named) != 2:
                            out.append('%s: difference with %d named card(s): «%s»'
                                       % (os.path.basename(path), len(named), v[:70]))
                    else:
                        walk(v)
            elif isinstance(node, list):
                for v in node:
                    walk(v)
        walk(obj)
    return out


def main():
    bad = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'c*.html'))):
        bad += faults(path)
    for b in bad[:20]:
        print(b)
    print('%d price(s) in schema that the card does not say' % len(bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
