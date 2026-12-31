#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Apply a batch of store reads to their pages, and to the price record, from one truth.

Input is a JSON file in the shape the readers emit:
  {"read_at": "...", "changed": [{page, url, price, available, shop, read_at}], "unchanged": [...], "unreadable": [...]}

A page whose store gave no clear price is never touched: an unreadable read is not a read.
Each applied read writes four places from the same values — the price block, the read line,
the structured data, and the price record — so they cannot disagree afterwards.

    python3 build/apply-reads-batch.py --file reads.json [--apply]
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR_MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس',
             'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']
# a page whose price was withdrawn carries <p class="pnum" data-stale="1">السعر بيتحدّث…</p>.
# A fresh read that finds the price back has to be able to write it, and writing it has to take
# the flag off: the flag is the claim "this page has no price", and it stops being true
# (main, 25 Dec — 11 charger pages were left hidden after the store had a price again).
PNUM = re.compile(r'(<p class="pnum")([^>]*>)[^<]*(</p>)')
PSRC = re.compile(r'(<p class="psrc">).*?(</p>)', re.S)
JPRICE = re.compile(r'"price"\s*:\s*"[\d.]+"')
JDATE = re.compile(r'آخر تحديث للمحتوى: \d+ \S+ \d{4}')


def cairo(iso):
    """'2026-12-25T06:04' -> '25 ديسمبر 2026 الساعة 6:04 صباحاً بتوقيت القاهرة'"""
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})', iso)
    if not m:
        return None
    y, mo, d, hh, mm = m.groups()
    h = int(hh)
    part = 'صباحاً' if h < 12 else 'مساءً'
    h12 = h % 12 or 12
    return '%d %s %s الساعة %d:%s %s بتوقيت القاهرة' % (int(d), AR_MONTHS[int(mo) - 1], y, h12, mm, part)


def apply_one(rec, store_default):
    page = rec['page']
    path = os.path.join(ROOT, page)
    if not os.path.exists(path):
        return None, 'missing page'
    price = int(rec['price'])
    avail = (rec.get('available') or rec.get('stock') or '').lower()
    # three states, not two: a store page that came back without a stock line is not proof of
    # anything, so its page keeps the availability it already has (main, 25 Dec)
    if avail in ('out', 'out_of_stock', 'out-of-stock', 'oos', 'outofstock', 'ناقص'):
        state, schema = 'مش متوفر وقت القراءة', 'OutOfStock'
    elif avail in ('in', 'in_stock', 'instock', 'available', 'متوفر'):
        state, schema = 'متوفر وقت القراءة', 'InStock'
    else:
        state, schema = None, None
    when = cairo(rec.get('read_at') or '')
    if not when:
        return None, 'no read time'
    store = rec.get('shop') or store_default or '2B'
    s = open(path, encoding='utf-8').read()
    before = s
    s = PNUM.sub(lambda m: m.group(1) + '>' + format(price, ',') + ' جنيه ' + m.group(3), s, count=1)
    mid = state if state else 'حالة المخزون مش مقروءة'
    s = PSRC.sub(lambda m: m.group(1) + '%s · %s جنيه · %s · مقروء %s، ' % (store, format(price, ','), mid, when) + m.group(2), s, count=1)
    s = JPRICE.sub('"price": "%d"' % price, s, count=1)
    # a price that was taken out of the Offer (a page that hid it) comes back with the read
    # that found it: an Offer with no amount on a page that shows one is the same lie in reverse
    if '"price"' not in s:
        s = re.sub(r'("offers":\s*\{\s*"@type":\s*"Offer")',
                   lambda m: m.group(1) + ', "price": "%d", "priceCurrency": "EGP"' % price, s, count=1)
    # the specs table states availability too: a page in stock with «التوفر: غير متوفر» in its
    # own table contradicts itself and the stock-notice gate is right to fail it
    if state:
        word = 'غير متوفر' if schema == 'OutOfStock' else 'متوفر'
        s = re.sub(r'(<th>التوفر</th><td>\s*)[^<]*(\s*</td>)', lambda m: m.group(1) + word + m.group(2), s, count=1)
    if schema:
        s = re.sub(r'"availability"\s*:\s*"https://schema\.org/\w+"', '"availability": "https://schema.org/%s"' % schema, s, count=1)
        if schema == 'OutOfStock':
            if '<!--unavailable-notice-->' not in s:
                notice = ('<!--unavailable-notice--><div class="unavail" style="border:2px solid #b45309;'
                          'background:#fff7ed;border-radius:12px;padding:12px 14px;margin:10px 0 14px">'
                          '<b style="color:#b45309">غير متوفر حاليًا</b> — المتجر مش عارضه للبيع. '
                          'السعر اللي تحت هو آخر سعر مقروء من صفحة المنتج بتاريخه، مش سعر بيع دلوقتي.</div> ')
                s = s.replace('<div class="pbx"', notice + '<div class="pbx"', 1)
        else:
            # the notice and its badge are two separate things: a comment and a div. Removing
            # only the comment left the badge saying «غير متوفر» on a page that is in stock.
            s = re.sub(r'<div class="unavail".*?</div>\s*', '', s, flags=re.S)
            s = s.replace('<!--unavailable-notice-->', '')
    d = re.match(r'(\d{4})-(\d{2})-(\d{2})', rec.get('read_at') or '')
    if d:
        s = JDATE.sub('آخر تحديث للمحتوى: %d %s %s' % (int(d.group(3)), AR_MONTHS[int(d.group(2)) - 1], d.group(1)), s, count=1)
    return (s, before), None


def main():
    apply = '--apply' in sys.argv
    path = sys.argv[sys.argv.index('--file') + 1]
    data = json.load(open(path, encoding='utf-8'))
    rows = []
    done, skipped = 0, []
    for kind in ('changed', 'unchanged'):
        for rec in data.get(kind) or []:
            out, err = apply_one(rec, rec.get('shop'))
            if err:
                skipped.append('%s: %s' % (rec.get('page'), err))
                continue
            s, before = out
            if s == before:
                # a page whose price markup this writer does not recognise is not an applied
                # read: it is a page this writer cannot write (comparison pages have a table,
                # not a price block). Say so instead of counting it as done.
                skipped.append('%s: the page has no price block this writer can write' % rec.get('page'))
                continue
            if apply and s != before:
                open(os.path.join(ROOT, rec['page']), 'w', encoding='utf-8').write(s)
            done += 1
            rows.append({'page': rec['page'], 'store': (rec.get('shop') or '2B').lower(),
                         'price': int(rec['price']), 'available': rec.get('available') or 'unknown',
                         'read_at': (rec.get('read_at') or '')[:16], 'source': rec.get('url'),
                         # how the price was read, recorded with the row: on 26 Dec 2B answered
                         # web_fetch with a different price than the browser showed for the same URL
                         'method': rec.get('method') or 'browser'})
    if apply and rows:
        # the page's own log row says how it was read; record that per page so the pass that
        # logs reads from the page (log-page-reads) can answer the read-method gate too
        mp = os.path.join(ROOT, 'build', 'data', 'read-methods.json')
        try:
            cur = json.load(open(mp, encoding='utf-8'))
        except (OSError, ValueError):
            cur = {}
        for r in rows:
            cur[r['page']] = {'method': r['method'], 'at': r['read_at']}
        json.dump(cur, open(mp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        # one key for one read: a second run of the same batch is a no-op, not a second row
        import importlib.util
        _spec = importlib.util.spec_from_file_location('readlog', os.path.join(ROOT, 'build', 'readlog.py'))
        _rl = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(_rl)
        known = _rl.load_keys()
        for r in rows:
            # a row on a JavaScript store that was not read in a browser is refused before it is
            # written; this raises, so a batch carrying one stops instead of logging a price
            _rl.refuse_unless_read(r)
        with open(os.path.join(ROOT, 'build', 'data', 'price-history.jsonl'), 'a', encoding='utf-8') as f:
            for r in rows:
                if _rl.key(r) in known:
                    continue
                f.write(json.dumps(r, ensure_ascii=False) + '\n')
                known.add(_rl.key(r))
    print('batch: %d page(s) %s · %d skipped · %d unreadable left alone'
          % (done, 'applied' if apply else 'would apply', len(skipped),
             len(data.get('unreadable') or [])))
    for x in skipped:
        print('  ' + x)
    for x in (data.get('unreadable') or []):
        print('  unreadable: %s' % x.get('page'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
