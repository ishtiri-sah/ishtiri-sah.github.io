#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""c57: rebuilt on the two 5G phones 2B still sells at the same price.

Main, 23 Dec: rebuild on what is available, and never leave a page recommending something nobody
can buy. The Samsung A16 is out of stock, and so is the A17 4G that would have replaced it — so
the page's original question (4G against 5G, 7,700 apart) has no 4G side left at 2B.

What the store does have, read today at 17:19, is the A27 5G 8/128 at 20,499 — the same price as
the A17 5G 8/256 already on the page. That is a better question than the one the page asked: same
money, half the storage. The A16 keeps its link and its last read, and nothing recommends it.

    python3 build/rebuild-c57.py [--apply]
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
PAGE = os.path.join(ROOT, 'c57.html')
COMPARE = os.path.join(ROOT, 'build', 'data', 'compare.json')

A16 = 'https://2b.com.eg/ar/samsung-galaxy-a16-4gb-ram-128gb-grey.html'
A27 = 'https://2b.com.eg/en/samsung-galaxy-a27-5g-8gb-ram-128gb-black.html'

TITLE = 'سامسونج A17 5G ولا A27 5G؟ نفس السعر وفرق الذاكرة | اشتري صح'
DESC = ('مقارنة A17 5G وA27 5G على 2B بنفس السعر: 20,499 جنيه للاتنين. A17 5G بذاكرة 256 جيجا '
        'وزجاج Gorilla Glass Victus، وA27 5G بذاكرة 128 جيجا وتلات كاميرات خلفية وسيلفي 12 '
        'ميجابكسل. الفرق في الذاكرة والحماية.')

INTRO = ('<p>الصفحة دي كانت بتقارن سامسونج A16 بـA17 5G. الاتنين A16 وA17 4G اللي كانوا هيعوضوه '
         'بقوا مش متوفرين على 2B، فالمقارنة اتعادت على اللي متوفر فعلاً: <b>A17 5G</b> و'
         '<b>A27 5G</b> — وبنفس السعر بالظبط. السؤال بقى: نفس الفلوس، تاخد ذاكرة 256 جيجا ولا '
         '128 مع تلات كاميرات؟</p>')

SUMMARY = (
    '<ul><li><span class="who">لو عايز أكبر ذاكرة بنفس السعر::</span> سامسونج جالاكسي A17 5G '
    'بـ20,499 جنيه، رام 8 وذاكرة 256 جيجا وزجاج Gorilla Glass Victus.</li>'
    '<li><span class="who">لو تلات كاميرات وسيلفي 12 ميجابكسل أرقام مهمة عندك::</span> سامسونج '
    'جالاكسي A27 5G بـ20,499 جنيه، رام 8 وذاكرة 128 جيجا.</li></ul>')

A27_CARD = (
    '<section class="model">\n'
    '<div class="model-h"><div class="tile" style="background:linear-gradient(160deg,#1428a0,#0b1a66)">Samsung</div>'
    '<div><h3>سامسونج جالاكسي A27 5G، 8/128</h3></div></div>\n'
    '<p class="pick"><span class="pick-lab">نفس السعر، نص الذاكرة</span><b>8/128 و5G بـ20,499 جنيه، '
    'وكان معروض بـ29,599 قبل الخصم.</b></p><p class="why">نفس الرام ونفس المقاس ونفس السعر بالظبط، '
    'بس الذاكرة 128 جيجا بدل 256. صفحة المنتج بتنشر تلات كاميرات خلفية وسيلفي 12 ميجابكسل، ومش '
    'منشورة نوع الشاشة ولا الزجاج.</p><div class="specstrip"><div><b>الشاشة</b>6.7 بوصة 1080×2340</div>'
    '<div><b>الرام</b>8 جيجا</div><div><b>الذاكرة</b>128 جيجا</div><div><b>الشبكة</b>5G</div>'
    '<div><b>الكاميرا</b>50+5+2</div><div><b>السعر</b>20,499 جنيه</div></div>\n'
    '<div class="pc"><div class="pros"><h4>مميزات</h4><ul><li>تلات كاميرات خلفية 50+5+2 ميجابكسل</li>'
    '<li>كاميرا سيلفي 12 ميجابكسل منشورة</li><li>5G وضمان سنة منشور على صفحة المنتج</li></ul></div>\n'
    '<div class="cons"><h4>عيوب</h4><ul><li>نفس سعر A17 5G بذاكرة نصها (128 مقابل 256)</li>'
    '<li>نوع الشاشة والزجاج مش منشورين على صفحة المنتج</li></ul></div></div>\n'
    '<div class="fit"><div class="yes"><b>يناسبك لو:</b> الكاميرا التلاتية والسيلفي 12 ميجابكسل '
    'أرقام بتهمك، والذاكرة 128 جيجا كفاية معاك.</div><div class="no"><b>مش مناسب لو:</b> بتخزّن '
    'صور وفيديو كتير، أو عايز أقصى مواصفات بأقل فلوس.</div></div>\n'
    '<div class="marks"><div class="mrow"><span>الشاشة</span><span class="mk mid">1080×2340</span></div>'
    '<div class="mrow"><span>الذاكرة</span><span class="mk worst">128 جيجا</span></div>'
    '<div class="mrow"><span>السعر</span><span class="mk mid">20,499 جنيه</span></div></div>'
    '<p class="scorenote">العلامة نسبية بين الموديلات اللي في المقارنة دي، من الأرقام اللي الشركات '
    'نشرتها. والشرطة (—) معناها إن الشركة مش ناشرة رقم.</p>\n'
    '<!-- amz:start --><div class="amz"><div class="amz-h">متاح على أمازون مصر</div><p class="amz-lead">'
    'مش بنبيع الجهاز ده. اللينك بيوديك على أمازون، وبناخد عمولة لو اشتريت منه.</p>'
    '<a href="https://www.amazon.eg/s?k=%D8%B3%D8%A7%D9%85%D8%B3%D9%88%D9%86%D8%AC%20A27%205G&tag=istirisah-21" '
    'target="_blank" rel="sponsored nofollow noopener">شوف أسعار وبدائل على أمازون مصر</a></div>'
    '<!-- amz:end --></section>')

NOTE = ('<div class="unavail" data-src="' + A16 + '" style="border:2px solid #b45309;background:#fff7ed;'
        'border-radius:12px;padding:12px 14px;margin:10px 0 14px"><b style="color:#b45309">غير متوفر حاليًا</b> — '
        'كانت في المقارنة: سامسونج جالاكسي A16 4/128، و2B وقّف بيعها (وكذلك A17 4G اللي كان هيعوضها)، '
        'فشيلناها من الحسبة ومش بنوصي بيها. آخر سعر مقروء 12,799 جنيه في 23 ديسمبر 2026، وده مش سعر '
        'بيع دلوقتي. <a href="' + A16 + '" target="_blank" rel="noopener nofollow">صفحة المنتج على 2B</a>.</div>')

TABLE = (
    '<div class="tw"><table class="cmp"><thead><tr><th>المواصفة</th><th>سامسونج A17 5G</th>'
    '<th>سامسونج A27 5G</th></tr></thead><tbody>'
    '<tr><td data-label="المواصفة">الشاشة</td><td>6.7 بوصة Super AMOLED، 1080×2340، 90 هرتز</td>'
    '<td>6.7 بوصة، 1080×2340 (النوع مش منشور)</td></tr>'
    '<tr><td data-label="المواصفة">الرام</td><td>8 جيجا</td><td>8 جيجا</td></tr>'
    '<tr><td data-label="المواصفة">الذاكرة</td><td>256 جيجا</td><td>128 جيجا</td></tr>'
    '<tr><td data-label="المواصفة">الشبكة</td><td>5G</td><td>5G</td></tr>'
    '<tr><td data-label="المواصفة">الكاميرا الخلفية</td><td>50 ميجابكسل</td><td>تلاتية 50+5+2 ميجابكسل</td></tr>'
    '<tr><td data-label="المواصفة">الكاميرا الأمامية</td><td>—</td><td>12 ميجابكسل</td></tr>'
    '<tr><td data-label="المواصفة">الزجاج</td><td>Gorilla Glass Victus</td><td>—</td></tr>'
    '<tr><td data-label="المواصفة">الضمان</td><td>—</td><td>سنة واحدة</td></tr>'
    '<tr><td data-label="المواصفة">السعر 23 ديسمبر 2026</td><td>20,499 جنيه</td><td>20,499 جنيه</td></tr>'
    '<tr><td data-label="المواصفة">قبل الخصم</td><td>28,899 جنيه</td><td>29,599 جنيه</td></tr>'
    '</tbody></table></div>')

DIFF = (
    '<p>الفرق الأول إن السعر واحد: 20,499 جنيه للاتنين. يعني القرار مش بالفلوس، وده اللي يخلي '
    'المقارنة دي مفيدة.</p>'
    '<p>الفرق التاني في الذاكرة: A17 5G بذاكرة 256 جيجا وA27 5G بـ128. 128 جيجا فرق بيبان بعد '
    'سنة أو سنتين مع الصور والفيديوهات، ومش بيتصلح بكارت ذاكرة في أغلب الموبايلات دلوقتي.</p>'
    '<p>الفرق التالت في الشاشة والزجاج: A17 5G منشور إنها Super AMOLED بزجاج Gorilla Glass Victus. '
    'صفحة A27 منشورة المقاس والدقة (6.7 بوصة، 1080×2340) بس مش منشورة نوع الشاشة ولا الزجاج — '
    'يعني مش نقدر نقول إنهم نفس الشاشة.</p>'
    '<p>والفرق الرابع في الكاميرا: A27 بتنشر تلات كاميرات خلفية (50+5+2) وسيلفي 12 ميجابكسل، '
    'وA17 5G منشورة 50 ميجابكسل. الأرقام دي مش بتتقارن على الورق لوحدها، بس هي الفرق المنشور.</p>')

VERDICT = (
    '<p>لو هختار لنفسي: سامسونج A17 5G — نفس السعر بالظبط، وبتاخد ضعف الذاكرة (256 مقابل 128) '
    'وزجاج Victus منشور. A27 5G يبقى اختيارك لو الكاميرا التلاتية وسيلفي 12 ميجابكسل أرقام بتهمك '
    'أكتر من المساحة، أو لو الذاكرة 128 جيجا كفاية معاك. وسامسونج A16 اللي كانت في المقارنة، '
    '2B وقّف بيعها، فمش داخلة في الحسبة ولا في التوصية.</p>')

FAQ = [
    ('أنهي واحد أسرع؟',
     'مفيش بنشمارك منشور على صفحة المنتج للموديلين، فمينفعش نقول مين أسرع. اللي منشور: الاتنين رام '
     '8 جيجا و5G، والفرق في الذاكرة (256 لـA17 5G و128 لـA27 5G).'),
    ('ينفع أشحن كل يوم؟',
     'أيوه، الشحن اليومي عادي. سعة البطارية مش منشورة على صفحة المنتج للموديلين، فاسأل البائع لو '
     'السعة مهمة معاك.'),
    ('فرق السعر يستاهل؟',
     'مفيش فرق سعر: الاتنين 20,499 جنيه. فالسؤال بقى الذاكرة والكاميرا مش الفلوس.'),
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
    if 'c57.html' in data:
        data['c57.html']['intro'] = INTRO
        if APPLY:
            json.dump(data, open(COMPARE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    h = re.sub(r'<!--compare-intro:start-->.*?<!--compare-intro:end-->',
               '<!--compare-intro:start-->' + INTRO + '<!--compare-intro:end-->', h, count=1, flags=re.S)

    start = h.index('<ul><li><span class="who">')
    h = h[:start] + SUMMARY + h[h.index('</ul>', start) + 5:]

    # the spec card and the line under it still describe the A16 pair
    h = sub1(h, '<li><b>سامسونج A16</b><span>6.7 بوصة AMOLED<br>4/128<br>كاميرا تلاتية</span></li>',
             '<li><b>سامسونج A27 5G</b><span>6.7 بوصة 1080×2340<br>8/128<br>تلات كاميرات</span></li>',
             'spec card row')
    h = sub1(h, '<li><b>سامسونج A17 5G</b><span>6.7 بوصة AMOLED<br>8/256<br>5G</span></li>',
             '<li><b>سامسونج A17 5G</b><span>6.7 بوصة AMOLED<br>8/256<br>Gorilla Victus</span></li>',
             'A17 spec row')
    h = sub1(h, 'الاتنين نفس الشاشة تقريبًا: 6.7 بوصة Super AMOLED بدقة 1080×2340 ومعدل 90 هرتز. '
                'الفرق في الرام والذاكرة ودعم 5G والسعر.',
             'الاتنين بنفس السعر (20,499 جنيه) وبنفس الرام (8 جيجا) وبدعم 5G. الفرق الحقيقي في الذاكرة '
             '(256 لـA17 5G و128 لـA27 5G) وفي الكاميرا والزجاج المنشور.',
             'the paragraph under the spec card')

    # the sources list every product, including the one that is no longer on sale
    h = sub1(h, '</a>، <a href="https://2b.com.eg/ar/samsung-galaxy-a17-5g-8gb-ram-256gb-gray.html"',
             '</a>، <a href="' + A27 + '" target="_blank" rel="noopener">سامسونج A27 5G على 2B</a>، '
             '<a href="https://2b.com.eg/ar/samsung-galaxy-a17-5g-8gb-ram-256gb-gray.html"',
             'sources list')

    cards = re.findall(r'<section class="model">.*?</section>', h, re.S)
    a16 = [c for c in cards if A16 in c]
    if len(a16) != 1:
        raise SystemExit('the A16 card was not found exactly once (%d)' % len(a16))
    h = h.replace(a16[0], A27_CARD, 1)
    h = sub1(h, '<h2>المواصفات جنب بعض</h2>', NOTE + '\n<h2>المواصفات جنب بعض</h2>', 'spec table heading')

    tstart = h.index('<div class="tw"><table class="cmp">')
    tend = h.index('</table></div>', tstart) + len('</table></div>')
    h = h[:tstart] + TABLE + h[tend:]

    h = sub1(h, '>سامسونج A16 على 2B</a>', '>سامسونج A16 على 2B (المتجر وقّف بيعه)</a>', 'A16 source')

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
        print('c57 rebuilt: A17 5G against A27 5G at the same price; A16 keeps its link')
    else:
        print('dry run: the page would be rewritten')
    return 0


if __name__ == '__main__':
    sys.exit(main())
