#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A card's date is the last real read of the product behind it, taken from that product's page.

Cards carried a hand-written "آخر تحديث" that stopped moving while the prices underneath were
re-read. This sets every card's date to the newest date its own target page states — its price
read line or its own update line — so a card can never claim an older read than its page.

    python3 build/card-dates.py [--apply]
"""
import glob, os, re, sys
import dates

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
          'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
DATE = re.compile(r'(\d{1,2})\s+(' + '|'.join(MONTHS) + r')\s+(\d{4})')


MARK = re.compile(r'(?:مقروء|مقروءة|آخر تحديث|اتقرأ)[^0-9٠-٩]{0,40}(\d{1,2}\s+(?:' + '|'.join(MONTHS) + r')\s+\d{4})')


def newest_date(text):
    """Only a date the page states as a read or an update counts — never a warranty or an expiry."""
    best = None
    for m in MARK.finditer(text.translate(AR)):
        d = (int(m.group(1).split()[-1]), MONTHS[m.group(1).split()[1]], int(m.group(1).split()[0]))
        if not best or d > best:
            best = d
    return best


def fmt(d):
    for name, num in MONTHS.items():
        if num == d[1]:
            return '%d %s %d' % (d[2], name, d[0])
    return None


def main():
    cache, changed = {}, 0
    for path in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
        h = open(path, encoding='utf-8').read()
        def fix(m):
            nonlocal changed
            card = m.group(0)
            link = re.search(r'<h3[^>]*>.*?href="([^"]+)"', card, re.S)
            if not link:
                return card
            target = os.path.join(ROOT, link.group(1).split('#')[0])
            if os.path.isdir(target):
                target = os.path.join(target, 'index.html')
            if not os.path.exists(target):
                return card
            if target not in cache:
                cache[target] = newest_date(open(target, encoding='utf-8').read())
            d = cache[target]
            if not d:
                return card
            # A card's date never moves backwards: compare through the shared date module, so an
            # Arabic-Indic date is read as a date and not as "no date".
            try:
                cur = dates.parse_one(card)
            except dates.BadDate as e:
                raise SystemExit('card-dates: %s (%s)' % (e, link.group(1)))
            if cur:
                ct = (cur[0].year, cur[0].month, cur[0].day)
                if ct > d:
                    print('kept the newer card date %s over %s: %s' % (ct, d, link.group(1)))
                    d = ct
            new = re.sub(r'(<span class="mdate"[^>]*>آخر تحديث )[^<]*(</span>)',
                         lambda mm: mm.group(1) + fmt(d) + mm.group(2), card)
            if new != card:
                changed += 1
            return new
        h2 = re.sub(r'<article class="(?:card|mcard)"[^>]*>.*?</article>', fix, h, flags=re.S)
        if APPLY and h2 != h:
            open(path, 'w', encoding='utf-8').write(h2)
    print('%d cards dated from their own page%s' % (changed, '' if APPLY else ' (dry run)'))


if __name__ == '__main__':
    main()
