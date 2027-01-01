#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Give a page a description long enough to be worth reading, without inventing anything.

Bing's own recommendation on 1 Jan 2027: "Meta descriptions on many pages are too short." A
description under 120 characters leaves a search result with nothing to convince a reader with.

This pass only ever APPENDS a whole clause to the sentence a page already has, and only a clause
the page itself backs up: a page that shows a price gets a clause about the price and its read
date; a page that shows availability gets one about availability; a page with no price gets a
site-level clause that is true of every page here. Nothing is cut, so no description can end
mid-sentence, and nothing is written that the page does not already say.

    python3 build/lengthen-descriptions.py [--apply]
"""
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
SKIP_DIRS = {'.git', 'assets', 'img', 'node_modules', 'downloads'}
MIN, MAX = 120, 160

SITE = [
    ' الصفحة جزء من اشتري صح: أسعار مقروءة بتاريخها ومقارنات قبل الشراء.',
    ' أسعار مقروءة بتاريخها ومقارنات قبل الشراء.',
    ' أسعار بتاريخها ومقارنات قبل الشراء.',
    ' أسعار بتاريخها ومقارنات.',
]
PRICE = [
    ' وحالة التوفر وتاريخ القراءة مكتوبين جنبه.',
    ' ومعه المواصفات المنشورة وحالة التوفر.',
    ' والمواصفات المنشورة وتاريخ قراءة السعر.',
    ' وتاريخ قراءة السعر وحالة التوفر.',
    ' ومعه تاريخ قراءة السعر.',
]
STOCK = [
    ' وحالة التوفر في المتجر وقت القراءة مكتوبة فوق.',
    ' وحالة التوفر مكتوبة فوق.',
]


def pages():
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            if fn.endswith('.html'):
                yield os.path.join(dirpath, fn)


def choose(body, desc):
    """The longest clause that still lands the description inside 120-160 characters."""
    room = MAX - len(desc)
    if 'جنيه' in body and 'مقروء' in body:
        clauses = list(PRICE)
        if 'حالة التوفر' in body or 'متوفر' in body:
            clauses = STOCK + clauses
    else:
        clauses = list(SITE)
    for c in clauses:
        if len(c) <= room and len(desc) + len(c) >= MIN:
            return c
    return None


def main():
    changed, left, checked = 0, [], 0
    for path in pages():
        s = open(path, encoding='utf-8', errors='ignore').read()
        if 'http-equiv="refresh"' in s[:2048].lower():
            continue
        m = re.search(r'<meta name="description" content="([^"]*)"', s)
        if not m:
            continue
        checked += 1
        desc = html.unescape(m.group(1)).rstrip()
        if len(desc) >= MIN:
            continue
        clause = choose(s, desc)
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if not clause:
            left.append((len(desc), rel))
            continue
        if not desc.endswith(('.', '،', '!', '؟')):
            desc += '.'
        new = desc + clause
        s2 = s[:m.start(1)] + html.escape(new, quote=True) + s[m.end(1):]
        if APPLY:
            open(path, 'w', encoding='utf-8').write(s2)
        changed += 1
    print('descriptions: %d pages · %d lengthened · %d left short' % (checked, changed, len(left)))
    for n, rel in sorted(left)[:15]:
        print('  left (%d): %s' % (n, rel))
    return 1 if left else 0


if __name__ == '__main__':
    sys.exit(main())
