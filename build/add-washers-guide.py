#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""صفحة الغسالات كانت خمس موديلات وأسعارهم: بتقول «بكام» ومش بتقول «أنهي سعة».

البلوك ده بيحسب السعر لكل كيلو سعة من صفحات المنتجات نفسها، لأن ده الرقم اللي بيخلي
المقارنة بين غسالة ٨ كجم وغسالة ١٩ كجم ممكنة. كل رقم بيتقرا وقت البناء، والسعر اللي
الصفحة مش عارضاه مش بيدخل.

    python3 build/add-washers-guide.py [--apply]
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
PAGE = 'prices/appliances/washers/index.html'
OPEN, CLOSE = '<!--washers-guide-->', '<!--/washers-guide-->'


def egp(n):
    return '{:,}'.format(int(round(n)))


def models():
    out = []
    for name in sorted(os.listdir(os.path.join(ROOT, 'prices', 'appliances', 'washers'))):
        if not name.endswith('.html') or name == 'index.html':
            continue
        path = os.path.join(ROOT, 'prices', 'appliances', 'washers', name)
        t = open(path, encoding='utf-8').read()
        h1 = re.search(r'<h1>([^<]+)</h1>', t)
        price = re.search(r'class="pnum"[^>]*>\s*([\d,]+)\s*جنيه', t)
        if not (h1 and price):
            continue
        cap = re.search(r'(\d+)\s*(?:\+\s*\d+\s*)?كجم', h1.group(1))
        if not cap:
            continue
        kind = 'أمامية' if 'أمامية' in h1.group(1) else ('علوية' if 'علوي' in h1.group(1) else '')
        if '+' in h1.group(1):
            kind = (kind + ' · غسالة ونشافة').strip(' ·')
        out.append({'page': name, 'name': re.sub(r'^سعر\s+', '', h1.group(1)).split(' في مصر')[0],
                    'price': int(price.group(1).replace(',', '')), 'kg': int(cap.group(1)), 'kind': kind})
    return out


def build():
    rows = models()
    if not rows:
        return OPEN + CLOSE
    for r in rows:
        r['per'] = r['price'] / float(r['kg'])
    rows.sort(key=lambda r: r['per'])
    body = ('<div class="sec-h"><h2>السعر لكل كيلو سعة</h2></div>'
            '<p>السعر لوحده مش بيقارن: غسالة صغيرة ممكن تطلع أغلى للكيلو من غسالة كبيرة. '
            'الجدول ده بيقسم سعر كل غسالة على سعتها بالكيلو، وكل سعر فيه مقروء من صفحة المنتج بتاريخه.</p>'
            '<table class="cmp"><thead><tr><th>الغسالة</th><th>السعة</th><th>السعر</th><th>لكل كيلو</th></tr></thead><tbody>')
    for r in rows:
        body += ('<tr><td><a href="%s">%s</a></td><td>%d كجم%s</td><td>%s جنيه</td><td><b>%s جنيه</b></td></tr>'
                 % (r['page'], r['name'], r['kg'], (' ' + r['kind']) if r['kind'] else '', egp(r['price']), egp(r['per'])))
    body += '</tbody></table>'
    cheap = rows[0]
    body += ('<p>أرخص سعر لكل كيلو عندنا دلوقتي: <b>%s</b> — %s جنيه لـ%d كجم، يعني %s جنيه للكيلو. '
             'ده مش معناه إنها أحسن غسالة، بس معناه إنك بتدفع أقل لكل كيلو سعة.</p>'
             % (cheap['name'], egp(cheap['price']), cheap['kg'], egp(cheap['per'])))
    body += ('<div class="sec-h"><h2>أمامية ولا علوية</h2></div>'
             '<p>الأمامية بتغسل أحسن في المساحيق وبتحتاج مساحة قدامها للباب، والعلوية بتاخد مساحة أقل '
             'وبتقدر تضيف هدوم في نص الغسلة. السعة اللي في الجدول هي المساحة اللي بتتكلم عنها — '
             'لو الأسرة كبيرة، السعة أهم من نوع التحميل.</p>')
    return OPEN + body + CLOSE


def main():
    path = os.path.join(ROOT, PAGE)
    t = open(path, encoding='utf-8').read()
    body = build()
    out = re.sub(re.escape(OPEN) + '.*?' + re.escape(CLOSE), lambda _: body, t, flags=re.S)
    if OPEN not in t:
        i = out.find('<footer')
        out = out[:i] + body + out[i:]
    if out != t:
        if APPLY:
            open(path, 'w', encoding='utf-8').write(out)
        print('washers guide: written')
    else:
        print('washers guide: unchanged')
    return 0


if __name__ == '__main__':
    sys.exit(main())
