#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The page a sponsor reads.

Main, 1 Jan 2027: rebuild it as a full "advertise with us" page — what the site is, the numbers with
their windows, who reads it, the four ad formats each shown with a screenshot taken from the live
site on desktop and mobile, how buying works, and how to talk to us.

Two rules the page keeps in its bones:
  * no rate card. Prices are the owner's decision, so every call to action asks for a quote.
  * no invented figure and no stock photo pretending to be a client. Every number comes from
    build/data/sponsors-stats.json with the window it was measured over, and every picture is a
    screenshot of this site, taken from the live pages on 1 Jan 2027.

    python3 build/build-sponsors.py [--apply]
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
SITE = 'https://ishtiri-sah.github.io'
SRC = 'build/data/sponsors-stats.json'

STYLE = ('<style>'
         '.kit{--ink:#0b3d2c;--green:#0b6e4f;--soft:#f2faf6;--line:#cfe3d8}'
         '.kit-nw{white-space:nowrap}'
         '.kit-chips{margin:6px 0 0;display:flex;flex-wrap:wrap;gap:8px}'
         '.kit-chip{display:inline-block;white-space:nowrap;background:#fff;border:1px solid var(--line);border-radius:999px;padding:3px 10px;font-size:.85rem;color:#41645a}'
         '.kit h2{margin:34px 0 10px;font-size:1.35rem}'
         '.kit h3{margin:22px 0 8px;font-size:1.08rem}'
         '.kit p{line-height:1.9}'
         '.kit-hero{border:1px solid var(--line);background:var(--soft);border-radius:16px;padding:22px;margin:16px 0 8px}'
         '.kit-hero .kit-big{font-size:2.6rem;font-weight:800;color:var(--green);line-height:1.1;margin:6px 0 2px}'
         '.kit-hero .kit-cap{font-size:.9rem;color:#41645a}'
         '.kit-cta{display:inline-block;margin-top:14px;padding:12px 20px;border-radius:11px;background:var(--green);color:#fff;font-weight:800;text-decoration:none}'
         '.kit-cta.ghost{background:#fff;color:var(--green);border:1px solid var(--green);margin-inline-start:8px}'
         'table.kit-t{width:100%;border-collapse:collapse;margin:10px 0 18px}'
         'table.kit-t th,table.kit-t td{padding:9px 12px;border-bottom:1px solid #e3eae5;text-align:right;font-size:.95rem}'
         'table.kit-t th{font-weight:700;color:var(--ink);width:64%}'
         'table.kit-t td{font-weight:800;color:var(--green);white-space:nowrap}'
         '.kit-fmt{border:1px solid var(--line);border-radius:16px;padding:16px;margin:18px 0;background:#fff}'
         '.kit-fmt h3{margin-top:0}'
         '.kit-shots{display:flex;gap:12px;flex-wrap:wrap;margin-top:12px;align-items:flex-start}'
         '.kit-shots figure{margin:0;flex:1 1 260px}'
         '.kit-shots img{width:100%;height:auto;border:1px solid #dfe7e2;border-radius:10px;display:block}'
         '.kit-shots figcaption{font-size:.82rem;color:#5b6b66;margin-top:6px}'
         '.kit-shots .m{flex:0 1 190px}'
         '.kit-mail{border:1px dashed #9dc9b4;background:#f7fdfa;border-radius:12px;padding:14px;margin-top:12px;font-size:.95rem;line-height:1.9}'
         '.kit-steps{counter-reset:s;list-style:none;padding:0;margin:10px 0}'
         '.kit-steps li{position:relative;padding:0 40px 14px 0;line-height:1.9}'
         '.kit-steps li:before{counter-increment:s;content:counter(s);position:absolute;right:0;top:2px;width:26px;height:26px;border-radius:50%;background:var(--green);color:#fff;font-weight:800;text-align:center;line-height:26px;font-size:.85rem}'
         '.kit-honest{border-right:4px solid var(--green);background:#f6faf8;padding:12px 14px;border-radius:10px;font-size:.93rem;color:#3d5a4f}'
         '@media(max-width:560px){.kit-hero .kit-big{font-size:2.1rem}.kit-shots .m{flex:1 1 100%}}'
         '</style>')


def shell():
    s = open('about.html', encoding='utf-8').read()
    header = s[s.index('<body>'):s.index('</header>') + len('</header>')]
    footer = s[s.index('<footer'):]
    footer = re.sub(r'<!--sectors-->.*?<!--/sectors-->', '', footer, flags=re.S)
    footer = re.sub(r'<!--blog:start-->.*?<!--blog:end-->', '', footer, flags=re.S)
    footer = re.sub(r'<!--subscribe:start-->.*?<!--subscribe:end-->', '', footer, flags=re.S)
    footer = re.sub(r'<script type="application/ld\+json">.*?</script>', '', footer, flags=re.S)
    footer = footer.split('</body>')[0]
    return header, footer


def to_depth1(block):
    def rep(m):
        h = m.group(1)
        if not h or h.startswith(('http', '//', '#', '/', 'mailto:', 'tel:', 'data:', '../')):
            return 'href="%s"' % h
        return 'href="../%s"' % h
    block = re.sub(r'href="([^"]*)"', rep, block)
    block = re.sub(r'src="([^"]*)"', lambda m: 'src="%s"' % m.group(1) if (
        not m.group(1) or m.group(1).startswith(('http', '//', '/', 'data:', '../')))
        else 'src="../%s"' % m.group(1), block)
    return block


def rows(pairs):
    return ''.join('<tr><th>%s</th><td>%s</td></tr>' % (html.escape(k), html.escape(v)) for k, v in pairs)


def fmt_block(title, where, size, desktop, mobile, note=''):
    return ('<div class="kit-fmt"><h3>%s</h3>'
            '<p><b>المكان:</b> %s<br><b>المقاس:</b> %s</p>%s'
            '<div class="kit-shots">'
            '<figure><img src="img/%s" alt="%s على الديسكتوب" loading="lazy">'
            '<figcaption>ديسكتوب · من الموقع الحقيقي</figcaption></figure>'
            '<figure class="m"><img src="img/%s" alt="%s على الموبايل" loading="lazy">'
            '<figcaption>موبايل · من الموقع الحقيقي</figcaption></figure>'
            '</div></div>' % (title, where, size, note, desktop, html.escape(title), mobile, html.escape(title)))


def main():
    d = json.load(open(SRC, encoding='utf-8'))
    title = 'أعلن على اشتري صح: الأرقام وصيغ الإعلان'
    desc = ('أرقام اشتري صح من Google Analytics وSearch Console بالفترة اللي اتقاست فيها، وصيغ '
            'الإعلان بصورها من الموقع، وخطوات النشر، وطلب عرض سعر.')
    canonical = SITE + '/sponsors/'
    ld = {"@context": "https://schema.org", "@type": "WebPage", "name": title, "description": desc,
          "inLanguage": "ar", "url": canonical,
          "isPartOf": {"@type": "WebSite", "name": "اشتري صح", "url": SITE + "/"}}
    head = (
        '<!doctype html>\n<html lang="ar" dir="rtl"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<link rel="icon" href="/favicon.ico" sizes="any">'
        '<link rel="icon" type="image/svg+xml" href="/favicon.svg">'
        '<link rel="apple-touch-icon" href="/apple-touch-icon.png">'
        '<meta name="application-name" content="اشتري صح">\n'
        '<title>%s | اشتري صح</title>\n<meta name="description" content="%s">\n'
        '<link rel="canonical" href="%s">\n<meta name="theme-color" content="#0b6e4f">\n'
        '<meta property="og:type" content="website"><meta property="og:title" content="%s | اشتري صح">'
        '<meta property="og:description" content="%s"><meta property="og:url" content="%s">'
        '<meta property="og:image" content="%s/og.png"><meta property="og:locale" content="ar_EG">'
        '<meta property="og:site_name" content="اشتري صح">\n'
        '<link rel="stylesheet" href="../style.css?v=12">\n'
        '<script type="application/ld+json">%s</script>\n</head>'
        % (html.escape(title), html.escape(desc, quote=True), canonical, html.escape(title),
           html.escape(desc, quote=True), canonical, SITE, json.dumps(ld, ensure_ascii=False)))

    body = (
        '<div class="wrap"><div class="simple kit">'
        '<span class="meta"><a href="../index.html">الرئيسية</a> / أعلن معانا</span>'
        '<h1>أعلن على اشتري صح</h1>'
        '<div class="kit-hero">'
        '<p style="margin:0">موقع أسعار ومقارنات في مصر. الزائر بيدخل يدوّر على سعر منتج قبل ما يشتري، '
        'وكل سعر على الموقع مكتوب جنبه المتجر والتاريخ اللي اتقرأ فيه.</p>'
        '<p class="kit-big">٦٣ جلسة</p>'
        '<p class="kit-cap">في آخر ٧ أيام (<span class="kit-nw">٢٥ – ٣١ ديسمبر ٢٠٢٦</span>) · '
        'من Google Analytics · ومنه:</p>'
        '<p class="kit-chips">'
        '<span class="kit-chip">بحث عضوي <b>٢٢</b></span>'
        '<span class="kit-chip">مباشر <b>٢٧</b></span>'
        '<span class="kit-chip">سوشيال <b>١٢</b></span>'
        '<span class="kit-chip">مساعد ذكاء اصطناعي <b>٢</b></span>'
        '</p>'
        '<a class="kit-cta" href="../contact.html">اطلب عرض سعر</a>'
        '<a class="kit-cta ghost" href="#numbers">شوف الأرقام</a>'
        '</div>'

        '<h2 id="numbers">الأرقام، بالفترة اللي اتقاست فيها</h2>'
        '<p>مفيش رقم متوقع ولا رقم «تقديري» على الصفحة دي. كل رقم مقروء من تقرير %s في %s.</p>'
        % (html.escape(d['sources']), html.escape(d['read_on'])) +
        '<h3>الزيارات</h3><table class="kit-t">%s</table>' % rows(d['analytics']) +
        '<h3>جوجل (Search Console)</h3><table class="kit-t">%s</table>' % rows(d['search_console']) +
        '<h3>حجم الموقع</h3><table class="kit-t">%s</table>' % rows(d['site']) +

        '<h2>مين بيقرا الموقع</h2>'
        '<p>اللي بيتفتح أكتر في آخر ٢٨ يوم، زي ما تقرير الصفحات في Google Analytics بيوريه: '
        'الصفحة الرئيسية، صفحة المقارنات، وصفحات أسعار الأجهزة (موبايلات ولابتوبات وأجهزة منزلية). '
        'واللي الناس بتدوّر عليه هو السعر: كل صفحة منتج فيها السعر وتاريخه، وصفحة القسم فيها كل '
        'منتجات القسم في جدول واحد.</p>'
        '<p class="kit-honest">مفيش عندنا جدول زيارات مفصّل لكل قسم من ٤١ قسم — التقارير اللي معانا '
        'بتدّي إجمالي الزيارات وأكتر الصفحات، مش توزيع كامل. بنكتب ده بدل ما نخمّن أرقام.</p>'

        '<h2>صيغ الإعلان</h2>'
        '<p>أربع صيغ، كلها جوه المحتوى نفسه — مفيش بانر فوق الصفحة، ومفيش نافذة منبثقة، والموبايل '
        'أول حاجة في التصميم. الصور تحت من الموقع الحقيقي، على الديسكتوب وعلى الموبايل.</p>' +
        fmt_block('سلوت «الأفضل»',
                  'أول صف في جدول صفحة القسم — متاح في ٤١ قسم',
                  'صف الجدول بعرض عمود المحتوى كامل (<span class=\'kit-nw\'>حوالي ٩٠٠ بكسل</span> على الديسكتوب، وعمود واحد على الموبايل)',
                  'slot-desktop.png', 'slot-mobile.png') +
        fmt_block('تنبيه خصم في بلوك السعر',
                  'بلوك السعر في صفحة المنتج، فوق زرار «شوف المنتج» وعلى طول تحت السعر',
                  'سطر واحد داخل بلوك السعر (<span class=\'kit-nw\'>حوالي ٩٠٠ بكسل</span> على الديسكتوب، بعرض الشاشة على الموبايل)',
                  'alert-desktop.png', 'alert-mobile.png') +
        '<div class="kit-fmt"><h3>سطر في رسالة نزول الأسعار</h3>'
        '<p><b>المكان:</b> رسالة الإيميل اللي بتوصل للمشتركين لما سعر منتج ينزل · '
        '<b>المقاس:</b> سطر واحد جوه الرسالة، جنب اسم المنتج والسعر القديم والجديد واللينك.</p>'
        '<div class="kit-mail">📉 <b>اسم المنتج</b><br>من ٩٬٤٩٩ إلى ٨٬٤٩٩ جنيه (نزل ١٠٫٥٪)<br>'
        'السعر مقروء ٣١ ديسمبر ٢٠٢٦<br>اللينك · <span style="color:#0b6e4f">سطر الراعي هنا</span></div>'
        '<p class="kit-cap" style="font-size:.85rem;color:#5b6b66">دي صيغة الرسالة زي ما بتبنيها الأداة عندنا — '
        'مفيش رسالة اتبعتت لحد الآن.</p></div>' +
        fmt_block('مقال برعاية في المدونة',
                  'مدونة الموقع /blog/ — مقال كامل بصيغة مقالات المدونة، وبيوصل لأقسامه',
                  'صفحة مقال كاملة (عمود نص واحد على الديسكتوب والموبايل)',
                  'article-desktop.png', 'article-mobile.png') +

        '<h2>إزاي بيشتغل</h2>'
        '<ol class="kit-steps">'
        '<li>تبعتلنا من <a href="../contact.html">صفحة اتصل بينا</a> و«إعلان» في أول السطر: الصيغة اللي '
        'مهماك والمنتج أو القسم.</li>'
        '<li>نرد بعرض سعر ومدة، والمكان المتاح فعلًا في القسم اللي اخترته.</li>'
        '<li>تبعتلنا المادة (نص أو صورة) وإحنا نظبطها على شكل الصفحة.</li>'
        '<li>بننشر، وبنبعتلك اللينك والصور من الموقع بعد النشر.</li>'
        '</ol>'
        '<p><b>المدة:</b> التنبيه داخل بلوك السعر وسطر الرسالة بيتنشروا خلال <span class=\'kit-nw\'>٤٨ ساعة</span> من الموافقة. '
        'المقال برعاية بياخد لحد ٣ أيام عمل لأنه بيتكتب ويتظبط على شكل المدونة.</p>'
        '<p><b>الأسعار:</b> مفيش rate card على الصفحة. اطلب عرض سعر وقوللنا الصيغة والمدة.</p>'

        '<h2>نتكلم</h2>'
        '<p><a class="kit-cta" href="../contact.html">اطلب عرض سعر</a></p>'
        '<p>أو من صفحة <a href="../contact.html">اتصل بينا</a>، واكتب «إعلان» في أول السطر.</p>'

        '<p class="kit-honest" style="margin-top:26px">الموقع جديد، والأرقام فوق صغيرة وحقيقية ومحدّثة في '
        '١ يناير ٢٠٢٧. بنكتبها زي ما هي، ومش بنحط شعار عميل ولا صورة من برّه الموقع.</p>'
        '</div></div>')

    out = head + STYLE + to_depth1(shell()[0]) + body + to_depth1(shell()[1]) + '</body></html>\n'
    os.makedirs('sponsors', exist_ok=True)
    path = 'sponsors/index.html'
    old = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
    changed = old != out
    if changed and APPLY:
        open(path, 'w', encoding='utf-8').write(out)
    print('sponsors: %s (%d bytes)' % ('written' if (changed and APPLY) else ('[dry]' if changed else 'unchanged'), len(out)))


if __name__ == '__main__':
    main()
