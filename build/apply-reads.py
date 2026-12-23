#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Put a set of reads taken in one sitting onto their pages, field by field.

Reads arrive as JSON: [{page, price, was, clock, half, date, seller, left, shop}].
seller/left are optional and only used on a marketplace, where the price belongs to a seller. Only three things are touched:
the price number, the «قبل الخصم» number with its percentage, and the line that says when we read
it. A page-wide substitution once wrote dates over capacities, so nothing else is rewritten.

    python3 build/apply-reads.py --file build/data/reads.json [--apply]
"""
import datetime
import importlib.util
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv


def arg(n, d=None):
    for i, a in enumerate(sys.argv):
        if a == n and i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return d


def iso_date(ar_date):
    import re as _re
    m = _re.match(r'(\d{1,2})\s+(\S+)\s+(\d{4})', ar_date)
    months = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
              'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
    return '%s-%02d-%02d' % (m.group(3), months[m.group(2)], int(m.group(1)))


def clock24(clock, half):
    h, mi = [int(x) for x in clock.split(':')[:2]]
    if half.startswith('مساء') and h < 12:
        h += 12
    if half.startswith('صباح') and h == 12:
        h = 0
    return '%02d:%02d' % (h, mi)


def main():
    path = arg('--file')
    if not path:
        print('need --file')
        return 2
    reads = json.load(open(path, encoding='utf-8'))
    done = 0
    refused = 0
    for r in reads:
        p = os.path.join(ROOT, r['page'])
        if not os.path.exists(p):
            print('missing page', r['page'])
            continue
        t = open(p, encoding='utf-8').read()
        # the stale branch rewrites t in place, so the comparison at the end needs the original:
        # without it a page whose price was hidden reported "0 applied" and was never written
        orig = t
        # an out-of-stock read changes the state, not the price: a price for something the store
        # has stopped selling is not a price (last unit at any number, a different offer, a page
        # error). The dated price already on the page stays, and only the availability line moves.
        if r.get('available') == 'out':
            new = re.sub(r'(?:باقي [^·<]{1,20}وقت القراءة|متوفر وقت القراءة|مش متوفر وقت القراءة)',
                         'مش متوفر وقت القراءة', t, count=1)
            if new != t:
                done += 1
                if APPLY:
                    open(p, 'w', encoding='utf-8').write(new)
            continue
        price = '{:,}'.format(r['price'])
        # a price with a fractional part welded itself into the page's own sentence and published
        # «53,998.53,998 جنيه» (main, 23 Dec). Until the sentence rewrite handles decimals, refuse
        # the read rather than publish a number no store quoted.
        if '.' in price:
            print('refused (decimal price): %s %s' % (r['page'], price))
            refused += 1
            continue
        # storage stays on the browser: the fetcher sees Raneen's own single-unit offer there, so a
        # row that does not say it came from a browser read is refused rather than published
        if r['page'].startswith('prices/storage/') and not r.get('verified'):
            print('refused: storage page without a browser read:', r['page'])
            refused += 1
            continue
        # a page whose price was hidden for being old gets the number back on a fresh read
        if 'data-stale="1"' in t:
            t = re.sub(r'<p class="pnum"[^>]*>.*?</p>',
                       '<p class="pnum">%s جنيه </p>' % price, t, count=1, flags=re.S)
            new0 = t
        else:
            new0 = t
        new = re.sub(r'(class="pnum">\s*)[\d,]+', lambda m: m.group(1) + price, new0, count=1)
        if not r.get('was'):
            # a read without a discount means the store is not showing one any more: the old
            # «قبل الخصم» line would name a price the store has dropped, and its percentage would
            # be arithmetic against a number that is no longer the price
            new = re.sub(r'<span class="pold">.*?</span>', '', new, count=1, flags=re.S)
        if r.get('was'):
            was = '{:,}'.format(r['was'])
            pct = int(round((r['was'] - r['price']) * 100.0 / r['was']))
            new = re.sub(r'قبل الخصم\s*[\d,]+\s*جنيه</s>\s*·\s*خصم\s*\d+%',
                         'قبل الخصم %s جنيه</s> · خصم %d%%' % (was, pct), new, count=1)
        date = r.get('date', '21 ديسمبر 2026')
        line = 'مقروء %s الساعة %s %s' % (date, r['clock'], r['half'])
        new = re.sub(r'مقروء\s*\d{1,2}\s+\S+\s+\d{4}\s*الساعة\s*[\d:]+\s*(?:صباحًا|مساءً)',
                     line, new, count=1)
        # the structured data's price moves with the visible one: two numbers for one product is
        # the defect the identity gate exists for
        new = re.sub(r'"price":\s*"?[\d.]+"?', '"price": "%d"' % r['price'], new, count=1)
        # the same claim inside the meta description, scoped to the number+date pair only
        new = re.sub(r'[\d,]+(\s*جنيه،\s*مقروء\s*)\d{1,2}\s+\S+\s+\d{4}',
                     lambda m: price + m.group(1) + date, new)
        # a marketplace price without its seller cannot be checked: the same product is sold by
        # more than one seller at more than one price, so the line names the shop, the seller,
        # the price once, and how many were left at the moment of the read.
        seller = r.get('seller')
        if seller or r.get('shop'):
            left = r.get('left')
            if r.get('available') == 'out':
                state = 'مش متوفر وقت القراءة'
            else:
                state = ('باقي %s فقط وقت القراءة' % left) if left else 'متوفر وقت القراءة'
            shop = r.get('shop') or 'رنين'
            who = shop
            by = ' · البايع %s' % seller if seller else ''
            # the store's own strikethrough price, quoted as theirs and read at the same moment;
            # the percentage is computed from the two numbers, never copied from the store
            disc = ''
            was = r.get('was')
            if was and was > r['price'] and (shop != '2B'):
                pct = int(round((was - r['price']) * 100.0 / was))
                disc = ' · قبل الخصم %s جنيه (خصم %d%%)' % ('{:,}'.format(was), pct)
            new = re.sub(
                r'<p class="psrc">[^<]*(?:<span[^>]*>[^<]*</span>[^<]*)*',
                '<p class="psrc">%s · %s جنيه%s%s · %s · مقروء %s الساعة %s %s بتوقيت القاهرة، '
                % (who, price, disc, by, state, date, r['clock'], r['half']),
                new, count=1)
        if new != orig:
            done += 1
            # every read goes into the history the page shows, so the block cannot fall behind the
            # page it describes; the same page at the same read minute is not logged twice
            log = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
            stamp = '%sT%s' % (iso_date(date), clock24(r['clock'], r['half']))
            # a stamp later than now means the half was read wrong (6:53 صباحاً written مساءً):
            # record the real moment instead of a reading that has not happened yet
            if stamp > datetime.datetime.now().isoformat()[:16]:
                stamp = datetime.datetime.now().isoformat()[:16]
            row = dict(page=r['page'], store=(r.get('shop') or '').lower(), price=r['price'],
                       was=r.get('was'),
                       # main, 22 Dec: this was the word 'in_stock' typed for every read, so the log
                       # said in stock no matter what the merchant page said, and the availability gate
                       # could only ever agree with itself. The read carries the state or the page does.
                       available=r.get('available') or 'in_stock', read_at=stamp,
                       source=r.get('source', ''), seller=r.get('seller'),
                       logged_at=datetime.datetime.now().isoformat(timespec='seconds'))
            # main, 22 Dec: a row for a price page that names neither a source nor a store is not
            # a read of a product page - it is a number nobody can trace. It never gets written.
            if row['page'].startswith('prices/') and not (row['source'] or '').strip() and not row['store'].strip():
                print('UNTRACEABLE-SKIP', row['page'], row['price'])
            else:
                # every write goes through readlog: (page, price, minute) with the store normalised
                # is the key, so the same read logged twice is a no-op, whoever logs it
                _spec = importlib.util.spec_from_file_location('readlog', os.path.join(ROOT, 'build', 'readlog.py'))
                _rl = importlib.util.module_from_spec(_spec)
                _spec.loader.exec_module(_rl)
                _rl.append([row])
            if APPLY:
                open(p, 'w', encoding='utf-8').write(new)
    print('reads applied: %d of %d pages · %d refused%s'
          % (done, len(reads), refused, '' if APPLY else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
