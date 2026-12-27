#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""صفحة دعم التحديثات كانت بتقول كل جهاز مدعوم لحد امتى: ناقصة السؤال اللي بيتبني عليه القرار.

البلوك ده بيحسب من الجدول نفسه: كام سنة دعم فاضلة لكل جهاز، وبكام جنيه بتشتري السنة دي،
فالجهاز اللي بيديك أطول دعم بأقل فلوس بيبان. كل رقم من صفوف الصفحة، ومفيش رقم مكتوب هنا.

    python3 build/add-support-value.py [--apply]
"""
import datetime
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
PAGE = 'prices/updates.html'
OPEN, CLOSE = '<!--support-value-->', '<!--/support-value-->'
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6, 'يوليو': 7,
     'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}


def egp(n):
    return '{:,}'.format(int(round(n)))


def rows_from(t):
    out = []
    for row in re.findall(r'<tr[^>]*>(.*?)</tr>', t, re.S):
        cells = [re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', c)).strip()
                 for c in re.findall(r'<td[^>]*>(.*?)</td>', row, re.S)]
        if len(cells) < 5:
            continue
        end = re.match(r'(\d{1,2})\s+(\S+)\s+(\d{4})', cells[3])
        price = re.search(r'([\d,]+)', cells[4])
        if not (end and price) or end.group(2) not in M:
            continue
        out.append({'name': cells[0], 'end': datetime.date(int(end.group(3)), M[end.group(2)], int(end.group(1))),
                    'price': int(price.group(1).replace(',', '')), 'read': cells[5] if len(cells) > 5 else ''})
    return out


def build(t):
    rows = rows_from(t)
    today = datetime.date.today()
    rows = [r for r in rows if (r['end'] - today).days > 0]
    if not rows:
        return OPEN + CLOSE
    for r in rows:
        r['years'] = (r['end'] - today).days / 365.25
        r['per_year'] = r['price'] / r['years']
    best = sorted(rows, key=lambda r: r['per_year'])[:3]
    longest = max(rows, key=lambda r: r['end'])
    body = ('<div class="sec-h"><h2>بكام بتشتري سنة دعم</h2></div>'
            '<p>السعر لوحده مش بيقول حاجة عن عمر الجهاز. الجدول ده بيقسم سعر كل جهاز على سنين الدعم '
            'الفاضلة له من النهاردة، فبيبان الجهاز اللي بيديك أطول دعم بأقل فلوس.</p>'
            '<table class="cmp"><thead><tr><th>الموديل</th><th>الدعم لحد</th><th>سنين فاضلة</th>'
            '<th>السعر</th><th>جنيه لكل سنة دعم</th></tr></thead><tbody>')
    for r in sorted(rows, key=lambda r: r['per_year']):
        body += ('<tr><td>%s</td><td>%s</td><td>%.1f</td><td>%s جنيه</td><td><b>%s جنيه</b></td></tr>'
                 % (r['name'], '%d %s %d' % (r['end'].day, list(M)[r['end'].month - 1], r['end'].year),
                    r['years'], egp(r['price']), egp(r['per_year'])))
    body += '</tbody></table>'
    body += ('<p>أرخص تلاتة لكل سنة دعم: ' + '، '.join('%s (%s جنيه للسنة)' % (r['name'], egp(r['per_year']))
                                                       for r in best) +
             '. وأطول دعم منشور عندنا: <b>%s</b> لحد %d.</p>'
             % (longest['name'], longest['end'].year))
    return OPEN + body + CLOSE


def main():
    path = os.path.join(ROOT, PAGE)
    t = open(path, encoding='utf-8').read()
    body = build(t)
    out = re.sub(re.escape(OPEN) + '.*?' + re.escape(CLOSE), lambda _: body, t, flags=re.S)
    if OPEN not in t:
        i = out.find('<footer')
        out = out[:i] + body + out[i:]
    if out != t:
        if APPLY:
            open(path, 'w', encoding='utf-8').write(out)
        print('support value: written')
    else:
        print('support value: unchanged')
    return 0


if __name__ == "__main__":
    sys.exit(main())
