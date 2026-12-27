#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A tile that quotes a shop price carries the number and the date of the read that backs it.

Comparison pages quote a shop page directly: «<b>1,749 ج.م</b> … السعر مقروء 21 ديسمبر 2026».
That quote is written by hand when the page is built, so when the shop price moves the tile keeps
the old number while the page it links shows the new one, and the same product has two prices on
the site. apply-reads.py only knows the single-product layout (class="pnum"); this script owns the
tile layout, and it writes the read into price-history.jsonl so every other sync sees it.

    python3 build/apply-quote-tiles.py --file build/data/tile-reads.json [--apply]

Reads: [{url, price, was|null, date: "22 ديسمبر 2026", clock, half, note|null}]
"""
import datetime
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'ابريل': 4, 'مايو': 5, 'يونيو': 6,
          'يوليو': 7, 'أغسطس': 8, 'اغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'اكتوبر': 10,
          'نوفمبر': 11, 'ديسمبر': 12}
# the tile: a price block whose product link is followed by the «السعر مقروء» stamp
TILE = re.compile(
    r'<div class="priceline"><b>([\d,]+) ج\.م</b>'
    r'(?:<span class="was">([\d,]+) ج\.م</span>)?'
    r'(?:<span class="disc-ar">خصم (\d+)%</span>)?'
    r'(<a href="(https?://[^"]+)"[^>]*>صفحة المنتج على [^<]+</a>)'
    r'<span class="stamp">(.*?)</span>', re.S)
STAMP_DATE = re.compile(r'(السعر مقروء\s*)(\d{1,2})\s+(\S+)\s+(\d{4})')


def iso_date(ar):
    m = re.match(r'(\d{1,2})\s+(\S+)\s+(\d{4})', ar)
    return '%s-%02d-%02d' % (m.group(3), MONTHS[m.group(2)], int(m.group(1)))


def clock24(clock, half):
    h, mi = [int(x) for x in clock.split(':')[:2]]
    if half.startswith('مساء') and h < 12:
        h += 12
    if half.startswith('صباح') and h == 12:
        h = 0
    return '%02d:%02d' % (h, mi)


def main():
    apply = '--apply' in sys.argv
    path = None
    for i, a in enumerate(sys.argv):
        if a == '--file' and i + 1 < len(sys.argv):
            path = sys.argv[i + 1]
    if not path:
        print('need --file')
        return 2
    reads = json.load(open(path, encoding='utf-8'))
    want = {}
    for r in reads:
        want[r['url'].split('?')[0].rstrip('/')] = r
    touched, rows = 0, []
    for p in sorted(glob.glob(os.path.join(ROOT, '*.html'))) + \
            sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        t = open(p, encoding='utf-8').read()
        if 'class="priceline"' not in t:
            continue
        out, last, hit = [], 0, False
        for m in TILE.finditer(t):
            url = m.group(5).split('?')[0].rstrip('/')
            r = want.get(url)
            if not r:
                continue
            price = '{:,}'.format(r['price'])
            was = r.get('was')
            body = '<b>%s ج.م</b>' % price
            if was and was > r['price']:
                pct = int(round((was - r['price']) * 100.0 / was))
                body += '<span class="was">%s ج.م</span><span class="disc-ar">خصم %d%%</span>' % (
                    '{:,}'.format(was), pct)
            stamp = m.group(6)
            new_stamp, n = STAMP_DATE.subn(lambda s: '%s%s %s %s' % (
                s.group(1), r['date'].split()[0], r['date'].split()[1], r['date'].split()[2]),
                stamp, count=1)
            if not n:
                continue
            if r.get('note'):
                new_stamp = re.sub(r'<span class="note">.*?</span>', '', new_stamp)
                new_stamp += '<span class="note">%s</span>' % r['note']
            new_tile = '<div class="priceline">%s%s<span class="stamp">%s</span>' % (
                body, m.group(4), new_stamp)
            if new_tile != m.group(0):
                out.append(t[last:m.start()])
                out.append(new_tile)
                last = m.end()
                hit = True
                rows.append(dict(page=rel, store='2b', price=r['price'], was=was,
                                 available='in_stock' if not r.get('note') else 'delisted',
                                 read_at='%sT%s' % (iso_date(r['date']), clock24(r['clock'], r['half'])),
                                 source=url, seller=None,
                                 logged_at=datetime.datetime.now().isoformat(timespec='seconds')))
        if hit:
            out.append(t[last:])
            touched += 1
            if apply:
                open(p, 'w', encoding='utf-8').write(''.join(out))
    seen = set()
    if os.path.exists(LOG):
        for line in open(LOG, encoding='utf-8'):
            try:
                o = json.loads(line)
            except ValueError:
                continue
            seen.add((o.get('page'), o.get('read_at')))
    fresh = [r for r in rows if (r['page'], r['read_at']) not in seen]
    if apply:
        with open(LOG, 'a', encoding='utf-8') as fh:
            for r in fresh:
                fh.write(json.dumps(r, ensure_ascii=False) + '\n')
    print('quote tiles: %d pages touched · %d history rows%s'
          % (touched, len(fresh), '' if apply else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
