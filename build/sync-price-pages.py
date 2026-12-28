#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Put every recorded read on its own page, without a patch.

main, 28 Dec: the refresh patches carry HTML, and HTML from a different tree never applies. The
record is the truth: `build/data/price-history.jsonl` holds the price, the store, the read time
and whether the store still sells it. This walks the newest record of every price page and writes
it where a reader sees it — the price block, the read line, the description tags, the schema offer
and the availability notice — and the section data file the hub tables are built from.

    python3 build/sync-price-pages.py            # report only
    python3 build/sync-price-pages.py --apply
    python3 build/sync-price-pages.py --only prices/chargers --apply
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
ONLY = None
if '--only' in sys.argv:
    ONLY = sys.argv[sys.argv.index('--only') + 1]

OUT = ('out_of_stock', 'out', 'unavailable', 'not_listed')
NOTICE = 'غير متوفر حاليًا'
MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس',
          'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']


def newest():
    out = {}
    for line in open('build/data/price-history.jsonl', encoding='utf-8'):
        if not line.strip():
            continue
        try:
            o = json.loads(line)
        except ValueError:
            continue
        page = o.get('page') or ''
        if not page.startswith('prices/') or o.get('price') in (None, ''):
            continue
        if page not in out or o.get('read_at', '') > out[page].get('read_at', ''):
            out[page] = o
    return out


def ar_date(read_at):
    y, m, d = read_at[:10].split('-')
    return '%d %s %s' % (int(d), MONTHS[int(m) - 1], y)


def ar_clock(read_at):
    hh, mm = read_at[11:16].split(':')
    h = int(hh)
    half = 'صباحًا' if h < 12 else 'مساءً'
    h12 = h if 1 <= h <= 12 else (h - 12 if h > 12 else 12)
    return '%d:%s' % (h12, mm), half


def store_label(store):
    s = (store or '').strip()
    return {'2b': '2B', 'raneen': 'رنين', 'samsung': 'سامسونج مصر', 'btech': 'بي تك'}.get(s.lower(), s or 'المتجر')


def sync_page(path, rec):
    text = open(path, encoding='utf-8').read()
    new = text
    price = '{:,}'.format(rec['price'])
    date = ar_date(rec['read_at'])
    clock, half = ar_clock(rec['read_at'])
    store = store_label(rec.get('store'))
    oos = (rec.get('available') or '') in OUT

    # 1. the price box
    new = re.sub(r'(class="pnum">\s*)[\d,]+', lambda m: m.group(1) + price, new, count=1)
    new = re.sub(r'(class="plab">)[^<]*', lambda m: m.group(1) + 'السعر على ' + store, new, count=1)
    av = (rec.get('available') or '').lower()
    if oos:
        state = 'غير متوفر وقت القراءة'
    elif av in ('in_stock', 'in', 'in stock'):
        state = 'متوفر في المخزن'
    else:
        state = 'حالة المخزون مش مقروءة'
    new = re.sub(r'(class="psrc">)[^<]*',
                 lambda m: '%s%s · %s جنيه · %s · مقروء %s الساعة %s %s بتوقيت القاهرة، '
                           % (m.group(1), store, price, state, date, clock, half), new, count=1)
    # 2. the same claim in the description tags
    new = re.sub(r'[\d,]+(\s*جنيه،\s*مقروء\s*)\d{1,2}\s+\S+\s+\d{4}',
                 lambda m: price + m.group(1) + date, new)
    new = re.sub(r'(مقروء\s*)\d{1,2}\s+\S+\s+\d{4}(\s*مع المواصفات)',
                 lambda m: m.group(1) + date + m.group(2), new)
    # 3. the schema offer
    new = re.sub(r'("price":\s*")\d+(")', lambda m: m.group(1) + str(rec['price']) + m.group(2), new, count=1)
    new = re.sub(r'"availability":\s*"https://schema.org/\w+"',
                 '"availability": "https://schema.org/%s"' % ('OutOfStock' if oos else 'InStock'), new, count=1)
    # 4. the availability notice above the price
    has_notice = NOTICE in new
    if oos and not has_notice:
        block = ('<div class="unavail" style="border:2px solid #b45309;background:#fff7ed;border-radius:12px;'
                 'padding:12px 14px;margin:10px 0 14px"><b style="color:#b45309">%s</b> · المتجر مش عارضه '
                 'للبيع. آخر سعر مقروء %s جنيه بتاريخ %s.</div>' % (NOTICE, price, date))
        new = re.sub(r'(<div class="pbx")', block + r'\1', new, count=1)
    if not oos and has_notice:
        new = re.sub(r'<div class="unavail"[^>]*>.*?</div>', '', new, count=1, flags=re.S)
    return text, new


def sync_section(rec_by_page):
    """the hub tables read the section data file, so it carries the same numbers"""
    changed = 0
    for f in glob.glob('build/data/section-*.json'):
        try:
            data = json.load(open(f, encoding='utf-8'))
        except ValueError:
            continue
        if not isinstance(data, list):
            continue
        sec = os.path.basename(f)[len('section-'):-len('.json')]
        dirty = False
        for r in data:
            if not isinstance(r, dict) or 'slug' not in r:
                continue
            page = 'prices/%s/%s.html' % (sec, r['slug'])
            rec = rec_by_page.get(page)
            if not rec:
                continue
            if r.get('price') != rec['price']:
                r['price'] = rec['price']
                dirty = True
            date = ar_date(rec['read_at'])
            if r.get('date') != date:
                r['date'] = date
                dirty = True
            clock, half = ar_clock(rec['read_at'])
            if r.get('clock', '')[:5] != rec['read_at'][11:16]:
                r['clock'] = clock + ':00'
                r['half'] = half
                dirty = True
        if dirty:
            changed += 1
            if APPLY:
                json.dump(data, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            print('section data updated:', f)
    return changed


def main():
    recs = newest()
    pages = sorted(glob.glob('prices/**/*.html', recursive=True))
    changed = []
    for p in pages:
        if p.endswith('index.html'):
            continue
        if ONLY and not p.startswith(ONLY.rstrip('/') + '/'):
            continue
        rec = recs.get(p)
        if not rec:
            continue
        old, new = sync_page(p, rec)
        if new != old:
            changed.append(p)
            if APPLY:
                open(p, 'w', encoding='utf-8').write(new)
    print('sync-price-pages: %d page(s) %s' % (len(changed), 'written' if APPLY else 'to write'))
    for c in changed[:8]:
        print(' ', c)
    n = sync_section(recs)
    print('sync-price-pages: %d section data file(s) %s' % (n, 'written' if APPLY else 'to write'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
