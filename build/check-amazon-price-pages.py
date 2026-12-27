#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The gate: a page that prints a price may not carry an Amazon affiliate link.

The user's decision, 27 Dec («نفذ ٢»): on a page that shows another shop's price, the Amazon link
goes and the price stays with the shop it was read from. This is the check that keeps it true —
any pass that puts an Amazon block back on a priced page fails the build.

    python3 build/check-amazon-price-pages.py
"""
import glob
import importlib.util
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)


def main():
    spec = importlib.util.spec_from_file_location('amazon_rule',
                                                  os.path.join(ROOT, 'build', 'amazon-rule.py'))
    rule = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rule)
    priced = 0
    faults = []
    for p in sorted(glob.glob('prices/**/*.html', recursive=True) + glob.glob('*.html')):
        if p.endswith('index.html') or p.startswith('build/'):
            continue
        text = open(p, encoding='utf-8').read()
        if not rule.has_price(text):
            continue
        priced += 1
        if rule.has_amazon(text):
            faults.append('%s: shows a price and links Amazon (%s)'
                          % (p, rule.amazon_urls(text)[0][:80]))
    print('amazon beside a price: %d priced page(s) checked · %d fault(s)' % (priced, len(faults)))
    for f in faults[:20]:
        print('  ' + f)
    if priced == 0:
        faults.append('no priced page was checked — the price markup moved')
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
