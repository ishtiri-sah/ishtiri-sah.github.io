#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One product page, one price: prose that repeats an older price of the same product is a fault.

A paragraph written on the day the page was made keeps that day's number for ever, so the page ends
up showing 7,399 in the price block and 7,499 in the sentence under it. This rewrites a prose number
only when it is a price this same page used to show (it is in that page's price history), never a
competitor's price or a different model's.

    python3 build/sync-price-mentions.py [--apply]
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
PNUM = re.compile(r'<p class="pnum"(?![^>]*data-stale)[^>]*>\s*([\d,]+)\s*جنيه')
# ASCII digits only: \d matches Arabic-Indic digits too, and the Arabic-Indic thousands
# separator ٬ is not in the class, so '٢٣٬٩٩٩' matched as '٩٩٩' and became '٢٣٬22,999'
NUMBER = re.compile(r'(?<![0-9٠-٩,٬])([0-9][0-9,]{2,})\s*جنيه')


def money(v):
    """A whole pound prints without decimals; piastres print as the store shows them."""
    v = float(v)
    return format(int(round(v)), ',') if abs(v - round(v)) < 0.005 else format(round(v, 2), ',')


def main():
    apply = '--apply' in sys.argv
    hist = {}
    for line in open(LOG, encoding='utf-8'):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        hist.setdefault(o['page'], set()).add(float(o['price']))  # a price may carry piastres
    changed = pages = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.endswith('/index.html') or rel not in hist:
            continue
        t = open(path, encoding='utf-8').read()
        if len(PNUM.findall(t)) != 1:
            continue
        cur = int(PNUM.search(t).group(1).replace(',', ''))
        olds = hist[rel] - {cur}
        if not olds:
            continue
        # the price-history block is meant to show the OLD numbers: rewriting them there would
        # delete the very history it exists to show, so only the text outside it is touched.
        parts = re.split(r'(<!--history:start-->.*?<!--history:end-->)', t, flags=re.S)
        for i, part in enumerate(parts):
            if part.startswith('<!--history:start-->'):
                continue
            for old in olds:
                part = re.sub(r'(?<![\d,])' + re.escape(money(old)) + r'(?=\s*جنيه)', money(cur), part)
            parts[i] = part
        out = ''.join(parts)
        if out != t:
            pages += 1
            changed += len(re.findall(r'[\d,]{3,}\s*جنيه', t)) - len(re.findall(r'[\d,]{3,}\s*جنيه', out))
            if apply:
                open(path, 'w', encoding='utf-8').write(out)
    print('price mentions: %d pages carried an older price of the same product%s'
          % (pages, '' if apply else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
