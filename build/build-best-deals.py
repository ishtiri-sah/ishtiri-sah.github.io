#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The weekly deals page: products whose price actually fell on the last read.

Not the cheapest products — the ones that moved down, with both numbers and the read date, so a
reader can see the movement itself. Regenerate with `python3 build/build-best-deals.py --apply`.
"""
import collections
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس',
          'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']
OUT = ('out_of_stock', 'out', 'unavailable', 'not_listed')


def ar_date(d):
    y, m, dd = d[:10].split('-')
    return '%d %s %s' % (int(dd), MONTHS[int(m) - 1], y)


def is_delisted(page):
    """A page that is now a redirect stub is not a product any more: it has no price of its own.

    main, 30 Dec: best-deals still listed el1141226wit after its page became a stub, so the deals
    table quoted a price nobody stands behind and dated it three weeks back.
    """
    try:
        return 'data-delisted="1"' in open(page, encoding='utf-8', errors='replace').read()
    except OSError:
        return True


def drops():
    reads = collections.defaultdict(list)
    for line in open('build/data/price-history.jsonl', encoding='utf-8'):
        if not line.strip():
            continue
        o = json.loads(line)
        p = o.get('page', '')
        if not p.startswith('prices/') or o.get('price') in (None, '') or p.endswith('index.html'):
            continue
        reads[p].append(o)
    out = []
    for p, rows in reads.items():
        rows.sort(key=lambda r: r.get('read_at', ''))
        if len(rows) < 2:
            continue
        new, old = rows[-1], rows[-2]
        if (new.get('available') or '') in OUT:
            continue
        try:
            a, b = float(new['price']), float(old['price'])
        except (TypeError, ValueError):
            continue
        if b > 0 and a < b:
            if is_delisted(p):
                continue
            out.append({'page': p, 'now': int(a), 'was': int(b), 'pct': (b - a) / b * 100,
                        'store': new.get('store'), 'read_at': new.get('read_at', '')})
    out.sort(key=lambda r: -r['pct'])
    return out


def main():
    rows = drops()
    dates = sorted({ar_date(r['read_at']) for r in rows[:40]})
    stamp = ' و'.join(dates) if dates else ar_date('2026-12-28')
    body = ['<p>الأسعار في الصفحة دي مقروءة من صفحات المنتجات يوم %s.</p>' % stamp,
            '<p>الصفحة دي مش أرخص المنتجات، دي المنتجات اللي <b>سعرها نزل فعلًا</b> في آخر قراية مقارنة بالقراية اللي قبلها. '
            'كل رقم جنبه تاريخ القراية، والفرق محسوب من السجل عندنا مش من إعلان متجر.</p>',
            '<table class="cmp"><thead><tr><th>المنتج</th><th>السعر دلوقتي</th><th>كان</th><th>النزول</th><th>المتجر</th><th>تاريخ القراية</th></tr></thead><tbody>']
    for r in rows[:40]:
        rel = r['page'].replace('prices/', 'prices/', 1)
        body.append('<tr><td><a href="%s">%s</a></td><td class="num">%s جنيه</td><td>%s جنيه</td><td>%s%%</td><td>%s</td><td>%s</td></tr>'
                    % (rel, r['page'].split('/')[-1].replace('.html', ''), format(r['now'], ','),
                       format(r['was'], ','), ('%.1f' % r['pct']).rstrip('0').rstrip('.'), r['store'] or '', ar_date(r['read_at'])))
    body.append('</tbody></table>')
    body.append('<p>الصفحة بتتحدث مع كل دورة قراية. السعر مش مضمون، والصفحة اللي عليها السعر بتاريخه هي المرجع.</p>')
    html = '\n'.join(body)
    p = 'best-deals.html'
    if not os.path.exists(p):
        print('missing template best-deals.html')
        return 2
    s = open(p, encoding='utf-8').read()
    s = re.sub(r'(<h1>[^<]*</h1>).*?(<footer class="f">)', lambda m: m.group(1) + '\n' + html + '\n' + m.group(2), s, count=1, flags=re.S)
    if APPLY:
        open(p, 'w', encoding='utf-8').write(s)
    print('best deals: %d row(s) %s' % (len(rows[:40]), 'written' if APPLY else 'to write'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
