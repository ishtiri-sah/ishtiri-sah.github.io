#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يقرا سعر كل صفحة عليها سعر من المتجر نفسه، ويقول اللي اتغيّر.

    python3 build/refresh-prices.py --folder prices/monitors [--apply] [--max-age 3]

لكل صفحة فيها لينك منتج على متجر بنتابعه (2B أو رنين): بيفتح صفحة المتجر، بيقرا
السعر المعروض، ويقارنه بالسعر المكتوب على صفحتنا. من غير --apply بيقول الفرق بس
(تقرير)، ومع --apply بيحدّث الرقم في الصفحة وفي JSON-LD وتاريخ القراءة.

القاعدة: مفيش رقم بيتغيّر من غير قراءة. لو الصفحة مش مقروءة، الصفحة بتفضل زي ما هي
وبتتكتب في التقرير كـ«مش مقروءة».
"""
import argparse, glob, json, os, re, subprocess, datetime, concurrent.futures as cf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
MONTHS = {1: 'يناير', 2: 'فبراير', 3: 'مارس', 4: 'أبريل', 5: 'مايو', 6: 'يونيو',
          7: 'يوليو', 8: 'أغسطس', 9: 'سبتمبر', 10: 'أكتوبر', 11: 'نوفمبر', 12: 'ديسمبر'}
PRICE = re.compile(r'class="pnum">([\d,]+) جنيه')
URL = re.compile(r'href="(https://(?:2b\.com\.eg|www\.raneen\.com)/[^"]+)"')
READ = re.compile(r'مقروء (\d{1,2}) (\w+) (\d{4})')
# main, 2 Jan: the date moved and the clock stayed behind, so a page could print a read time
# in the future and record-price refused the row. The clock is part of the read: write both.
STAMP = re.compile(r'(مقروء\s+\d{1,2}\s+\w+\s+\d{4}\s+الساعة\s+)\d{1,2}:\d{2}(?::\d{2})?\s*(?:صباحاً|مساءً)')


def stamp(t, day, clock):
    t = re.sub(r'مقروء (\d{1,2}) (\w+) (\d{4})', 'مقروء %s' % day, t)
    return STAMP.sub(lambda m: m.group(1) + clock, t)


def sh(a):
    return subprocess.run(a, capture_output=True, text=True).stdout


def store_price(url):
    u = url + ('&' if '?' in url else '?') + 'cb=1'
    try:
        t = json.loads(sh(['tools', 'web_fetch', '--url', u, '--json']))[0].get('text') or ''
    except Exception:
        return None, None
    t = t.translate(AR)
    # 28 Dec: raneen's /en/ pages print «EGP 1,334 EGP 1,140 15% off», so the current price is the
    # second number. Reading only «جنيه» left all 180 charger pages unreadable.
    m = (re.search(r'Special Price\s*EGP\s*([\d,]+)', t)
         or re.search(r'سعر خاص[^\d]{0,6}([\d,]+)', t)
         or re.search(r'Regular Price\s*EGP\s*([\d,]+)', t)
         or re.search(r'السعر العادي[^\d]{0,6}([\d,]+)', t)
         or re.search(r'EGP\s*([\d,]+)', t))
    price = None
    if m:
        price = int(m.group(1).replace(',', ''))
    if price is None:
        m2 = re.search(r'"price"\s*:\s*"?([\d.]+)', t)
        price = int(float(m2.group(1))) if m2 else None
    stock = ('in' if ('أضف لسلة التسوق' in t or 'متوفر في المخزن' in t or 'Add to Cart' in t or 'In stock' in t
                      or re.search(r'"isAvailable"\s*:\s*true', t))
             else ('out' if re.search(r'"isAvailable"\s*:\s*false', t) else '?'))
    return price, stock


def ar_now():
    d = datetime.datetime.now()
    return '%d %s %d' % (d.day, MONTHS[d.month], d.year), '%d:%d %s' % (d.hour % 12 or 12, d.minute,
                                                                       'صباحاً' if d.hour < 12 else 'مساءً')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--folder', action='append', default=[])
    ap.add_argument('--emit', help='اكتب قايمة الصفحات والأسعار في الملف ده بدل ما تقرا من الشبكة')
    ap.add_argument('--live', help='اقرا الأسعار المقروءة من الملف ده (ناتج قراءة الشبكة)')
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--max-age', type=int, default=3)
    a = ap.parse_args()
    pages = []
    for f in a.folder:
        pages += [p for p in glob.glob(os.path.join(ROOT, f, '*.html'))
                  if not p.endswith('index.html')]
    rows = []
    for p in pages:
        t = open(p, encoding='utf-8').read()
        m, u = PRICE.search(t), URL.search(t)
        if not m or not u:
            continue
        rows.append({'page': os.path.relpath(p, ROOT), 'ours': int(m.group(1).replace(',', '')),
                     'url': u.group(1), 'text': t})
    if a.emit:
        json.dump([{'page': r['page'], 'ours': r['ours'], 'url': r['url']} for r in rows],
                  open(a.emit, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('wrote %s (%d pages)' % (a.emit, len(rows)))
        return
    if a.live:
        live_map = {x['url']: (x.get('price'), x.get('stock')) for x in json.load(open(a.live, encoding='utf-8'))}
        live = [live_map.get(r['url'], (None, None)) for r in rows]
    else:
        with cf.ThreadPoolExecutor(max_workers=6) as ex:
            live = list(ex.map(lambda r: store_price(r['url']), rows))
    day, clock = ar_now()
    changed = same = unread = 0
    for r, (price, stock) in zip(rows, live):
        if price is None:
            unread += 1
            print('UNREAD  %-52s' % r['page'])
            continue
        if price == r['ours']:
            same += 1
            print('same    %-52s %s' % (r['page'], price))
            if a.apply:
                t = stamp(r['text'], day, clock)
                open(os.path.join(ROOT, r['page']), 'w', encoding='utf-8').write(t)
            continue
        changed += 1
        print('CHANGED %-52s %s -> %s (stock %s)' % (r['page'], r['ours'], price, stock))
        if a.apply:
            t = r['text']
            t = re.sub(r'class="pnum">[\d,]+ جنيه', 'class="pnum">%s جنيه' % '{:,}'.format(price), t, count=1)
            t = re.sub(r'"price":\s*"[\d.]+"', '"price": "%d"' % price, t, count=1)
            t = stamp(t, day, clock)
            open(os.path.join(ROOT, r['page']), 'w', encoding='utf-8').write(t)
    print('\n%d صفحة · %d اتغيّر · %d زي ما هو · %d مش مقروء%s'
          % (len(rows), changed, same, unread, '' if a.apply else ' (dry run)'))


main()
