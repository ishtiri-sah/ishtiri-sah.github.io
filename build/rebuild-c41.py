#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""c41: rebuilt on the two water heaters 2B still sells.

Main, 23 Dec: any page holding a product that became unavailable is rebuilt on what is available,
and the conclusion follows the fact. The Zanussi Termo Smart 5441 is out of stock, so the
comparison is Olympic Hero 5411 against Zanussi Termo Plus ++ 5422 — the two that are on sale —
and the 5441 keeps its link and its last read, with nothing recommending it.

The page's own thesis survives: the 5422 costs 300 more than the Olympic and gives a digital
display with the same five-year warranty. What goes is the argument about the 5441's one-year
warranty, because nobody can buy it.

    python3 build/rebuild-c41.py [--apply]
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
PAGE = os.path.join(ROOT, 'c41.html')

SMART = ('https://2b.com.eg/ar/zanussi-electric-water-heater-50-liter-digital-display-termo-'
         'smart-white-5441.html')

DESC = ('مقارنة سخانين كهرباء 50 لتر بأسعار 2B: أوليمبك 4,199 جنيه بمفتاح أنالوج وخزان أينامل، '
        'وزانوسي ترميو بلس 4,499 بشاشة ديجيتال. الاتنين بضمان 5 سنوات، والفرق في التحكم والخزان.')

SUMMARY = (
    '<ul><li><span class="who">لو عايز أرخص سعر وخزان أينامل::</span> أوليمبك '
    '<span class="mdl" dir="ltr" style="unicode-bidi:isolate;white-space:nowrap">Hero 5411</span> '
    'بـ4,199 جنيه، 50 لتر بمفتاح أنالوج وضمان 5 سنوات.</li>'
    '<li><span class="who">لو عايز شاشة ديجيتال بنفس الضمان::</span> زانوسي '
    '<span class="mdl" dir="ltr" style="unicode-bidi:isolate;white-space:nowrap">Termo Plus ++ 5422</span> '
    'بـ4,499 جنيه، أي 300 جنيه زيادة عن الأرخص.</li></ul>')

TABLE = (
    '<div class="tw"><table class="cmp"><thead><tr><th>المواصفة</th><th>أوليمبك 5411</th>'
    '<th>زانوسي 5422</th></tr></thead><tbody>'
    '<tr><td data-label="المواصفة">السعة</td><td>50 لتر</td><td>50 لتر</td></tr>'
    '<tr><td data-label="المواصفة">نوع التحكم</td><td>كهرباء أنالوج (مفتاح)</td>'
    '<td>كهرباء ديجيتال</td></tr>'
    '<tr><td data-label="المواصفة">الخزان</td><td>أينامل</td><td>—</td></tr>'
    '<tr><td data-label="المواصفة">الضمان</td><td>5 سنوات</td><td>5 سنوات</td></tr>'
    '<tr><td data-label="المواصفة">اللون</td><td>أبيض</td><td>أبيض</td></tr>'
    '<tr><td data-label="المواصفة">السعر 22 ديسمبر 2026</td><td>4,199 ج.م</td>'
    '<td>4,499 ج.م</td></tr></tbody></table></div>')

DIFF = (
    '<p>الفرق الأول في التحكم: الأوليمبك مفتاح أنالوج، والزانوسي شاشة ديجيتال. المفتاح أبسط وأقل '
    'أعطال، والشاشة أسهل في ضبط درجة الحرارة بدقة. الفرق ده أذواق أكتر منه جودة.</p>'
    '<p>الفرق التاني في الخزان: الأوليمبك بتنشر إنه أينامل، والزانوسي مش منشورة نوع الخزان على '
    'صفحة المنتج. لو المية عندك فيها أملاح عالية، نوع الخزان بيفرق في العمر.</p>'
    '<p>الفرق التالت في السعر: 4,199 مقابل 4,499، يعني 300 جنيه، أقل من 7% من السعر. والضمان '
    '5 سنوات في الاتنين، فمش فرق في الضمان.</p>')

VERDICT = (
    '<p>لو هختار: زانوسي <span class="mdl" dir="ltr" style="unicode-bidi:isolate;'
    'white-space:nowrap">Termo Plus ++ 5422</span> بـ4,499 جنيه، لأنك بتدفع 300 جنيه زيادة وتاخد '
    'شاشة ديجيتال بنفس الضمان (5 سنوات). ولو المفتاح الميكانيكي والخزان الأينامل أهم عندك من '
    'الشاشة، الأوليمبك هو الأرخص ومش بيضحي بالضمان. وزانوسي ترميو سمارت 5441 اللي كانت في '
    'المقارنة، 2B وقّف بيعها، فمش داخلة في الحسبة ولا في التوصية.</p>')

FAQ_PRICE_ANSWER = ('مفيش رقم واحد ثابت: الاتنين 50 لتر، والفرق بينهم 300 جنيه بس. '
                    'الأوليمبك 4,199 جنيه والزانوسي ترميو بلس 4,499، والسعر بيتغير، '
                    'فشوف صفحة المنتج يوم الشراء.')

INTRO = ('<p>المقارنة دي بين سخانين كهربائيين 50 لتر من نفس الفئة: أوليمبك Hero 5411 وزنوسي '
         'Termo Plus ++ 5422. كانت معاهم زانوسي ترميو سمارت، و2B وقّف بيعها، فشيلناها من الحسبة '
         'وسبنا لينك صفحتها في آخر المقارنة. الاتنين 50 لتر، فالفرق الحقيقي في نوع التحكم '
         '(أنالوج ولا ديجيتال) وفي نوع الخزان، والضمان 5 سنوات في الاتنين.</p>')
COMPARE = os.path.join(ROOT, 'build', 'data', 'compare.json')


def sub1(h, old, new, what):
    if h.count(old) != 1:
        raise SystemExit('expected exactly one %s, found %d' % (what, h.count(old)))
    return h.replace(old, new, 1)


def main():
    h = open(PAGE, encoding='utf-8').read()

    old_desc = re.search(r'name="description" content="([^"]*)"', h).group(1)
    if h.count(old_desc) != 4:
        raise SystemExit('the old description appears %d times, expected 4' % h.count(old_desc))
    h = h.replace(old_desc, DESC)

    # the intro is generated from build/data/compare.json: edit the source, not the page
    data = json.load(open(COMPARE, encoding='utf-8'))
    data['c41.html']['intro'] = INTRO
    if APPLY:
        json.dump(data, open(COMPARE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    h = re.sub(r'<!--compare-intro:start-->.*?<!--compare-intro:end-->',
               '<!--compare-intro:start-->' + INTRO + '<!--compare-intro:end-->', h, count=1, flags=re.S)

    h = sub1(h, 'التلاتة اللي في المقارنة دي كلهم 50 لتر', 'الاتنين اللي في المقارنة دي 50 لتر',
             'the capacity paragraph')
    h = sub1(h, 'أرخص تلاتة بـ300 جنيه', 'أرخص الاتنين بـ300 جنيه', 'the Olympic why')

    # the decision summary and the spec card lose the third product
    start = h.index('<ul><li><span class="who">')
    h = h[:start] + SUMMARY + h[h.index('</ul>', start) + 5:]
    h = re.sub(r'<li><b>زانوسي Termo Smart 5441</b><span>.*?</span></li>', '', h, count=1, flags=re.S)
    h = sub1(h, 'المقارنة دي بين تلات سخانات كهرباء 50 لتر', 'المقارنة دي بين سخانين كهرباء 50 لتر',
             'opening paragraph') if 'المقارنة دي بين تلات سخانات كهرباء 50 لتر' in h else h

    # the card goes, a notice with its link and its last read stays after the two that are on sale
    card = re.search(r'<section class="model">.*?</section>', h, re.S)
    cards = re.findall(r'<section class="model">.*?</section>', h, re.S)
    third = [c for c in cards if SMART in c]
    if len(third) != 1:
        raise SystemExit('the 5441 card was not found exactly once')
    note = ('<div class="unavail" data-src="' + SMART + '" style="border:2px solid #b45309;'
            'background:#fff7ed;border-radius:12px;padding:12px 14px;margin:10px 0 14px">'
            '<b style="color:#b45309">غير متوفر حاليًا</b> — كانت في المقارنة: زانوسي '
            '<span class="mdl" dir="ltr" style="unicode-bidi:isolate;white-space:nowrap">Termo Smart 5441</span>، '
            'و2B وقّف بيعها، فشيلناها من الحسبة ومش بنوصي بيها. آخر سعر مقروء 4,699 جنيه في '
            '23 ديسمبر 2026، وده مش سعر بيع دلوقتي. '
            '<a href="' + SMART + '" target="_blank" rel="noopener nofollow">صفحة المنتج على 2B</a>.</div>')
    h = h.replace(third[0], '', 1)
    h = sub1(h, '<h2>المواصفات جنب بعض</h2>', note + '\n<h2>المواصفات جنب بعض</h2>', 'spec table heading')

    # the table drops its column
    tstart = h.index('<div class="tw"><table class="cmp">')
    tend = h.index('</table></div>', tstart) + len('</table></div>')
    h = h[:tstart] + TABLE + h[tend:]

    # the sources keep every link, and say which one the shop stopped selling
    h = sub1(h, '>زانوسي 5441 على 2B</a>', '>زانوسي 5441 على 2B (المتجر وقّف بيعه)</a>', '5441 source')

    # the difference and the verdict follow the two products on sale
    vstart = h.index('<h2>رأيي</h2>')
    vend = h.index('<div class="method">', vstart)
    h = h[:vstart] + '<h2>رأيي</h2>\n' + VERDICT + '\n' + h[vend:]
    dstart = h.index('<h2>الفرق الحقيقي</h2>')
    dend = h.index('<h2>رأيي</h2>', dstart)
    h = h[:dstart] + '<h2>الفرق الحقيقي</h2>\n' + DIFF + '\n' + h[dend:]

    # the FAQ answers about the three products; two are on sale now
    def fix_ld(m):
        try:
            obj = json.loads(m.group(1))
        except ValueError:
            return m.group(0)
        if not isinstance(obj, dict) or obj.get('@type') != 'FAQPage':
            return m.group(0)
        for q in obj.get('mainEntity', []):
            if 'كام' in (q.get('name') or '') and 'سعر' in (q.get('name') or ''):
                q['acceptedAnswer']['text'] = FAQ_PRICE_ANSWER
        return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False) + '</script>'

    h = re.sub(r'<script type="application/ld\+json">(.*?)</script>', fix_ld, h, flags=re.S)

    if APPLY:
        open(PAGE, 'w', encoding='utf-8').write(h)
        print('c41 rebuilt: two heaters on sale, the 5441 keeps its link and loses its card')
    else:
        print('dry run: the page would be rewritten')
    return 0


if __name__ == '__main__':
    sys.exit(main())
