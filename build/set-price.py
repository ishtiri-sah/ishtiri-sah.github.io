#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Write one page's newly read price, everywhere on that page, with its read time.

    python3 build/set-price.py --page prices/x.html --price 3199 \
        --list-price 3519 --read-at 2026-12-18T09:40:12 [--apply]

Takes explicit pages only, never a glob. Without --apply it prints what would change.
The price, the list price, the read date and the read clock all come from the arguments;
nothing is inferred from the old page text.
"""
import argparse, datetime, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
          'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']


def money(n):
    return '{:,}'.format(int(n))


def arabic_date(d):
    return '%d %s %d' % (d.day, MONTHS[d.month - 1], d.year)


def arabic_clock(d):
    h = d.hour % 12 or 12
    half = 'صباحًا' if d.hour < 12 else 'مساءً'
    return '%d:%02d:%02d %s' % (h, d.minute, d.second, half)


def one(pattern, repl, text, flags=re.S):
    new, n = re.subn(pattern, repl, text, flags=flags)
    return new, n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--page', required=True)
    ap.add_argument('--price', required=True, type=int)
    ap.add_argument('--list-price', type=int, default=0)
    ap.add_argument('--read-at', required=True)
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()

    path = a.page if os.path.isabs(a.page) else os.path.join(ROOT, a.page)
    s = open(path, encoding='utf-8').read()
    d = datetime.datetime.strptime(a.read_at, '%Y-%m-%dT%H:%M:%S')
    date_s, clock_s = arabic_date(d), arabic_clock(d)
    price_s = money(a.price)
    pold = ' <span class="pold">قبل الخصم %s جنيه</span>' % money(a.list_price) if a.list_price else ''
    counts = {}

    s, counts['pnum'] = one(r'<p class="pnum">.*?</p>',
                            '<p class="pnum">%s جنيه%s</p>' % (price_s, pold), s)
    s, counts['psrc'] = one(r'(<p class="psrc">)مقروء [^<]*?بتوقيت القاهرة',
                            r'\1مقروء %s الساعة %s بتوقيت القاهرة' % (date_s, clock_s), s)
    s, counts['updline'] = one(r'(<p class="updline">آخر تحديث للصفحة: )[^<]*(</p>)',
                               r'\g<1>%s، %s بتوقيت القاهرة.\g<2>' % (date_s, clock_s), s)
    s, counts['meta'] = one(r'(<div class="meta">بقلم محمود صلاح \| آخر تحديث )[^<]*(</div>)',
                            r'\g<1>%s\g<2>' % date_s, s)
    s, counts['descr'] = one(r'(على [^ <]+ )[\d,]+ جنيه، مقروء \d{1,2} [^ ]+ \d{4}',
                             r'\g<1>%s جنيه، مقروء %s' % (price_s, date_s), s)
    s, counts['jsonld'] = one(r'"price": "\d+(?:\.\d+)?"', '"price": "%d"' % a.price, s)
    s, counts['intro'] = one(r'سعره [\d,]+ جنيه على ([^،]+)، والسعر ده مقروء \d{1,2} [^ ]+ \d{4} الساعة [^.]+\.',
                             'سعره %s جنيه على \\1، والسعر ده مقروء %s الساعة %s.' % (price_s, date_s, clock_s), s)

    print(a.page)
    for k in ('pnum', 'psrc', 'updline', 'meta', 'descr', 'jsonld', 'intro'):
        print('  %-8s %d' % (k, counts[k]))
    if a.apply:
        open(path, 'w', encoding='utf-8').write(s)
        print('  written')


if __name__ == '__main__':
    main()
