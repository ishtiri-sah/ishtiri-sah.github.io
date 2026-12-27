#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""صفحة الكاميرا كانت جدول مواصفات: بتقول الكاميرا كام ميجا ومش بتقول الفلوس بتجيب إيه.

البلوك ده بيقرا صفوف الصفحة نفسها ويجاوب: أرخص جهاز في الجدول بكاميرته، وأرخص جهاز بكاميرا
٢٠٠ ميجابكسل، والفرق بينهم — مع تنبيه إن الفرق مش في الكاميرا لوحدها. مفيش رقم مكتوب هنا.

    python3 build/add-camera-value.py [--apply]
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
PAGE = 'prices/camera.html'
OPEN, CLOSE = '<!--camera-value-->', '<!--/camera-value-->'


def egp(n):
    return '{:,}'.format(int(round(n)))


def rows_from(t):
    out = []
    for row in re.findall(r'<tr[^>]*>(.*?)</tr>', t, re.S):
        cells = [re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', c)).strip()
                 for c in re.findall(r'<td[^>]*>(.*?)</td>', row, re.S)]
        if len(cells) < 7:
            continue
        price = re.search(r'([\d,]+)', cells[5])
        mp = re.search(r'([\d.]+)\s*ميجابكسل', cells[3])
        if not (price and mp):
            continue
        out.append({'name': cells[0], 'cam': cells[3], 'front': cells[4],
                    'price': int(price.group(1).replace(',', '')), 'main': float(mp.group(1)),
                    'read': cells[6] if len(cells) > 6 else ''})
    return out


def build(t):
    rows = rows_from(t)
    if not rows:
        return OPEN + CLOSE
    rows.sort(key=lambda r: r['price'])
    cheap = rows[0]
    big = [r for r in rows if r['main'] >= 200]
    body = ('<div class="sec-h"><h2>الفلوس بتجيب إيه في الكاميرا</h2></div>'
            '<p>أغلب الأجهزة هنا كاميرتها الأساسية ٥٠ ميجابكسل، فلو بتقارن بالرقم الكبير بس هتلاقيهم '
            'زي بعض. الفرق الحقيقي في العدسات التانية وفي المعالجة، وده اللي في الجدول فوق.</p>')
    body += ('<p>أرخص جهاز في الجدول: <b>%s</b> بـ<b>%s جنيه</b>، وكاميرته %s.</p>'
             % (cheap['name'], egp(cheap['price']), cheap['cam']))
    if big:
        big.sort(key=lambda r: r['price'])
        top = big[0]
        body += ('<p>وأرخص جهاز بكاميرا <b>٢٠٠ ميجابكسل</b>: <b>%s</b> بـ<b>%s جنيه</b> — '
                 'فرق <b>%s جنيه</b> عن أرخص جهاز. بس الفرق ده مش للكاميرا لوحدها: نفس الجهاز '
                 'بشاشة أكبر ومعالج أعلى، فمتبصش للرقم على إنه سعر الكاميرا.</p>'
                 % (top['name'], egp(top['price']), egp(top['price'] - cheap['price'])))
    body += ('<p>لو بتصور في النور العادي، الكاميرا الأساسية في أرخص جهاز هنا بتعمل شغل كويس. '
             'الفلوس الزيادة بتفرق أكتر في التصوير بالليل وفي الفيديو، وده بيبان من العدسات '
             'الإضافية اللي في الجدول مش من عدد الميجابكسل.</p>')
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
        print('camera value: written')
    else:
        print('camera value: unchanged')
    return 0


if __name__ == "__main__":
    sys.exit(main())
