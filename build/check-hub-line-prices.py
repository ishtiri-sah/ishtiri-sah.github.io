#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A hub's written line carries one price and one model, or it does not pass.

Two ways a hub line lies, both seen in the wild:
  1. two different prices in one line  - "بسعر 8,499 جنيه عند 36 جنيه": a writer replaced the
     first number and left the second one behind, so the sentence contradicts itself.
  2. a model that is not a row on this page - the line compares the page to a product the
     table does not carry.

Only numbers followed by "جنيه" count as prices: a capacity ("238 لتر") or a pack size
("80 ورقة") is part of the product name, not a second price.

    python3 build/check-hub-line-prices.py [--verbose]
"""
import glob
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRFULL = re.compile(r'<tr\b([^>]*)>(.*?)</tr>', re.S)
DN = re.compile(r'data-n="([^"]*)"')
PRICE = re.compile(r'([\d٠-٩][\d,٠-٩]*)\s*(?:جنيه|ج\.م)')
LINE = re.compile(r'(?:أرخص موديل|أغلى موديل|نص المدى)\s*:[^<\n]*')
NAMED = re.compile(r'(?:أرخص موديل|أغلى موديل)\s*:\s*(.*?)\s*بسعر')


def norm(s):
    s = html.unescape(s)
    s = re.sub(r'<[^>]+>', ' ', s)
    s = s.replace('ـ', '').replace('\u200f', '').replace('\u200e', '')
    s = re.sub(r'[\u064B-\u0652]', '', s)
    return re.sub(r'\s+', ' ', s).strip()


def digits(s):
    return s.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')).replace(',', '')


def main():
    verbose = '--verbose' in sys.argv
    pages = sorted(glob.glob(os.path.join(ROOT, 'prices', '**', 'index.html'), recursive=True))
    faults = 0
    lines_seen = 0
    for path in pages:
        t = open(path, encoding='utf-8').read()
        if 'موديل:' not in t and 'نص المدى' not in t:
            continue
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        rows = [norm(n) for n in DN.findall(t) if norm(n)]
        for raw in LINE.findall(t):
            line = norm(raw)
            if not line:
                continue
            lines_seen += 1
            prices = sorted({digits(m) for m in PRICE.findall(line)}, key=lambda x: int(x))
            if len(prices) > 1:
                faults += 1
                print('FAULT %s: two prices in one line (%s): %s' % (rel, ' / '.join(prices), line[:140]))
                continue
            m = NAMED.search(line)
            if m and rows:
                name = norm(m.group(1))
                if len(name) > 3 and not any(name in r or r in name for r in rows):
                    faults += 1
                    print('FAULT %s: line names a model that is not a row here: %s' % (rel, name[:90]))
    if verbose:
        print('hub lines: %d checked on %d hub pages' % (lines_seen, len(pages)))
    print('hub line prices: %d hub pages · %d line(s) checked · %d fault(s)' % (len(pages), lines_seen, faults))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
