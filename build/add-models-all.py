#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يضيف فهرس «كل جهاز تاني بسعره» لصفحة /prices/models/.

الصفحة دي كانت فهرس الموبايلات بس (23 موديل)، مع إن قسم الأسعار فيه 66 جهاز
عبر 8 أقسام. البلوك ده بيدي كل صفحة سعر تانية رابط داخلي تاني، وبيملا الفراغ
اللي جوجل شافه في الصفحة.

البيانات بتتقري من ميتا كل صفحة سعر نفسها (اسم / متجر / سعر / تاريخ القراءة)،
فمفيش رقم مكتوب بإيدينا.

    python3 build/add-models-all.py [--apply]
"""
import glob, os, re, sys, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
PAGE = f'{ROOT}/prices/models/index.html'
MARK = 'id="all-devices"'

CATS = [
    ('audio', 'سماعات وسبيكرات'),
    ('kitchen', 'أجهزة المطبخ'),
    ('air-conditioners', 'تكييفات'),
    ('laptops', 'لابتوبات'),
    ('watches', 'ساعات ذكية'),
    ('home', 'أجهزة منزلية'),
    ('furniture', 'أثاث'),
]

PAT = re.compile(r'content="سعر (.+?) على (.+?) ([\d,]+) جنيه، مقروء (\d{1,2}) ديسمبر 2026')
MONTHS = {}


def rows_for(cat):
    out = []
    for p in sorted(glob.glob(f'{ROOT}/prices/{cat}/*.html')):
        if p.endswith('index.html'):
            continue
        h = open(p, encoding='utf-8').read()
        m = PAT.search(h)
        if not m:
            continue
        name, merchant, price, day = m.groups()
        rel = '../' + cat + '/' + os.path.basename(p)
        out.append((int(price.replace(',', '')), html.unescape(name), merchant,
                    price, int(day), rel))
    out.sort()
    return out


blocks, total = [], 0
for cat, label in CATS:
    rows = rows_for(cat)
    if not rows:
        continue
    total += len(rows)
    trs = ''.join(
        '<tr><td><a href="%s">%s</a></td><td>%s</td><td class="num">%s جنيه</td>'
        '<td>%d ديسمبر 2026</td></tr>' % (rel, name, merchant, price, day)
        for _, name, merchant, price, day, rel in rows)
    blocks.append(
        f'<div class="sec-h"><h3>{label} ({len(rows)})</h3></div>'
        '<table class="cmp"><thead><tr><th>الموديل</th><th>المتجر</th>'
        '<th>السعر</th><th>مقروء في</th></tr></thead><tbody>' + trs + '</tbody></table>')

if not blocks:
    print('مفيش صفوف — وقفت')
    sys.exit(0)

block = ('<div class="sec-h" id="all-devices"><h2>كل جهاز تاني بسعره</h2></div>'
         '<p>الفهرس فوق للموبايلات. الأقسام دي فيها أجهزة تانية قرأنا سعرها من '
         'صفحة المنتج عند التاجر، وكل واحد له صفحة فيها مواصفاته وسعره وتاريخ قراءته. '
         'الأسعار من غير تاريخ مش معلومة، فالتاريخ جنب كل سعر.</p>'
         + ''.join(blocks))

h = open(PAGE, encoding='utf-8').read()
if MARK in h:
    print('البلوك موجود بالفعل — مفيش تغيير')
    sys.exit(0)

anchor = '<div class="sec-h"><h2>الموديل اللي بتدور عليه مش هنا؟</h2></div>'
if anchor not in h:
    print('ملقيتش مكان الإضافة')
    sys.exit(1)

h = h.replace(anchor, block + anchor, 1)
h = h.replace('العدد الحالي 23 موبايل، وكل واحد له صفحة فيها مواصفاته الكاملة وسعره وتاريخه.',
              'العدد الحالي 23 موبايل، وكل واحد له صفحة فيها مواصفاته الكاملة وسعره وتاريخه. '
              'وفي آخر الصفحة فهرس لكل جهاز تاني في قسم الأسعار بسعره وتاريخ قراءته.', 1)
print(f'اتضاف بلوك «كل جهاز تاني بسعره» بـ{total} جهاز في {len(blocks)} أقسام')
if APPLY:
    open(PAGE, 'w', encoding='utf-8').write(h)
    print('كتبت الملف')
