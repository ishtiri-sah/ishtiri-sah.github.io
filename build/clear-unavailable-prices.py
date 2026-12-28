#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Take the price out of every place on a page that still shows one for an unavailable product.

main, 28 Dec, c21: the mophie card says «المنتج مش متاح حاليًا» and the page showed 2,039 in
the pick list, the marks row, the specs table and the summary sentence. The card is the record;
when it has no price, nothing on the page may imply one.

    python3 build/clear-unavailable-prices.py [--apply]
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unavailable_prices as U  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
MK = re.compile(r'<span class="mk[^"]*">([\d٠-٩][\d,٠-٩]*)\s*ج\.م</span>')
BUY = re.compile(r'بـ?\s*[\d٠-٩][\d,٠-٩]*\s*(?:جنيه|ج\.م)')


def main():
    fixed = 0
    pages = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'c*.html'))):
        t = open(path, encoding='utf-8').read()
        cards = U.cards_of(t)
        gone = [(i, c) for i, c in enumerate(cards)
                if c['price'] is None and U.UNAVAIL.search(c['body'])]
        if not gone:
            continue
        before = t
        for i, c in gone:
            a, b = c['span']
            body = t[a:b]
            body = MK.sub('<span class="mk">غير متاح</span>', body)
            body = re.sub(r'<b>\s*[\d٠-٩][\d,٠-٩]*\s*ج\.م\s*</b>', '<b>غير متاح</b>', body)
            t = t[:a] + body + t[b:]
        # the pick list: a line that names the model may not carry its old price
        for _, c in gone:
            if not c['model']:
                continue

            def li(m):
                nonlocal fixed
                s = m.group(0)
                if c['model'] in s and U.MONEY.search(s):
                    fixed += 1
                    return BUY.sub('(مش متاح حاليًا)', s)
                return s
            t = re.sub(r'<li>.*?</li>', li, t, flags=re.S)
        # the specs price row: this product's column says «غير متاح»
        m, cells = U.price_row_cells(t)
        if m:
            new = m.group(0)
            for i, _ in gone:
                col = i  # price_row_cells already skips the row label
                if col < len(cells) and U.MONEY.search(cells[col]):
                    new = new.replace('<td>%s</td>' % cells[col], '<td>غير متاح</td>', 1)
                    fixed += 1
            t = t[:m.start()] + new + t[m.end():]
        # a price still spelled out in a pick line or a sentence for a product that is gone:
        # «بـ3,500 جنيه (آخر قراية، مش معروض)» and «آخر قراية ليها 5,689 جنيه» (c40, 28 Dec)
        for pat, rep in ((r'بـ\s*[\d٠-٩][\d,٠-٩]*\s*جنيه\s*(?=\(آخر قراية)', ''),
                         (r'(آخر قراية\s*(?:ليها|له|كانت)?\s*)[\d٠-٩][\d,٠-٩]*\s*جنيه', r'\1'),
                         (r'\s{2,}', ' ')):
            new_t, k = re.subn(pat, rep, t)
            if k:
                fixed += k
                t = new_t
        # the summary sentence: drop the numbers of the products that have none
        def sm(m):
            nonlocal fixed
            nums = re.findall(r'[\d٠-٩][\d,٠-٩]*', m.group(2))
            if len(nums) != len(cards):
                return m.group(0)
            keep = [n for i, n in enumerate(nums) if i not in [j for j, _ in gone]]
            if len(keep) == len(nums):
                return m.group(0)
            fixed += 1
            return m.group(1) + ' و'.join(keep)
        t = U.SUM.sub(sm, t)
        if t != before:
            pages += 1
            print('%s: cleared' % os.path.basename(path))
            if APPLY:
                open(path, 'w', encoding='utf-8').write(t)
    print('%s: %d place(s) on %d page(s)' % ('applied' if APPLY else 'dry run', fixed, pages))
    return 0


if __name__ == '__main__':
    sys.exit(main())
