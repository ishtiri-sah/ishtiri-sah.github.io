#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: every price a page shows must be in the history log, on the date the page prints.

The failure this catches: a round applies reads to the pages but never runs record-price, so the
pages carry today's price and today's date while the log still holds last week's reading. The
pages look right, the numbers reported are wrong, and the next round re-reads the same pages as
if they were stale.

    python3 build/check-history-logged.py
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
          'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}


def page_read_date(s):
    """The date the page says its price was read, or None when it prints none."""
    # only the page's own read line counts: the first «مقروء» after its price box. A comparison
    # list further down names other products' read dates and must not be read as this page's.
    i = s.find('class="pnum"')
    if i < 0:
        return None
    window = s[i:i + 600]
    m = re.search(r'مقروء[^<]{0,20}?(\d{1,2})\s+(\S+)\s+(\d{4})', window.translate(AR))
    if not m:
        return None
    mo = MONTHS.get(m.group(2))
    if not mo:
        return None
    return '%s-%02d-%02d' % (m.group(3), mo, int(m.group(1)))


def main():
    logged = set()
    for line in open(os.path.join(ROOT, 'build', 'data', 'price-history.jsonl'), encoding='utf-8'):
        try:
            o = json.loads(line)
        except Exception:
            continue
        if o.get('page') and o.get('read_at'):
            logged.add((o['page'], o['read_at'][:10]))
    faults = []
    checked = 0
    for p in glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True):
        s = open(p, encoding='utf-8').read()
        if 'data-delisted="1"' in s or 'class="pnum"' not in s:
            continue
        if 'data-stale="1"' in s:
            continue
        rel = os.path.relpath(p, ROOT)
        d = page_read_date(s)
        if not d:
            continue
        checked += 1
        if (rel, d) not in logged:
            faults.append('%s prints a %s read that the history log never recorded' % (rel, d))
    for f in faults[:20]:
        print(f)
    print('history logged: %d pages checked · %d faults' % (checked, len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
