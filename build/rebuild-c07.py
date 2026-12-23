#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""c07: rebuilt on the two Samsung phones 2B still sells, at the price the store prints today.

Main, 23 Dec: read the page myself, use the number on the store page — not the log's, not the old
page's — and build on what is available.

The read at 17:22 says: A08 4/128 Green, متوفر في المخزن, 11,599 (list 16,699). So the log was
right and the page's table was wrong: c07 said 11,799 in the table while its own verdict already
said 11,599. The A07 and the A16 are both out of stock.

The page's question was «which cheap Samsung», so it is rebuilt as that question with the two
phones that are on sale: A08 at 11,599 and A27 5G at 20,499. The A07 and A16 keep their links and
their last reads, and nothing recommends them.

    python3 build/rebuild-c07.py [--apply]
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
PAGE = os.path.join(ROOT, 'c07.html')
COMPARE = os.path.join(ROOT, 'build', 'data', 'compare.json')

A07 = 'https://2b.com.eg/ar/samsung-galaxy-a07-4gb-ram-64gb-black.html'
A16 = 'https://2b.com.eg/ar/samsung-galaxy-a16-4gb-ram-128gb-grey.html'
A27 = 'https://2b.com.eg/en/samsung-galaxy-a27-5g-8gb-ram-128gb-black.html'

TITLE = 'موبايلات سامسونج: أرخص المتوفر A08 ولا A27 5G؟ | اشتري صح'
DESC = ('مقارنة سامسونج A08 بـ11,599 جنيه (4/128 وشاشة 90 هرتز) وA27 5G بـ20,499 (8/128 و5G وتلات '
        'كاميرات)، بأسعار 2B مقروءة 23 ديسمبر 2026. الفرق في الرام والشبكة والكاميرا، مش في السعر بس.')

INTRO = ('<p>الصفحة دي كانت بتقارن سامسونج A07 وA08 وA16. A07 وA16 الاتنين بقوا مش متوفرين على 2B، '
         'فالمقارنة اتعادت على اللي متوفر فعلاً: <b>A08</b> — أرخص سامسونج موجود — و<b>A27 5G</b> '
         'اللي بعده. السؤال بقى: تدفع 11,599 ولا 20,499، وإيه اللي بتاخده مقابل الفرق؟</p>')

SUMMARY = (
    '<ul><li><span class="who">لو عايز أرخص سامسونج متوفر::</span> A08 4/128 بـ11,599 جنيه، شاشة '
    '6.7 بوصة 90 هرتز وذاكرة 128 جيجا.</li>'
    '<li><span class="who">لو عايز رام أكبر و5G وتلات كاميرات::</span> A27 5G 8/128 بـ20,499 جنيه، '
    'أي 8,900 جنيه زيادة.</li></ul>')

A27_CARD = (
    '<section class="model">\n'
    '<div class="model-h"><div class="tile" style="background:linear-gradient(160deg,#1428a0,#0b1a66)">Samsung</div>'
    '<div><h3>سامسونج جالاكسي A27 5G، 8/128</h3></div></div>\n'
    '<p class="pick"><span class="pick-lab">الأقوى</span><b>8/128 و5G وتلات كاميرات بـ20,499 جنيه.</b></p>'
    '<p class="why">ضعف الرام اللي في A08 (8 مقابل 4)، ودعم 5G، وتلات كاميرات خلفية منشورة بدل واحدة. '
    'المقابل 8,900 جنيه زيادة.</p><div class="specstrip"><div><b>الشاشة</b>6.7 بوصة 1080×2340</div>'
    '<div><b>الرام</b>8 جيجا</div><div><b>الذاكرة</b>128 جيجا</div><div><b>الشبكة</b>5G</div>'
    '<div><b>الكاميرا</b>50+5+2</div><div><b>السعر</b>20,499 جنيه</div></div>\n'
    '<div class="pc"><div class="pros"><h4>مميزات</h4><ul><li>رام 8 جيجا، ضعف A08</li><li>دعم 5G</li>'
    '<li>تلات كاميرات خلفية وسيلفي 12 ميجابكسل منشورة</li></ul></div>\n'
    '<div class="cons"><h4>عيوب</h4><ul><li>أغلى بـ8,900 جنيه من A08</li>'
    '<li>نوع الشاشة والزجاج مش منشورين على صفحة المنتج</li></ul></div></div>\n'
    '<div class="fit"><div class="yes"><b>يناسبك لو:</b> ميزانيتك تسمح، وعايز رام أكبر و5G وتقعد '
    'معاك سنين.</div><div class="no"><b>مش مناسب لو:</b> الاستخدام مكالمات وسوشيال وتصوير عادي.</div></div>\n'
    '<div class="marks"><div class="mrow"><span>الرام</span><span class="mk best">8 جيجا</span></div>'
    '<div class="mrow"><span>الذاكرة</span><span class="mk mid">128 جيجا</span></div>'
    '<div class="mrow"><span>السعر</span><span class="mk worst">20,499 جنيه</span></div></div>'
    '<p class="scorenote">العلامة نسبية بين الموديلات اللي في المقارنة دي، من الأرقام اللي الشركات '
    'نشرتها. والشرطة (—) معناها إن الشركة مش ناشرة رقم.</p>\n'
    '<!-- amz:start --><div class="amz"><div class="amz-h">متاح على أمازون مصر</div><p class="amz-lead">'
    'مش بنبيع الجهاز ده. اللينك بيوديك على أمازون، وبناخد عمولة لو اشتريت منه.</p>'
    '<a href="https://www.amazon.eg/s?k=%D8%B3%D8%A7%D9%85%D8%B3%D9%88%D9%86%D8%AC%20A27%205G&tag=istirisah-21" '
    'target="_blank" rel="sponsored nofollow noopener">شوف أسعار وبدائل على أمازون مصر</a></div>'
    '<!-- amz:end --></section>')


def note(src, name, price, day):
    return ('<div class="unavail" data-src="' + src + '" style="border:2px solid #b45309;background:#fff7ed;'
            'border-radius:12px;padding:12px 14px;margin:10px 0 14px"><b style="color:#b45309">غير متوفر حاليًا</b> — '
            'كانت في المقارنة: سامسونج جالاكسي ' + name + '، و2B وقّف بيعها، فشيلناها من الحسبة ومش بنوصي '
            'بها. آخر سعر مقروء ' + price + ' جنيه في ' + day + '، وده مش سعر بيع دلوقتي. '
            '<a href="' + src + '" target="_blank" rel="noopener nofollow">صفحة المنتج على 2B</a>.</div>')


TABLE = (
    '<div class="tw"><table class="cmp"><thead><tr><th>المواصفة</th><th>سامسونج A08</th>'
    '<th>سامسونج A27 5G</th></tr></thead><tbody>'
    '<tr><td data-label="المواصفة">الشاشة</td><td>6.7 بوصة، 720×1600 PLS LCD، 90 هرتز</td>'
    '<td>6.7 بوصة، 1080×2340 (النوع مش منشور)</td></tr>'
    '<tr><td data-label="المواصفة">الرام</td><td>4 جيجا</td><td>8 جيجا</td></tr>'
    '<tr><td data-label="المواصفة">الذاكرة</td><td>128 جيجا</td><td>128 جيجا</td></tr>'
    '<tr><td data-label="المواصفة">الشبكة</td><td>4G</td><td>5G</td></tr>'
    '<tr><td data-label="المواصفة">الكاميرا الخلفية</td><td>50 ميجابكسل</td><td>تلاتية 50+5+2 ميجابكسل</td></tr>'
    '<tr><td data-label="المواصفة">الكاميرا الأمامية</td><td>—</td><td>12 ميجابكسل</td></tr>'
    '<tr><td data-label="المواصفة">السعر 23 ديسمبر 2026</td><td>11,599 جنيه</td><td>20,499 جنيه</td></tr>'
    '<tr><td data-label="المواصفة">قبل الخصم</td><td>16,699 جنيه</td><td>29,599 جنيه</td></tr>'
    '</tbody></table></div>')

DIFF = (
    '<p>الفرق الأول في الرام: A08 رام 4 جيجا وA27 5G رام 8. ده الفرق اللي بيبان بعد سنة استخدام '
    'مع التطبيقات الثقيلة، وأكتر من فرق الشاشة على الورق.</p>'
    '<p>الفرق التاني في الشبكة والكاميرا: A27 5G بيدعم 5G وبينشر تلات كاميرات خلفية (50+5+2) وسيلفي '
    '12 ميجابكسل، وA08 بينشر كاميرا واحدة 50 ميجابكسل.</p>'
    '<p>والفرق التالت في السعر: 11,599 مقابل 20,499، يعني 8,900 جنيه — أكبر من فرق أي مواصفة في '
    'الجدول. السؤال الحقيقي: هل الرام والـ5G والكاميرا التلاتية تستاهل 8,900 جنيه بالنسبة لاستخدامك؟</p>')

VERDICT = (
    '<p>لو استخدامك مكالمات وسوشيال وتصوير عادي: A08 بـ11,599 جنيه كفاية، وشاشته 90 هرتز وذاكرته '
    '128 جيجا. لو عايز الموبايل يقعد معاك سنين برام 8 جيجا و5G وتلات كاميرات: A27 5G بـ20,499 جنيه، '
    'والفرق 8,900 جنيه. وسامسونج A07 وA16 اللي كانوا في المقارنة، 2B وقّف بيعهم، فمش داخلين في '
    'الحسبة ولا في التوصية.</p>')

FAQ = [
    ('أنهي واحد أحسن لو الميزانية محدودة؟',
     'A08 بـ11,599 جنيه. أرخص سامسونج متوفر على 2B، وذاكرته 128 جيجا وشاشته 90 هرتز.'),
    ('فرق 8,900 جنيه بينهم بيروح في إيه؟',
     'الرام (8 مقابل 4 جيجا)، ودعم 5G، وتلات كاميرات خلفية بدل واحدة، وسيلفي 12 ميجابكسل منشور.'),
    ('ليه A07 وA16 مش في المقارنة؟',
     'الاتنين مش متوفرين على 2B وقت القراية. لينك صفحتهم موجود في المصادر وآخر سعر مقروء لكل واحد.'),
]


def sub1(h, old, new, what):
    if h.count(old) != 1:
        raise SystemExit('expected exactly one %s, found %d' % (what, h.count(old)))
    return h.replace(old, new, 1)


def main():
    h = open(PAGE, encoding='utf-8').read()

    old_title = re.search(r'<title>(.*?)</title>', h).group(1)
    h = sub1(h, '<title>%s</title>' % old_title, '<title>%s</title>' % TITLE, 'title')
    h = sub1(h, '<h1>%s</h1>' % old_title[:-len(' | اشتري صح')],
             '<h1>%s</h1>' % TITLE[:-len(' | اشتري صح')], 'h1')
    h = sub1(h, '<meta property="og:title" content="%s">' % old_title,
             '<meta property="og:title" content="%s">' % TITLE, 'og title')

    old_desc = re.search(r'name="description" content="([^"]*)"', h).group(1)
    h = h.replace(old_desc, DESC)

    data = json.load(open(COMPARE, encoding='utf-8'))
    if 'c07.html' in data:
        data['c07.html']['intro'] = INTRO
        if APPLY:
            json.dump(data, open(COMPARE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    h = re.sub(r'<!--compare-intro:start-->.*?<!--compare-intro:end-->',
               '<!--compare-intro:start-->' + INTRO + '<!--compare-intro:end-->', h, count=1, flags=re.S)

    start = h.index('<ul><li><span class="who">')
    h = h[:start] + SUMMARY + h[h.index('</ul>', start) + 5:]

    # spec card: two products (matched up to its own sc-note line: a lazy `</div></div>`
    # would run past the card and swallow the first product card)
    h = re.sub(r'<div class="speccard">.*?<p class="sc-note">.*?</p></div>',
               '<div class="speccard"><div class="sc-top"><span class="sc-lab">مقارنة</span></div><ul>'
               '<li><b>سامسونج A08</b><span>6.7 بوصة 90 هرتز<br>4/128<br>50 ميجابكسل</span></li>'
               '<li><b>سامسونج A27 5G</b><span>6.7 بوصة 1080×2340<br>8/128<br>5G وتلات كاميرات</span></li>'
               '</ul><p class="sc-note">المواصفات والأسعار من صفحات المنتج على 2B، مقروءة 23 ديسمبر 2026. '
               'السعر الحالي على صفحة المنتج.</p></div>', h, count=1, flags=re.S)

    # the A07 and A16 cards go; the A27 card takes their place; the notes sit after the cards
    cards = re.findall(r'<section class="model">.*?</section>', h, re.S)
    def by_model(code):
        out = []
        for c in cards:
            m = re.search(r'<h3>(.*?)</h3>', c, re.S)
            if m and code in re.sub('<[^>]+>', ' ', m.group(1)):
                out.append(c)
        return out
    a07 = by_model('A07')
    a16 = by_model('A16')
    if len(a07) != 1 or len(a16) != 1:
        raise SystemExit('expected one A07 card and one A16 card, found %d and %d' % (len(a07), len(a16)))
    h = h.replace(a07[0], '', 1)
    h = h.replace(a16[0], A27_CARD, 1)
    h = sub1(h, '<h2>المواصفات جنب بعض</h2>',
             note(A07, 'A07 4/64', '9,999', '23 ديسمبر 2026') + '\n' +
             note(A16, 'A16 4/128', '12,799', '23 ديسمبر 2026') + '\n<h2>المواصفات جنب بعض</h2>',
             'spec table heading')

    tstart = h.index('<div class="tw"><table class="cmp">')
    tend = h.index('</table></div>', tstart) + len('</table></div>')
    h = h[:tstart] + TABLE + h[tend:]

    h = sub1(h, '>سامسونج A07 على 2B</a>', '>سامسونج A07 على 2B (المتجر وقّف بيعه)</a>', 'A07 source')
    h = sub1(h, '>سامسونج A16 على 2B</a>', '>سامسونج A16 على 2B (المتجر وقّف بيعه)</a>', 'A16 source')
    h = sub1(h, '>سامسونج A08 على 2B</a>',
             '>سامسونج A08 على 2B</a>، <a href="' + A27 + '" target="_blank" rel="noopener">'
             'سامسونج A27 5G على 2B</a>', 'A08 source')

    vstart = h.index('<h2>رأيي</h2>')
    vend = h.index('<div class="method">', vstart)
    h = h[:vstart] + '<h2>رأيي</h2>\n' + VERDICT + '\n' + h[vend:]
    dstart = h.index('<h2>الفرق الحقيقي</h2>')
    dend = h.index('<h2>رأيي</h2>', dstart)
    h = h[:dstart] + '<h2>الفرق الحقيقي</h2>\n' + DIFF + '\n' + h[dend:]

    def fix_ld(m):
        try:
            obj = json.loads(m.group(1))
        except ValueError:
            return m.group(0)
        if not isinstance(obj, dict):
            return m.group(0)
        if obj.get('@type') == 'Article':
            obj['headline'] = TITLE
            obj['description'] = DESC
        elif obj.get('@type') == 'FAQPage':
            obj['mainEntity'] = [{'@type': 'Question', 'name': q,
                                  'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in FAQ]
        else:
            return m.group(0)
        return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False) + '</script>'

    h = re.sub(r'<script type="application/ld\+json">(.*?)</script>', fix_ld, h, flags=re.S)

    if APPLY:
        open(PAGE, 'w', encoding='utf-8').write(h)
        print('c07 rebuilt: A08 11,599 against A27 5G 20,499; A07 and A16 keep their links')
    else:
        print('dry run: the page would be rewritten')
    return 0


if __name__ == '__main__':
    sys.exit(main())
