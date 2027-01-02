#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Show each product's price history on its page, or say honestly that it just started.

    python3 build/apply-history-block.py [--apply]

Reads build/data/price-history.jsonl and puts a block just above the page's update line:

* two readings or more, on at least two different days -> lowest price with its date, highest
  price with its date, and the last change;
* anything less -> one line: «بنبدأ نسجّل سعر المنتج ده من <date>», no numbers at all.

The block sits between markers, so a re-run replaces it instead of stacking another one.
"""
import json, os, re, sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
APPLY = '--apply' in sys.argv
START, END = '<!--history:start-->', '<!--history:end-->'
MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر',
          'أكتوبر', 'نوفمبر', 'ديسمبر']


def ar(d):
    return '%d %s %d' % (d.day, MONTHS[d.month - 1], d.year)


def money(n):
    return '{:,}'.format(int(n))


def load():
    by_page = {}
    if not os.path.exists(LOG):
        return by_page
    for line in open(LOG, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        o = json.loads(line)
        # main, 22 Dec: a price-page row with no source and no store cannot be traced back to a
        # product page, so the history block never reads it - that is how 3,516 ended up on the
        # iphone page as "نزل من 63,299"
        if str(o.get('page', '')).startswith('prices/') and not (o.get('source') or '').strip() \
                and not (o.get('store') or '').strip():
            continue
        by_page.setdefault(o['page'], []).append(o)
    for v in by_page.values():
        v.sort(key=lambda o: o['read_at'])
    return by_page


def block(readings):
    first = datetime.fromisoformat(readings[0]['read_at'])
    days = {datetime.fromisoformat(r['read_at']).date() for r in readings}
    if len(readings) < 2 or len(days) < 2:
        return ('<div class="sec-h"><h2>تاريخ السعر</h2></div>'
                '<p>بنبدأ نسجّل سعر المنتج ده من %s. أول ما يبقى عندنا قراءتين في يومين مختلفين، '
                'هتلاقي هنا أقل سعر وأعلى سعر وآخر تغيير، وكل رقم جنبه تاريخه.</p>' % ar(first))
    lo = min(readings, key=lambda r: r['price'])
    hi = max(readings, key=lambda r: r['price'])
    # main, 2 Jan: a change claim is about one product on one store. Comparing the newest read
    # with whatever came before it announced a 2B price against a samsung one (a17/a18) and an
    # 87% one-step fall on canon-g3480 that no second read ever confirmed. So the previous
    # reading must be the same store and the same product URL, and a step beyond the gate's floor
    # is one unconfirmed read, not a price movement.
    last = readings[-1]
    same = [r for r in readings[:-1]
            if (r.get('store') or '').strip().lower() == (last.get('store') or '').strip().lower()
            and (r.get('source') or '').strip().rstrip('/') == (last.get('source') or '').strip().rstrip('/')]
    prev = same[-1] if same else None
    if prev is None:
        change = 'مفيش قراية سابقة لنفس المتجر ونفس صفحة المنتج، فمفيش مقارنة سعر هنا.'
    elif last['price'] == prev['price']:
        change = 'السعر ما اتغيّرش عن القراية اللي قبلها.'
    elif 0.40 <= (last['price'] / prev['price']) <= 2.50:
        change = 'آخر تغيير: %s من %s لـ%s جنيه في %s.' % (
            'نزل' if last['price'] < prev['price'] else 'طلع', money(prev['price']),
            money(last['price']), ar(datetime.fromisoformat(last['read_at'])))
    else:
        change = 'القراية الأخيرة مختلفة عن اللي قبلها بفرق كبير، ومش منشور هنا كنزول أو طلوع لحد ما تأكده قراية تانية.'
    # the newest read leads: min and max are history, and with an unchanged price both carry the
    # first date, which made a page read this morning look four days old
    return ('<div class="sec-h"><h2>تاريخ السعر</h2></div>'
            '<p>آخر قراية: <b>%s جنيه</b> في %s · أقل سعر: <b>%s جنيه</b> (%s) · '
            'أعلى سعر: <b>%s جنيه</b> (%s) · عدد القراءات: %d.</p>'
            '<p>%s</p>' % (money(last['price']), ar(datetime.fromisoformat(last['read_at'])),
                           money(lo['price']), ar(datetime.fromisoformat(lo['read_at'])),
                           money(hi['price']), ar(datetime.fromisoformat(hi['read_at'])),
                           len(readings), change))


def main():
    data = load()
    n = 0
    for page, readings in sorted(data.items()):
        path = os.path.join(ROOT, page)
        if not os.path.exists(path):
            continue
        s = open(path, encoding='utf-8').read()
        old = re.search(re.escape(START) + '.*?' + re.escape(END), s, flags=re.S)
        body = re.sub(re.escape(START) + '.*?' + re.escape(END), '', s, flags=re.S)
        m = re.search(r'<p class="updline">', body)
        if not m:
            continue
        new_block = START + block(readings) + END
        # main, 24 Dec: no new read and no price change means the block stays exactly as it is.
        # Rewriting an identical block made every page look changed on every build.
        if old and old.group(0) == new_block:
            continue
        body = body[:m.start()] + new_block + body[m.start():]
        if APPLY:
            open(path, 'w', encoding='utf-8').write(body)
        n += 1
    print('history blocks %s: %d pages' % ('written' if APPLY else 'would write', n))
    return 0


if __name__ == '__main__':
    sys.exit(main())
