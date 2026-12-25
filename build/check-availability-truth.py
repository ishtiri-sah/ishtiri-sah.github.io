#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The function that reads a page's state must be tested on both states, in one test.

«غير متوفر» contains «متوفر», so a check that looks for «متوفر» first reads every unavailable
page as available — it did, on 119 pages, and nothing failed. This asks the function the two
questions it exists to answer, and both must be right.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from availability_truth import page_says_out_of_stock

CASES = [
    ('<div class="unavail">غير متوفر حاليًا</div>', True, 'the notice'),
    ('<th>التوفر</th><td>غير متوفر</td>', False, 'a specs cell alone is not the page notice'),
    ('<!--unavailable-notice-->', True, 'the comment marker'),
    ('<p class="psrc">متوفر وقت القراءة</p>', False, 'available'),
    ('<th>التوفر</th><td>متوفر</td>', False, 'available in the specs cell'),
]


def main():
    bad = []
    for text, want, what in CASES:
        got = page_says_out_of_stock(text)
        if got != want:
            bad.append('%s: expected %s, got %s' % (what, want, got))
    for b in bad:
        print('FAULT ' + b)
    print('availability truth: %d cases checked · %d fault(s)' % (len(CASES), len(bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
