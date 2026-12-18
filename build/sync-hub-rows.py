#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Make a section hub's price and date cells match the product page they link to.

    python3 build/sync-hub-rows.py --page prices/mobiles/index.html [--page ...] [--apply]

Takes explicit pages, never a glob. Each table row whose link points at a product page
gets that page's own price and read date, so a hub can never quote a price the page
below it has already changed. Without --apply it prints what would change.
"""
import argparse, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def facts(path):
    s = open(path, encoding='utf-8').read()
    p = re.search(r'<p class="pnum">([\d,]+) جنيه', s)
    d = re.search(r'مقروء (\d{1,2} [^\s<]+ \d{4}) الساعة (\d{1,2}:\d{2}:\d{2} (?:صباحًا|مساءً))', s)
    stamp = '%s، %s' % (d.group(1), d.group(2)) if d else None
    return (p.group(1) if p else None), stamp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--page', action='append', required=True)
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()
    changed = 0
    for rel in a.page:
        hub = os.path.join(ROOT, rel)
        s = open(hub, encoding='utf-8').read()
        orig = s
        base = os.path.dirname(hub)
        for row in re.findall(r'<tr>.*?</tr>', s, re.S):
            m = re.search(r'href="([^"#]+\.html)"', row)
            if not m:
                continue
            tgt = os.path.normpath(os.path.join(base, m.group(1)))
            if not os.path.exists(tgt):
                continue
            price, date = facts(tgt)
            if not price:
                continue
            new = row
            if '<td class="num">' in row:
                new = re.sub(r'(<td class="num">)[\d,]+ جنيه(</td>)', r'\g<1>%s جنيه\g<2>' % price, new)
            if date:
                new = re.sub(r'(<td>)\d{1,2} [^<]*?(?:يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر)[^<]*?(</td>)',
                             r'\g<1>%s\g<2>' % date, new)
            if new != row:
                s = s.replace(row, new)
                changed += 1
                print('%s: %s -> %s / %s' % (rel, m.group(1), price, date))
        if s != orig and a.apply:
            open(hub, 'w', encoding='utf-8').write(s)
    print('%d rows %s' % (changed, 'written' if a.apply else 'would change'))


if __name__ == '__main__':
    main()
