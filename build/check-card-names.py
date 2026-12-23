#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: the products in a comparison page's structured data are the products on the page.

Main, 23 Dec: «أي صفحة مقارنة لازم أسماء منتجات الـItemList والـFAQ تطابق الكروت اللي على الصفحة
بالظبط — اسم زيادة أو اسم مش موجود = الصفحة تفشل ومتتنشرش.» Two ways this breaks, and both were
live on 55 of 79 pages: the ItemList named products from an earlier version of the page, and the
FAQ answered questions about products the page does not compare.

The gate starts from the page list and reads what the visitor reads: the cards. An ItemList entry
with no card behind it fails, a card with no entry fails, and a model code in the FAQ that belongs
to no card fails. It prints the page and the offending name, so the fix is one lookup.

    python3 build/check-card-names.py
"""
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cardnames import cards, faq_entries, foreign_tokens, item_names  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    faults = []
    pages = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
        rel = os.path.basename(path)
        h = open(path, encoding='utf-8').read()
        names = cards(h)
        if not names:
            continue
        pages += 1
        listed = item_names(h)
        for name in listed:
            if name not in names:
                faults.append('%s: ItemList names «%s», which is not a card on the page' % (rel, name))
        for name in names:
            if listed and name not in listed:
                faults.append('%s: the card «%s» is missing from the ItemList' % (rel, name))
        cardtext = ' '.join(names)
        for question, answer in faq_entries(h):
            for tok in foreign_tokens(question + ' ' + answer, cardtext):
                faults.append('%s: the FAQ names «%s», which belongs to no card on the page'
                              % (rel, tok))
    if faults:
        print('card names: %d fault(s) on %d comparison page(s)' % (len(faults), pages))
        for f in faults[:25]:
            print('  ' + f)
        return 1
    print('card names: %d comparison page(s), every ItemList and FAQ name is a card on its page'
          % pages)
    return 0


if __name__ == '__main__':
    sys.exit(main())
