#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Keep a hub's written numbers equal to the models the hub actually lists.

The audio hub was written when the section had 7 models. It grew to 29 and the title, the meta
description and the opening sentence still said "7 موديلات من 999 جنيه" — a number nobody read
off the page it sits on. The rows are the count; the sentences follow them.

    python3 build/hub-facts.py [--apply]
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv

TITLE = re.compile(r'<title>.*?</title>', re.S)
DESC = re.compile(r'<meta (?:name="(?:twitter:)?description"|property="og:description") content="[^"]*">', re.S)
COUNTWORD = re.compile(r'([\d,]+)(\s+)(موديلات|موديل)')
RANGE = re.compile(r'(من\s*)([\d,]+)(\s*جنيه\s*لـ\s*)([\d,]+)')
CHEAPDEAR = re.compile(r'(أرخصهم\s*)([\d,]+)(\s*جنيه\s*وأغلاهم\s*)([\d,]+)')


def models(n):
    return 'موديل' if n >= 11 or n <= 2 else 'موديلات'


def rows_of(text):
    """Every product the hub lists, and the price of the ones whose row carries one."""
    vals, order, seen = [], [], set()
    for attrs, body in re.findall(r'<tr\b([^>]*)>(.*?)</tr>', text, re.S):
        m = re.search(r'data-p="(\d+)"', attrs)
        lk = re.search(r'<a href="([^"#]+\.html)"', body)
        if not lk:
            continue          # a comparison row is not a product
        key = lk.group(1)
        if key in seen:
            continue
        seen.add(key)
        order.append(key)
        if m:
            vals.append(int(m.group(1)))
    return order, vals


def main():
    changed = 0
    for hub in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', 'index.html'), recursive=True)):
        text = open(hub, encoding='utf-8').read()
        order, vals = rows_of(text)
        if len(vals) < 3:
            continue
        n, lo, hi = len(order), min(vals), max(vals)

        def fix_count(m):
            return ('%d%s%s' % (n, m.group(2), models(n))) if int(m.group(1).replace(',', '')) != n else m.group(0)

        def fix_range(m):
            return '%s%s%s%s' % (m.group(1), '{:,}'.format(lo), m.group(3), '{:,}'.format(hi))

        new = text
        for rx in (TITLE, DESC):
            def scoped(m, rx=rx):
                seg = m.group(0)
                seg = COUNTWORD.sub(fix_count, seg)
                seg = RANGE.sub(fix_range, seg)
                seg = CHEAPDEAR.sub(lambda x: '%s%s%s%s' % (x.group(1), '{:,}'.format(lo), x.group(3), '{:,}'.format(hi)), seg)
                return seg
            new = rx.sub(scoped, new)
        # the opening sentence of the section, where the range is spelled out in words
        new = RANGE.sub(fix_range, new)
        new = CHEAPDEAR.sub(lambda x: '%s%s%s%s' % (x.group(1), '{:,}'.format(lo), x.group(3), '{:,}'.format(hi)), new)
        if new != text:
            changed += 1
            if APPLY:
                open(hub, 'w', encoding='utf-8').write(new)
            print('%s: %d models, %s to %s' % (os.path.relpath(hub, ROOT), n, '{:,}'.format(lo), '{:,}'.format(hi)))
    print('%d hubs corrected%s' % (changed, '' if APPLY else ' (dry run)'))


if __name__ == '__main__':
    main()
