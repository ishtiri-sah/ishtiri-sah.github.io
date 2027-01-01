#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The page a sponsor reads: real numbers, the ad shapes, and one way to talk.

Main, 1 Jan 2027: "صفحة media kit (/sponsors/): أرقام حقيقية بس من GA وSearch Console، شكل الإعلان
اللي بنبيعه، وسطر تواصل. ممنوع رقم متفاخم أو متوقع."

So every number on the page comes from build/data/sponsors-stats.json, which carries the window each
figure was measured over and the two sources it was read from. Nothing is projected, rounded up or
described as growing. A small honest number beats a page of invented ones.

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


STYLE = ('<style>.spon{width:100%;border-collapse:collapse;margin:12px 0 20px}'
         '.spon th,.spon td{padding:9px 12px;border-bottom:1px solid #e3eae5;text-align:right;font-size:.95rem}'
         '.spon th{font-weight:700;color:#0b3d2c;width:62%}.spon td{font-weight:800;color:#0b6e4f}</style>')


def rows(pairs):
    return ''.join('<tr><th>%s</th><td>%s</td></tr>' % (html.escape(k), html.escape(v)) for k, v in pairs)


def main():
    d = json.load(open(SRC, encoding='utf-8'))
    title = 'الإعلان على اشتري صح: الأرقام وشكل الإعلان'
    desc = ('أرقام اشتري صح زي ما هي من Google Analytics وSearch Console: الصفحات المفهرسة والزحف '
            'والجلسات، وشكل الإعلان اللي بنبيعه، وطريقة التواصل.')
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
        '<div class="wrap"><div class="simple">'
        '<span class="meta"><a href="../index.html">الرئيسية</a> / الإعلان</span>'
        '<h1>الإعلان على اشتري صح</h1>'
        '<p class="sub">الموقع بيعرض أسعار منتجات في مصر، وكل سعر مكتوب جنبه التاريخ اللي اتقرأ فيه. '
        'الصفحة دي بتقولك الموقع بيوصل لمين دلوقتي بالظبط، وشكل الإعلان اللي بنبيعه.</p>'
        '<div class="sec-h"><h2>الأرقام زي ما هي</h2></div>'
        '<p>كل رقم تحت مقروء من تقرير %s في %s. مفيش رقم متوقع ولا متفاخم، والموقع جديد فالأرقام صغيرة '
        'وإحنا كاتبينها زي ما هي.</p>' % (html.escape(d['sources']), html.escape(d['read_on'])) +
        STYLE +
        '<h3>حجم الموقع</h3><table class="spon">%s</table>' % rows(d['site']) +
        '<h3>جوجل (Search Console)</h3><table class="spon">%s</table>' % rows(d['search_console']) +
        '<h3>الزيارات (Google Analytics)</h3><table class="spon">%s</table>' % rows(d['analytics']) +
        '<div class="sec-h"><h2>شكل الإعلان اللي بنبيعه</h2></div>'
        '<ul>'
        '<li><b>سلوت «الأفضل»</b>: أول بطاقة في صفحة القسم، وعليها شارة «الأفضل». متاح في ٤١ قسم.</li>'
        '<li><b>تنبيه خصم</b>: سطر في بلوك السعر على صفحة المنتج، وجملة في رسالة نزول الأسعار.</li>'
        '</ul>'
        '<p>مفيش إعلان بيغطي الصفحة، ومفيش نوافذ منبثقة، والموبايل أول حاجة في التصميم.</p>'
        '<div class="sec-h"><h2>نتكلم</h2></div>'
        '<p>ابعتلنا من <a href="../contact.html">صفحة اتصل بينا</a> واكتب «إعلان» في أول السطر.</p>'
        '</div></div>')
    out = head + to_depth1(shell()[0]) + body + to_depth1(shell()[1]) + '</body></html>\n'
    os.makedirs('sponsors', exist_ok=True)
    path = 'sponsors/index.html'
    old = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
    changed = old != out
    if changed and APPLY:
        open(path, 'w', encoding='utf-8').write(out)
    print('sponsors: %s (%d bytes)' % ('written' if (changed and APPLY) else ('[dry]' if changed else 'unchanged'), len(out)))


if __name__ == '__main__':
    main()
