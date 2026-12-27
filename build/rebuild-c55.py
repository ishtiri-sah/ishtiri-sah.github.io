#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""c55: rebuilt on the two fridges 2B still sells.

Main, 23 Dec: «صفحة بتقول مش متوفر في الأول واختاره في الآخر دي أكبر غلطة في الموقع». The
Toshiba GR-RT468WE went out of stock, so the comparison is Beko RDNE400 against Tornado
RF45FTVBK, the Toshiba keeps its link at the end with its last read and its date, and nothing
recommends it.

The page also carried an ItemList and an FAQ naming سامسونج RB7300T, توشيبا GR-EF37-S and فريش
FNT-B400 KT — three products that are not on it. They were left over from an earlier version and
would have told Google the page is about something else.

    python3 build/rebuild-c55.py [--apply]
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
PAGE = os.path.join(ROOT, 'c55.html')
COMPARE = os.path.join(ROOT, 'build', 'data', 'compare.json')

TOSHIBA = ('https://2b.com.eg/ar/toshiba-inverter-refrigerator-gross-388-liter-net-338-liter-'
           '2-doors-no-frost-starry-silver-gr-rt468we-pmn-49-pro.html')
BEKO = ('https://2b.com.eg/ar/beko-refrigerator-400-liter-net-capacity-350-liter-2-doors-'
        'no-frost-silver-rdne400k02dxieg.html')
TORNADO = 'https://2b.com.eg/ar/tornado-refrigerator-351-liter-inverter-no-frost-black-rf45ftvbk.html'

TITLE = 'ثلاجة 350 لتر: بيكو ولا تورنيدو؟ | اشتري صح'
DESC = ('مقارنة ثلاجتين 350-351 لتر بأسعار 2B يوم 23 ديسمبر 2026: بيكو 20,049 جنيه بسعة صافية '
        '350 لتر وتبريد مزدوج، وتورنيدو 27,099 بتلات أبواب وأبعاد معلنة. الفرق في الأبواب والأبعاد والضمان.')
INTRO = ('<p>المقارنة دي بين ثلاجتين في حدود 350 لتر: بيكو وتورنيدو. كانت معاهم توشيبا '
         'GR-RT468WE، بس 2B وقّف بيعها، فشيلناها من الحسبة وسبنا لينك صفحتها في آخر المقارنة. '
         'الفرق الحقيقي بين الاتنين في السعة الصافية والأبواب والأبعاد والضمان.</p>')

SUMMARY = (
    '<ul><li><span class="who">لو عايز أقل سعر وتبريد مزدوج مستقل::</span> بيكو '
    '<span class="mdl" dir="ltr" style="unicode-bidi:isolate;white-space:nowrap">RDNE400K02DXIEG</span> '
    'بـ20,049 جنيه، 350 لتر صافي وتبريد مزدوج وضمان 5 سنوات.</li>'
    '<li><span class="who">لو عايز أكبر سعة صافية وأبعاد معلنة وتلات أبواب::</span> تورنيدو '
    '<span class="mdl" dir="ltr" style="unicode-bidi:isolate;white-space:nowrap">RF45FTVBK</span> '
    'بـ27,099 جنيه، 351 لتر وأبعاد 665×752×1753 مم.</li></ul>')

TABLE = (
    '<div class="tw"><table class="cmp"><thead><tr><th>المواصفة</th><th>بيكو RDNE400</th>'
    '<th>تورنيدو RF45FTVBK</th></tr></thead><tbody>'
    '<tr><td data-label="المواصفة">السعة الصافية</td><td>350 لتر</td><td>351 لتر</td></tr>'
    '<tr><td data-label="المواصفة">السعة الإجمالية</td><td>400 لتر</td><td>—</td></tr>'
    '<tr><td data-label="المواصفة">الأبواب</td><td>2 باب، فريزر علوي</td><td>3 أبواب</td></tr>'
    '<tr><td data-label="المواصفة">نظام التبريد</td><td>نو فروست، تبريد مزدوج</td><td>نو فروست</td></tr>'
    '<tr><td data-label="المواصفة">الضاغط / الطاقة</td><td>—</td><td>انفرتر، فئة A</td></tr>'
    '<tr><td data-label="المواصفة">الأبعاد</td><td>—</td><td>665 × 752 × 1753 مم</td></tr>'
    '<tr><td data-label="المواصفة">الضمان</td><td>5 سنوات</td><td>5 سنوات</td></tr>'
    '<tr><td data-label="المواصفة">بلد الصناعة</td><td>مصر</td><td>مصر</td></tr>'
    '<tr><td data-label="المواصفة">اللون</td><td>فضي</td><td>أسود</td></tr>'
    '<tr><td data-label="المواصفة">السعر 23 ديسمبر 2026</td><td>20,049 ج.م</td>'
    '<td>27,099 ج.م</td></tr></tbody></table></div>')

DIFF = (
    '<p>الفرق الأول في السعة: بيكو 350 لتر صافي وتورنيدو 351، يعني لتر واحد مش بيغير قرار. '
    'اللي بيفرق إن بيكو بتنشر الإجمالي كمان (400 لتر)، فتعرف إن 50 لتر بتروح في الهيكل والعزل؛ '
    'وتورنيدو مش منشورة إجماليها على صفحة المنتج أصلاً.</p>'
    '<p>الفرق التاني في الأبواب والتبريد: تورنيدو تلات أبواب، وبيكو بابين بفريزر علوي، بس '
    'بأنظمة تبريد مستقلة للثلاجة والفريزر، وده اللي بيمنع انتقال ريحة السمك لدرج الخضار.</p>'
    '<p>الفرق التالت في الأبعاد: تورنيدو الوحيد اللي بينشر عرض وارتفاع وعمق بالمليمتر '
    '(665×752×1753). بيكو مش ناشرة أبعاد على صفحة المنتج، فلو مطبخك ضيق، ده مش تفصيلة صغيرة.</p>'
    '<p>والفرق الرابع في السعر: 20,049 مقابل 27,099، يعني 7,050 جنيه. مقابل الفرق ده بتاخد تلات '
    'أبواب وأبعاد معلنة وضاغط انفرتر معلن؛ والضمان 5 سنين في الاتنين، فمش فرق في الضمان.</p>')

VERDICT = (
    '<p>لو هختار لنفسي: بيكو <span class="mdl" dir="ltr" style="unicode-bidi:isolate;'
    'white-space:nowrap">RDNE400K02DXIEG</span>، لأن 20,049 جنيه مع 350 لتر صافي وتبريد مزدوج '
    'مستقل هو أقل مبلغ يوصل لسعة الفئة دي، والضمان 5 سنين زي التورنيدو. وتورنيدو يستاهل فرق '
    '7,050 جنيه لو الأبعاد هي المشكلة الحقيقية في مطبخك، أو محتاج تلات أبواب وضاغط انفرتر معلن، '
    'لأن الأبعاد المعلنة بتوفر عليك رجوع المنتج. وتوشيبا GR-RT468WE اللي كانت في المقارنة، 2B '
    'وقّف بيعها، فمش داخلة في الحسبة ولا في التوصية.</p>')

FAQ = [
    ('340 لتر كفاية لكام؟',
     'لعيلة من 4 لـ5 أفراد. لو بتشترى مرة واحدة في الأسبوع، الفريزر الكبير بيفرق أكتر من الثلاجة.'),
    ('No Frost بينشف الأكل؟',
     'بيقلل الرطوبة شوية، فحط الأكل في علب مقفولة والخضار في درج الخضار.'),
    ('الضمان 5 سنين معناه الجهاز كله؟',
     'لأ دايمًا. اقرا الشروط: ضمان الضاغط بس ولا شامل الجهاز، وقطع غيار وعمالة ولا قطع غيار بس.'),
    ('اللون بيفرق؟',
     'الستانلس بيبان فيه البصمات بس سهل التنضيف. الأبيض بيبان فيه الاتساع أسرع.'),
    ('ثلاجة 350 لتر كام قدم؟',
     'حوالي 12.4 قدم مكعب (القدم = 28.3 لتر تقريباً). اللي في المقارنة دي: بيكو 350 لتر صافي، '
     'وتورنيدو 351. قارن بالصافي مش بالإجمالي.'),
]
ITEMS = [('بيكو RDNE400', 'Beko'), ('تورنيدو RF45FTVBK', 'Tornado')]


def sub1(text, old, new, what):
    if text.count(old) != 1:
        raise SystemExit('expected exactly one %s, found %d' % (what, text.count(old)))
    return text.replace(old, new, 1)


def main():
    h = open(PAGE, encoding='utf-8').read()

    h = sub1(h, '<title>ثلاجة 350 لتر: توشيبا ولا بيكو ولا تورنيدو؟ | اشتري صح</title>',
             '<title>%s</title>' % TITLE, 'title')
    h = sub1(h, 'ثلاجة 350 لتر: توشيبا ولا بيكو ولا تورنيدو؟</h1>',
             'ثلاجة 350 لتر: بيكو ولا تورنيدو؟</h1>', 'h1')
    # the twitter title still named سامسونج وفريش from an older version of the page
    h = sub1(h, 'ثلاجة 350 لتر: سامسونج ولا توشيبا ولا فريش؟ | اشتري صح', TITLE, 'twitter title')
    h = sub1(h, '<meta property="og:title" content="ثلاجة 350 لتر: توشيبا ولا بيكو ولا تورنيدو؟ | اشتري صح">',
             '<meta property="og:title" content="%s">' % TITLE, 'og title')

    old_desc = ('مقارنة تلات ثلاجات 338-351 لتر بأسعار 2B يوم 23 ديسمبر 2026: توشيبا 19,899 جنيه '
                'بضمان 10 سنوات، بيكو 20,049 بسعة صافية 350 لتر، وتورنيدو 27,099 بأبعاد معلنة. '
                'الفرق في السعة الصافية والضمان.')
    # meta, og, twitter and the Article node: one description, four places
    if h.count(old_desc) != 4:
        raise SystemExit('expected the old description four times, found %d' % h.count(old_desc))
    h = h.replace(old_desc, DESC)

    # the intro is generated from build/data/compare.json: edit the source, not the page
    data = json.load(open(COMPARE, encoding='utf-8'))
    data['c55.html']['intro'] = INTRO
    if APPLY:
        json.dump(data, open(COMPARE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    h = re.sub(r'<!--compare-intro:start-->.*?<!--compare-intro:end-->',
               '<!--compare-intro:start-->' + INTRO + '<!--compare-intro:end-->', h, count=1, flags=re.S)

    # the decision summary: two products, no Toshiba
    h = sub1(h, h[h.index('<ul><li><span class="who">لو عايز أرخص سعر'):h.index('</ul>', h.index('لو عايز أرخص سعر')) + 5],
             SUMMARY, 'decision summary')

    # the spec card loses the Toshiba
    h = sub1(h, '<li><b>توشيبا GR-RT468WE</b><span>338 لتر صافي<br>نو فروست، انفرتر<br>ضمان 10 سنوات</span></li>',
             '', 'spec card row')
    h = sub1(h, 'المقارنة دي بين تلات ثلاجات في نفس الفئة (338-351 لتر)',
             'المقارنة دي بين ثلاجتين في نفس الفئة (350-351 لتر)', 'opening paragraph')

    # the sources keep every link, and say which one the shop stopped selling
    h = sub1(h, '>توشيبا GR-RT468WE على 2B</a>',
             '>توشيبا GR-RT468WE على 2B (المتجر وقّف بيعه)</a>', 'toshiba source link')

    # the Toshiba card goes; a plain note with its link and its last read stays
    start = h.index('<section class="model">')
    end = h.index('</section>', start) + len('</section>')
    card = h[start:end]
    if TOSHIBA not in card:
        raise SystemExit('the first card is not the Toshiba card')
    note = ('<div class="unavail" data-src="' + TOSHIBA + '" style="border:2px solid #b45309;'
            'background:#fff7ed;border-radius:12px;padding:12px 14px;margin:10px 0 14px">'
            '<b style="color:#b45309">غير متوفر حاليًا</b> — كانت في المقارنة: توشيبا '
            '<span class="mdl" dir="ltr" style="unicode-bidi:isolate;white-space:nowrap">GR-RT468WE-PMN</span>، '
            'و2B وقّف بيعها، فشيلناها من الحسبة ومش بنوصي بيها. آخر سعر مقروء 19,899 جنيه في '
            '23 ديسمبر 2026، وده مش سعر بيع دلوقتي. '
            '<a href="' + TOSHIBA + '" target="_blank" rel="noopener nofollow">صفحة المنتج على 2B</a>.</div>')
    # the note goes after the two cards that are on sale: the comparison leads with what you can buy
    h = h[:start] + h[end:]
    h = sub1(h, '<h2>المواصفات جنب بعض</h2>', note + '\n<h2>المواصفات جنب بعض</h2>', 'spec table heading')

    # the table drops its column
    tstart = h.index('<div class="tw"><table class="cmp">')
    tend = h.index('</table></div>', tstart) + len('</table></div>')
    h = h[:tstart] + TABLE + h[tend:]

    # the difference and the verdict follow the two products that are on sale
    vstart = h.index('<h2>رأيي</h2>')
    vend = h.index('<div class="method">', vstart)
    h = h[:vstart] + '<h2>رأيي</h2>\n' + VERDICT + '\n' + h[vend:]
    dstart = h.index('<h2>الفرق الحقيقي</h2>')
    dend = h.index('<h2>رأيي</h2>', dstart)
    h = h[:dstart] + '<h2>الفرق الحقيقي</h2>\n' + DIFF + '\n' + h[dend:]

    # the two remaining cards still compared themselves with the Toshiba: every claim about it
    # (cheaper than, half its warranty, 12 litres more, 7,000 cheaper) is gone
    h = sub1(h, 'أكبر سعة صافية في المقارنة (350 لتر) بسعر قريب من توشيبا.',
             'تبريد مزدوج مستقل و350 لتر صافي بأقل سعر في المقارنة.', 'beko why')
    h = sub1(h, '<li>سعره 20,049 جنيه، أي 150 جنيه زيادة عن توشيبا مقابل 12 لتر صافي</li>',
             '<li>أرخص من التورنيدو بـ7,050 جنيه</li>', 'beko pros price')
    h = sub1(h, '<li>الضمان 5 سنوات، نص ضمان توشيبا</li>', '', 'beko cons warranty')
    h = sub1(h, '<div class="fit"><div class="yes"><b>يناسبك لو:</b> السعة الصافية هي اللي بتهمك، وعايز فريزر مستقل التبريد.</div>'
                '<div class="no"><b>مش مناسب لو:</b> عايز أطول ضمان، أو محتاج تعرف الأبعاد قبل الشراء.</div></div>',
             '<div class="fit"><div class="yes"><b>يناسبك لو:</b> السعر والتبريد المستقل للفريزر هما الأولوية.</div>'
             '<div class="no"><b>مش مناسب لو:</b> محتاج تعرف الأبعاد قبل الشراء، أو عايز تلات أبواب.</div></div>',
             'beko fit')
    h = sub1(h, '<li>أغلى بـ7,000 جنيه من توشيبا مقابل 13 لتر صافي زيادة</li>',
             '<li>أغلى بـ7,050 جنيه من بيكو مقابل لتر صافي واحد زيادة وتلات أبواب</li>', 'tornado cons price')
    h = sub1(h, 'ومستعد تدفع فرق 7,000 جنيه.', 'ومستعد تدفع فرق 7,050 جنيه.', 'tornado fit')
    # the marks are relative: the largest net capacity is the Tornado's now, not the Beko's
    h = sub1(h, '<div class="mrow"><span>السعة الصافية</span><span class="mk best">350 لتر</span></div>',
             '<div class="mrow"><span>السعة الصافية</span><span class="mk mid">350 لتر</span></div>', 'beko mark')
    h = sub1(h, '<div class="mrow"><span>السعة الصافية</span><span class="mk mid">351 لتر</span></div>',
             '<div class="mrow"><span>السعة الصافية</span><span class="mk best">351 لتر</span></div>', 'tornado mark')
    h = sub1(h, '<span class="pick-lab">لأكبر سعة صافية بنفس السعر</span>',
             '<span class="pick-lab">لأقل سعر وتبريد مزدوج مستقل</span>', 'beko pick label')
    h = sub1(h, '<span class="pick-lab">لأبعاد معلنة وتلات أبواب</span>',
             '<span class="pick-lab">لأكبر سعة وأبعاد معلنة وتلات أبواب</span>', 'tornado pick label')

    # structured data: the FAQ and the ItemList named three products the page does not have
    def fix_ld(m):
        try:
            obj = json.loads(m.group(1))
        except ValueError:
            return m.group(0)
        if not isinstance(obj, dict):
            return m.group(0)
        if obj.get('@type') == 'FAQPage':
            obj['mainEntity'] = [{'@type': 'Question', 'name': q,
                                  'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in FAQ]
        elif obj.get('@type') == 'Article':
            # the headline and the description are the page's own words: they follow the page
            obj['headline'] = TITLE
            obj['description'] = DESC
        elif obj.get('@type') == 'ItemList':
            obj['itemListElement'] = [
                {'@type': 'ListItem', 'position': i + 1,
                 'item': {'@type': 'Product', 'name': n, 'brand': {'@type': 'Brand', 'name': b}}}
                for i, (n, b) in enumerate(ITEMS)]
        else:
            return m.group(0)
        return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False) + '</script>'

    h = re.sub(r'<script type="application/ld\+json">(.*?)</script>', fix_ld, h, flags=re.S)

    if APPLY:
        open(PAGE, 'w', encoding='utf-8').write(h)
        print('c55 rebuilt: two products, the Toshiba keeps its link and loses its card')
    else:
        print('dry run: the page would be rewritten')
    return 0


if __name__ == '__main__':
    sys.exit(main())
