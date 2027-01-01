#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Compose the price-drop messages. It never sends one.

Main, 1 Jan 2027: "أي منتج سعره نزل، يطلع في رسالة للقناة/القايمة — صياغة قصيرة فيها المنتج والسعر
القديم والجديد واللينك. بدون أي إرسال لحد دلوقتي — جهّز الميكانيزم وخلّيه يبني الرسالة بس."

So this reads build/data/price-history.jsonl, finds every page whose newest logged price is lower
than the price before it, and writes the message text to build/data/price-drops.json plus a plain
text file a human can paste. Sending is a separate decision that belongs to main; there is no
network call here at all.

    python3 build/price-drop-report.py [--days 7] [--min-percent 0] [--limit 50]
"""
import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
SRC = 'build/data/price-history.jsonl'
OUT_JSON = 'build/data/price-drops.json'
OUT_TXT = 'build/data/price-drops.txt'
SITE = 'https://ishtiri-sah.github.io/'
MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
          'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}


def parse(s):
    s = (s or '').strip()
    if not s:
        return None
    try:
        return datetime.date.fromisoformat(s[:10])
    except ValueError:
        pass
    parts = s.replace('،', ' ').split()
    for i in range(len(parts) - 2):
        if parts[i].isdigit() and parts[i + 1] in MONTHS and parts[i + 2].isdigit():
            return datetime.date(int(parts[i + 2]), MONTHS[parts[i + 1]], int(parts[i]))
    return None


def title_of(page):
    """The page's own H1, so the message names the product the way the page does."""
    for cand in (page, page + 'index.html' if page.endswith('/') else page):
        try:
            s = open(cand, encoding='utf-8', errors='ignore').read(12000)
        except OSError:
            continue
        m = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)
        if m:
            t = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', m.group(1))).strip()
            # the page's H1 is written for a search result ("سعر … في مصر"); the message needs the
            # product, so the frame comes off and the name stays
            t = re.sub(r'^سعر\s+', '', t)
            t = re.sub(r'\s+في مصر$', '', t)
            return t
    return page


def egp(n):
    try:
        return '{:,}'.format(int(round(float(n))))
    except (TypeError, ValueError):
        return str(n)


def main():
    days, min_pct, limit = 7, 0.0, 50
    a = sys.argv[1:]
    if '--days' in a:
        days = int(a[a.index('--days') + 1])
    if '--min-percent' in a:
        min_pct = float(a[a.index('--min-percent') + 1])
    if '--limit' in a:
        limit = int(a[a.index('--limit') + 1])

    rows = {}
    for line in open(SRC, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        page = r.get('page') or ''
        d = parse(r.get('read_at'))
        if not page or not d or r.get('price') in (None, ''):
            continue
        # a comparison page carries a different product on every read, so its "price" is not one
        # product's price and a difference between two reads is not a drop
        if not page.startswith('prices/') or page.endswith('index.html') or page.startswith('prices/home/'):
            continue
        try:
            price = float(r.get('price'))
        except (TypeError, ValueError):
            continue
        rows.setdefault(page, []).append((d, r.get('logged_at') or '', price, bool(r.get('available', True))))

    today = datetime.date.today()
    drops = []
    for page, reads in rows.items():
        reads.sort(key=lambda x: (x[0], x[1]))
        # the newest read, and the newest read before it that carried a different price
        if len(reads) < 2:
            continue
        newest = reads[-1]
        if not newest[3]:
            continue
        prev = None
        for d, _, price, avail in reversed(reads[:-1]):
            if avail and abs(price - newest[2]) > 0.5:
                prev = (d, price)
                break
        if not prev:
            continue
        old, new = prev[1], newest[2]
        if new >= old:
            continue
        pct = (old - new) / old * 100.0
        if pct < min_pct:
            continue
        if (today - newest[0]).days > days:
            continue
        drops.append({
            'page': page,
            'url': SITE + page.lstrip('./'),
            'title': title_of(page),
            'old_price': int(round(old)),
            'new_price': int(round(new)),
            'drop': int(round(old - new)),
            'percent': round(pct, 1),
            'read_on': newest[0].isoformat(),
            'previous_read_on': prev[0].isoformat(),
        })

    drops.sort(key=lambda d: (-d['percent'], -d['drop']))
    drops = drops[:limit]
    for d in drops:
        d['message'] = ('📉 %s\nمن %s إلى %s جنيه (نزل %s%%)\nالسعر مقروء %s\n%s'
                        % (d['title'], egp(d['old_price']), egp(d['new_price']), d['percent'],
                           d['read_on'], d['url']))
    payload = {'generated_at': datetime.datetime.now().isoformat(timespec='seconds'),
               'window_days': days, 'min_percent': min_pct, 'count': len(drops), 'drops': drops}
    with open(OUT_JSON, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    with open(OUT_TXT, 'w', encoding='utf-8') as f:
        f.write('\n\n'.join(d['message'] for d in drops) + ('\n' if drops else ''))
    print('price drops: %d pages read · %d drops in the last %d days · written to %s and %s'
          % (len(rows), len(drops), days, OUT_JSON, OUT_TXT))
    for d in drops[:5]:
        print('---')
        print(d['message'])
    return 0


if __name__ == '__main__':
    sys.exit(main())
