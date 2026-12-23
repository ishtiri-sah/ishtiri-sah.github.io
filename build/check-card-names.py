#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a page's structured data names the products on the page, and shows what it claims to answer.

Main, 23 Dec:
  * «أي صفحة مقارنة لازم أسماء منتجات الـItemList والـFAQ تطابق الكروت اللي على الصفحة بالظبط —
    اسم زيادة أو اسم مش موجود = الصفحة تفشل ومتتنشرش.»
  * «ضيفه للبوابة: أي سؤال في الـschema مش ظاهر على الصفحة = فشل.»

Both were broken site-wide on the same day: 55 of 79 comparison pages had an ItemList or an FAQ
naming products from an earlier version of the page, and no page showed a single FAQ answer to a
visitor. The gate starts from the page list and reads what the visitor reads.

    python3 build/check-card-names.py
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cardnames import (cards, faq_entries, flat, foreign_tokens,  # noqa: E402
                       item_names)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = re.compile(r'<script\b.*?</script>', re.S)


def main():
    faults = []
    comparison = faq_pages = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
        rel = os.path.basename(path)
        h = open(path, encoding='utf-8').read()
        names = cards(h)
        listed = item_names(h)
        entries = faq_entries(h)
        if names:
            comparison += 1
            for name in listed:
                if name not in names:
                    faults.append('%s: ItemList names «%s», which is not a card on the page'
                                  % (rel, name))
            for name in names:
                if listed and name not in listed:
                    faults.append('%s: the card «%s» is missing from the ItemList' % (rel, name))
            cardtext = ' '.join(names)
            for question, answer in entries:
                for tok in foreign_tokens(question + ' ' + answer, cardtext):
                    faults.append('%s: the FAQ names «%s», which belongs to no card on the page'
                                  % (rel, tok))
        if entries:
            faq_pages += 1
            visible = flat(SCRIPT.sub(' ', h))
            for question, answer in entries:
                if flat(question) not in visible:
                    faults.append('%s: the FAQ asks «%s» and the page never shows it'
                                  % (rel, flat(question)[:60]))
                elif flat(answer) not in visible:
                    faults.append('%s: the FAQ answers «%s» and the page never shows the answer'
                                  % (rel, flat(question)[:60]))
    if faults:
        print('card names: %d fault(s) · %d comparison page(s), %d with a FAQ'
              % (len(faults), comparison, faq_pages))
        for f in faults[:25]:
            print('  ' + f)
        return 1
    print('card names: %d comparison page(s), every ItemList and FAQ name is a card on its page; '
          '%d page(s) with a FAQ, every question and answer is on the page'
          % (comparison, faq_pages))
    return 0


if __name__ == '__main__':
    sys.exit(main())
