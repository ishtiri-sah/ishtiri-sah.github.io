# -*- coding: utf-8 -*-
"""Build the three Samsung-only comparison pages from the dated samsung.com/eg read."""

# FROZEN 2026-12-14: the published HTML is the source of truth. Running this builder
# rewrites live pages with a newer template (it drops the search script and the
# hub-depth/pstrip blocks), so it refuses to run unless ALLOW_REBUILD=1 is set on purpose.
import os as _os
if _os.environ.get('ALLOW_REBUILD') != '1':
    raise SystemExit('%s is frozen: the published HTML is the source. Set ALLOW_REBUILD=1 to rebuild on purpose.'
                     % _os.path.basename(__file__))
import json
import os as _os
ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

DATE_AR = '7 ديسمبر 2026'
PUBLISH_DATE = DATE_AR            # the day the page went up; builders may override it
META_SEP = '|'                     # separator in the byline; the older pages use '·'
TIME_AR = '9:26 مساءً'
READ = '7 ديسمبر 2026'
STORE = 'سامسونج مصر'

M = {
 'A17': dict(
    scr='6.7 بوصة AMOLED، FHD+', cam_s='50+5+2 ميجابكسل، سيلفي 13',
    name='سامسونج جالاكسي A17، 8/256', price='18,350', price_n=18350,
    url='https://www.samsung.com/eg/smartphones/galaxy-a/galaxy-a17-light-blue-256gb-sm-a175flbomea/',
    screen='6.7 بوصة Super AMOLED، FHD+ 1080×2340', hz='',
    battery='5000 مللي أمبير', video='مش معلن',
    cam='50 + 5 + 2 ميجابكسل، سيلفي 13 ميجابكسل', ois='نعم',
    cpu='ثماني النواة، 2.2 جيجاهرتز', ram='8', storage='256',
    weight='190', support='سبتمبر 2031', net='4G LTE',
    strip=['6.7 بوصة Super AMOLED، FHD+ 1080×2340',
           '5000 مللي أمبير',
           '50 + 5 + 2 ميجابكسل، سيلفي 13، بمثبت بصري',
           'ثماني النواة 2.2 جيجاهرتز، رام 8، تخزين 256، كارت ميموري، NFC، 190 جرام، دعم لحد سبتمبر 2031'],
 ),
 'A26 5G': dict(
    scr='6.7 بوصة AMOLED، 120 هرتز', cam_s='50+8+2 ميجابكسل، سيلفي 13',
    name='سامسونج جالاكسي A26 5G، 8/256', price='20,140', price_n=20140,
    url='https://www.samsung.com/eg/smartphones/galaxy-a/galaxy-a26-5g-white-256gb-sm-a266bzwjmea/',
    screen='6.7 بوصة Super AMOLED، FHD+ 1080×2340، 120 هرتز', hz='120 هرتز',
    battery='5000 مللي أمبير', video='17',
    cam='50 + 8 + 2 ميجابكسل، سيلفي 13 ميجابكسل', ois='نعم',
    cpu='ثماني النواة، 2.4 جيجاهرتز', ram='8', storage='256',
    weight='200', support='مارس 2031', net='5G Sub6',
    strip=['6.7 بوصة Super AMOLED، FHD+ 1080×2340، 120 هرتز',
           '5000 مللي أمبير، تشغيل فيديو لحد 17 ساعة',
           '50 + 8 + 2 ميجابكسل، سيلفي 13، بمثبت بصري',
           'ثماني النواة 2.4 جيجاهرتز، رام 8، تخزين 256، كارت ميموري، 5G، 200 جرام، دعم لحد مارس 2031'],
 ),
 'A37 5G': dict(
    scr='6.7 بوصة AMOLED، 120 هرتز', cam_s='50+8+5 ميجابكسل، سيلفي 12',
    name='سامسونج جالاكسي A37 5G، 12/256', price='35,815', price_n=35815,
    url='https://www.samsung.com/eg/smartphones/galaxy-a/galaxy-a37-5g-awesome-white-256gb-sm-a376bzwwmea/',
    screen='6.7 بوصة Super AMOLED، FHD+ 1080×2340، 120 هرتز', hz='120 هرتز',
    battery='5000 مللي أمبير', video='29',
    cam='50 + 8 + 5 ميجابكسل، سيلفي 12 ميجابكسل', ois='نعم',
    cpu='ثماني النواة، 2.75 جيجاهرتز', ram='12', storage='256',
    weight='196', support='مارس 2032', net='5G Sub6',
    strip=['6.7 بوصة Super AMOLED، FHD+ 1080×2340، 120 هرتز',
           '5000 مللي أمبير، تشغيل فيديو لحد 29 ساعة',
           '50 + 8 + 5 ميجابكسل، سيلفي 12، بمثبت بصري',
           'ثماني النواة 2.75 جيجاهرتز، رام 12، تخزين 256، NFC، 5G، 196 جرام، دعم لحد مارس 2032'],
 ),
 'S26 FE': dict(
    scr='6.7 بوصة AMOLED 2X، 120 هرتز', cam_s='50+12+8 ميجابكسل، سيلفي 12',
    name='سامسونج جالاكسي S26 FE، 8/256', price='45,950', price_n=45950,
    url='https://www.samsung.com/eg/smartphones/galaxy-s/galaxy-s26-fe-pistachio-256gb-sm-s741blggegy/',
    screen='6.7 بوصة Dynamic AMOLED 2X، FHD+ 1080×2340، 120 هرتز', hz='120 هرتز',
    battery='4900 مللي أمبير', video='29',
    cam='50 + 12 + 8 ميجابكسل، سيلفي 12 ميجابكسل', ois='نعم',
    cpu='عشاري النواة، 3.3 جيجاهرتز', ram='8', storage='256',
    weight='193', support='سبتمبر 2033', net='5G Sub6',
    strip=['6.7 بوصة Dynamic AMOLED 2X، FHD+ 1080×2340، 120 هرتز',
           '4900 مللي أمبير، تشغيل فيديو لحد 29 ساعة',
           '50 + 12 + 8 ميجابكسل، سيلفي 12، بمثبت بصري',
           'عشاري النواة 3.3 جيجاهرتز، رام 8، تخزين 256، NFC، 5G، 193 جرام، دعم لحد سبتمبر 2033'],
 ),
 'A57 5G': dict(
    scr='6.7 بوصة AMOLED+، 120 هرتز', cam_s='50+12+5 ميجابكسل، سيلفي 12',
    name='سامسونج جالاكسي A57 5G، 12/512', price='48,360', price_n=48360,
    url='https://www.samsung.com/eg/smartphones/galaxy-a/galaxy-a57-5g-awesome-icyblue-512gb-sm-a576blbwmea/',
    screen='6.7 بوصة Super AMOLED Plus، FHD+ 1080×2340، 120 هرتز', hz='120 هرتز',
    battery='5000 مللي أمبير', video='29',
    cam='50 + 12 + 5 ميجابكسل، سيلفي 12 ميجابكسل', ois='نعم',
    cpu='ثماني النواة، 2.9 جيجاهرتز', ram='12', storage='512',
    weight='179', support='مارس 2032', net='5G Sub6',
    strip=['6.7 بوصة Super AMOLED Plus، FHD+ 1080×2340، 120 هرتز',
           '5000 مللي أمبير، تشغيل فيديو لحد 29 ساعة',
           '50 + 12 + 5 ميجابكسل، سيلفي 12، بمثبت بصري',
           'ثماني النواة 2.9 جيجاهرتز، رام 12، تخزين 512، NFC، 5G، 179 جرام، دعم لحد مارس 2032'],
 ),
 'S25 FE': dict(
    scr='6.7 بوصة AMOLED 2X، 120 هرتز', cam_s='50+12+8 ميجابكسل، سيلفي 12',
    name='سامسونج جالاكسي S25 FE، 8/512', price='48,400', price_n=48400,
    url='https://www.samsung.com/eg/smartphones/galaxy-s/galaxy-s25-fe-white-512gb-sm-s731bzwwmea/',
    screen='6.7 بوصة Dynamic AMOLED 2X، FHD+ 1080×2340، 120 هرتز', hz='120 هرتز',
    battery='4900 مللي أمبير', video='28',
    cam='50 + 12 + 8 ميجابكسل، سيلفي 12 ميجابكسل', ois='نعم',
    cpu='عشاري النواة، 3.2 جيجاهرتز', ram='8', storage='512',
    weight='190', support='سبتمبر 2032', net='5G Sub6',
    strip=['6.7 بوصة Dynamic AMOLED 2X، FHD+ 1080×2340، 120 هرتز',
           '4900 مللي أمبير، تشغيل فيديو لحد 28 ساعة',
           '50 + 12 + 8 ميجابكسل، سيلفي 12، بمثبت بصري',
           'عشاري النواة 3.2 جيجاهرتز، رام 8، تخزين 512، NFC، 5G، 190 جرام، دعم لحد سبتمبر 2032'],
 ),
 'A17 5G': dict(
    scr='6.7 بوصة AMOLED، 90 هرتز', cam_s='50+5+2 ميجابكسل، سيلفي 13',
    name='سامسونج جالاكسي A17 5G، 8/256', price='23,850', price_n=23850,
    url='https://www.samsung.com/eg/smartphones/galaxy-a/galaxy-a17-5g-gray-256gb-sm-a176bzagmea/',
    screen='6.7 بوصة Super AMOLED، FHD+ 1080×2340، 90 هرتز', hz='90 هرتز',
    battery='5000 مللي أمبير', video='18',
    cam='50 + 5 + 2 ميجابكسل، سيلفي 13 ميجابكسل', ois='نعم',
    cpu='ثماني النواة، 2.4 جيجاهرتز', ram='8', storage='256',
    weight='192', support='أغسطس 2031', net='5G Sub6',
    strip=['6.7 بوصة Super AMOLED، FHD+ 1080×2340، 90 هرتز',
           '5000 مللي أمبير، تشغيل فيديو لحد 18 ساعة',
           '50 + 5 + 2 ميجابكسل، سيلفي 13، بمثبت بصري',
           'ثماني النواة 2.4 جيجاهرتز، رام 8، تخزين 256، كارت ميموري، 5G، 192 جرام، دعم لحد أغسطس 2031'],
 ),
 'A07': dict(
    name='سامسونج جالاكسي A07، 6/128', price='11,700', price_n=11700,
    url='https://www.samsung.com/eg/smartphones/galaxy-a/galaxy-a07-light-violet-128gb-sm-a075flvhegy/',
    screen='6.7 بوصة PLS LCD، HD+ 720×1600', hz='',
    scr='6.7 بوصة LCD، HD+', cam_s='50+2 ميجابكسل، سيلفي 8',
    battery='5000 مللي أمبير', video='مش معلن',
    cam='50 + 2 ميجابكسل، سيلفي 8 ميجابكسل', ois='لا',
    cpu='ثماني النواة، 2.2 جيجاهرتز', ram='6', storage='128',
    weight='184', support='أغسطس 2031', net='4G LTE',
    strip=['6.7 بوصة PLS LCD، HD+ 720×1600',
           '5000 مللي أمبير، شحن 25 واط مذكور على صفحة سامسونج',
           '50 + 2 ميجابكسل، سيلفي 8 ميجابكسل',
           'ثماني النواة 2.2 جيجاهرتز، رام 6، تخزين 128، كارت ميموري، IP54، 184 جرام، دعم لحد أغسطس 2031'],
 ),
 'A08': dict(
    name='سامسونج جالاكسي A08، 6/128', price='14,760', price_n=14760,
    url='https://www.samsung.com/eg/smartphones/galaxy-a/galaxy-a08-dark-blue-128gb-sm-a085fdbhegy/',
    screen='6.7 بوصة PLS LCD، HD+ 720×1600', hz='',
    scr='6.7 بوصة LCD، HD+', cam_s='50+2 ميجابكسل، سيلفي 8',
    battery='6000 مللي أمبير', video='مش معلن',
    cam='50 + 2 ميجابكسل، سيلفي 8 ميجابكسل', ois='لا',
    cpu='ثماني النواة، 2.2 جيجاهرتز', ram='6', storage='128',
    weight='197', support='سبتمبر 2032', net='4G LTE',
    strip=['6.7 بوصة PLS LCD، HD+ 720×1600',
           '6000 مللي أمبير، شحن 25 واط',
           '50 + 2 ميجابكسل، سيلفي 8 ميجابكسل',
           'ثماني النواة 2.2 جيجاهرتز، رام 6، تخزين 128، كارت ميموري، IP64، 197 جرام، دعم لحد سبتمبر 2032'],
 ),
 'A18': dict(
    name='سامسونج جالاكسي A18، 4/128', price='14,240', price_n=14240,
    url='https://www.samsung.com/eg/smartphones/galaxy-a/galaxy-a18-light-blue-128gb-sm-a185glbkegy/',
    screen='6.7 بوصة Super AMOLED، FHD+ 1080×2340', hz='',
    scr='6.7 بوصة AMOLED، FHD+', cam_s='50+5+2 ميجابكسل، سيلفي 13',
    battery='5000 مللي أمبير', video='مش معلن',
    cam='50 + 5 + 2 ميجابكسل، سيلفي 13 ميجابكسل', ois='لا',
    cpu='ثماني النواة، 2.2 جيجاهرتز', ram='4', storage='128',
    weight='196', support='أكتوبر 2032', net='4G LTE',
    strip=['6.7 بوصة Super AMOLED، FHD+ 1080×2340',
           '5000 مللي أمبير',
           '50 + 5 + 2 ميجابكسل، سيلفي 13 ميجابكسل',
           'ثماني النواة 2.2 جيجاهرتز، رام 4، تخزين 128، كارت ميموري، NFC، IP64، 196 جرام، دعم لحد أكتوبر 2032'],
 ),
}

COLUMNS = ['الموديل', 'السعر', 'الشبكة', 'الشاشة', 'المعالج', 'الكاميرا', 'البطارية', 'تشغيل الفيديو', 'المساحة', 'الوزن', 'الدعم']

NAV = ('<nav class="cats" aria-label="الأقسام"><a href="phones.html">موبايلات</a>'
       '<a href="cat-kitchen.html">أجهزة المطبخ</a><a href="cat-home.html">أجهزة منزلية</a>'
       '<a href="cat-accessories.html">إكسسوارات الموبايل</a><a href="cat-audio.html">سماعات</a>'
       '<a href="cat-computer.html">ملحقات الكمبيوتر والمكتب</a><a href="cat-watches.html">ساعات</a>'
       '<a href="cat-care.html">العناية الشخصية</a><a href="cat-storage.html">تخزين وملفات</a>'
       '<a href="comps.html">مقارنات</a><a href="about.html">عن الموقع</a></nav>')

HEADER = ('<header class="top"><div class="wrap bar"><a class="logo" href="index.html">'
          '<svg class="mark" viewBox="0 0 64 64" aria-hidden="true" focusable="false"><rect width="64" height="64" rx="14" fill="#0b6e4f"/>'
          '<path d="M22 25v-3a10 10 0 0 1 20 0v3" fill="none" stroke="#fff" stroke-width="4.5" stroke-linecap="round"/>'
          '<rect x="15" y="25" width="34" height="27" rx="6" fill="#fff"/>'
          '<path d="M23.5 38.5l6 6 12-13" fill="none" stroke="#f2a900" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/></svg>'
          '<span>اشتري <b>صح</b></span></a>\n'
          '<input type="checkbox" id="navtoggle" class="navtoggle" aria-label="فتح قائمة الأقسام">'
          '<label for="navtoggle" class="navbtn">الأقسام</label><span class="navcur">موبايلات</span>' + NAV + '</div></header>')

FOOTER = ('<footer class="f"><div class="wrap"><div class="row"><div><b>اشتري صح</b><br>'
          'أدلة شراء ومقارنات بالعامية المصرية. بنقولك إيه اللي يفرق قبل ما تدفع.</div>\n'
          '<div><a href="index.html">الرئيسية</a> | <a href="comps.html">مقارنات</a> | '
          '<a href="methodology.html">منهجية التقييم</a> | <a href="corrections.html">سياسة التصحيح</a> | '
          '<a href="about.html">عن الموقع</a> | <a href="privacy.html">سياسة الخصوصية</a> | '
          '<a href="credits.html">حقوق الصور</a> | <a href="sitemap.xml">خريطة الموقع</a> | '
          '<a href="https://www.tiktok.com/@ishtiri_sah" target="_blank" rel="noopener">تابعنا على تيك توك @ishtiri_sah</a> | <a href="https://www.facebook.com/people/%D8%A7%D8%B4%D8%AA%D8%B1%D9%8A-%D8%B5%D8%AD/61596985396547/" target="_blank" rel="noopener">تابعنا على فيسبوك</a></div></div>\n'
          '<div class="disc">As an Amazon Associate I earn from qualifying purchases.<br>'
          '<span class="disc-ar">كشريك في برنامج أمازون، بنكسب عمولة من المشتريات اللي بتتم عن طريق روابطنا، من غير أي زيادة في السعر اللي بتدفعه.</span></div></div></footer>\n'
          "<!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' "
          "data-cf-beacon='{\"token\": \"8bd133e558bd4313b5101703e476083c\"}'></script><!-- End Cloudflare Web Analytics -->"
          '<script>(function(){var t=document.getElementById("navtoggle");if(!t)return;'
          'document.addEventListener("click",function(e){if(!t.checked)return;if(!e.target.closest(".bar")){t.checked=false;}},true);'
          'window.addEventListener("pageshow",function(){t.checked=false;});})();</script>\n</body></html>')

NEXTSTEP_CSS = ('<style>.nextstep{margin:28px 0 8px;padding:18px;border:1px solid var(--line);border-radius:14px;background:#fff}'
                '.nextstep h2{font-size:1.05rem;margin:0 0 6px}.nextstep p{margin:0 0 10px;color:var(--mut);font-size:.92rem;line-height:1.8}'
                '.nextstep .nsl{display:flex;gap:10px;flex-wrap:wrap}.nextstep .nsl a{display:block;padding:9px 14px;'
                'border:1px solid #b9dfcb;background:#e7f5ee;color:#0b6e4f;border-radius:10px;font-weight:700;text-decoration:none;font-size:.9rem}'
                '.nextstep .nsa{margin:10px 0 0;font-size:.86rem}'
                'table.cmp thead th{white-space:normal}</style>')


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def head(title, desc, slug, h1, jsonld_title):
    return f'''<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="https://ishtiri-sah.github.io/{slug}">
<link rel="icon" href="favicon.ico" sizes="any">
<link rel="icon" type="image/svg+xml" href="favicon.svg">
<link rel="icon" type="image/png" sizes="32x32" href="favicon-32.png">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<meta name="theme-color" content="#0b6e4f">
<meta property="og:type" content="article"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="https://ishtiri-sah.github.io/{slug}"><meta property="og:image" content="https://ishtiri-sah.github.io/og-c16.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="اشتري صح: مراجعات ومقارنات المنتجات في مصر"><meta property="og:locale" content="ar_EG"><meta property="og:site_name" content="اشتري صح">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{title}"><meta name="twitter:description" content="{desc}"><meta name="twitter:image" content="https://ishtiri-sah.github.io/og-c16.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="style.css?v=12">
<script type="application/ld+json">{{"@context": "https://schema.org", "@type": "Article", "headline": "{jsonld_title}", "description": "{desc}", "inLanguage": "ar", "datePublished": "2026-12-07", "dateModified": "2026-12-07", "mainEntityOfPage": {{"@type": "WebPage", "@id": "https://ishtiri-sah.github.io/{slug}"}}, "image": ["https://ishtiri-sah.github.io/og-c16.png"], "author": {{"@type": "Person", "name": "محمود صلاح"}}, "publisher": {{"@type": "Organization", "name": "اشتري صح", "logo": {{"@type": "ImageObject", "url": "https://ishtiri-sah.github.io/img/brand-mark.png"}}}}}}</script>
<script type="application/ld+json">{{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{{"@type": "ListItem", "position": 1, "name": "الرئيسية", "item": "https://ishtiri-sah.github.io/"}}, {{"@type": "ListItem", "position": 2, "name": "مقارنات", "item": "https://ishtiri-sah.github.io/comps.html"}}, {{"@type": "ListItem", "position": 3, "name": "{jsonld_title}", "item": "https://ishtiri-sah.github.io/{slug}"}}]}}</script>
<script async src="https://www.googletagmanager.com/gtag/js?id=G-M606MSYYZJ"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','G-M606MSYYZJ');</script>
{NEXTSTEP_CSS}</head><body>
{HEADER}
'''


def spec_card(keys, note):
    lis = ''.join(f'<li><b>{M[k]["name"]}</b><span>{M[k]["price"]} جنيه ({STORE}، {DATE_AR})</span></li>' for k in keys)
    return (f'<div class="speccard"><div class="sc-top"><span class="sc-lab">مقارنة</span></div><ul>{lis}</ul>'
            f'<p class="sc-note">{note}</p></div>')


def verdict(items):
    return ('<div class="verdict"><h2>الخلاصة السريعة</h2><ul>'
            + ''.join(f'<li>{x}</li>' for x in items) + '</ul></div>')


def model_section(k, tierline, pros, cons, yes, no, marks, srcnote):
    d = M[k]
    strip = ''.join(f'<div><b>{lab}</b>{val}</div>' for lab, val in
                    zip(['الشاشة', 'البطارية', 'الكاميرا', 'حاجات تانية'], d['strip']))
    mk = ''.join(f'<div class="mrow"><span>{dim}</span><span class="mk {"na" if cls == "—" else cls}">{lab}</span></div>'
                 for dim, cls, lab in marks)
    return f'''<section class="model">
<div class="model-h"><div class="tile s">Samsung</div><div><h3>{d['name']}</h3><p class="tierline">{tierline}</p></div></div>
<div class="specstrip">
{strip}
</div>
<div class="pc">
<div class="pros"><h4>مميزات</h4><ul>{''.join(f'<li>{x}</li>' for x in pros)}</ul></div>
<div class="cons"><h4>عيوب</h4><ul>{''.join(f'<li>{x}</li>' for x in cons)}</ul></div>
</div>
<div class="fit">
<div class="yes"><b>يناسبك لو:</b> {yes}</div>
<div class="no"><b>مش مناسب لو:</b> {no}</div>
</div>
<div class="marks">{mk}</div>
<p class="scorenote">العلامة نسبية بين الموديلات اللي في المقارنة دي، من الأرقام اللي سامسونج نشرتها على صفحة كل موديل. والشرطة (—) معناها إن الشركة مش ناشرة الرقم.</p>
<p class="srcnote">{srcnote}</p>
</section>
'''


def table(keys):
    """Transposed: one row per dimension, one column per model, so it fits the column width."""
    head_row = '<th>البند</th>' + ''.join(f'<th>{M[k]["name"]}</th>' for k in keys)
    rows = ''
    for dim in COLUMNS[1:]:
        cells = []
        for k in keys:
            d = M[k]
            v = {'السعر': f"{d['price']} جنيه", 'الشبكة': d['net'], 'الشاشة': d['scr'],
                 'المعالج': d['cpu'], 'الكاميرا': d['cam_s'], 'البطارية': d['battery'],
                 'تشغيل الفيديو': video_cell(k), 'المساحة': f"{d['ram']}/{d['storage']} جيجا",
                 'الوزن': f"{d['weight']} جرام", 'الدعم': d['support']}[dim]
            cells.append(f'<td data-label="{d["name"]}">{v}</td>')
        rows += f'<tr><td data-label="البند">{dim}</td>' + ''.join(cells) + '</tr>\n'
    return (f'<h2>المقارنة الكاملة بالأرقام</h2>\n<div class="tw"><table class="cmp"><thead><tr>{head_row}</tr></thead><tbody>\n'
            f'{rows}</tbody></table></div>\n')


def video_cell(k):
    v = M[k]['video']
    return 'مش معلن' if v == 'مش معلن' else f'{v} ساعة'


def aff_block(keys):
    lines = []
    for k in keys:
        q = M[k]['name'].replace('سامسونج جالاكسي ', '').replace('، ', ' ')
        from urllib.parse import quote
        href = 'https://www.amazon.eg/s?k=' + quote(q) + '&tag=ishtirisah-21'
        lines.append(f'<a href="{href}" target="_blank" rel="sponsored nofollow noopener">{M[k]["name"]} (نتيجة البحث على أمازون مصر)</a>')
    return '<div class="aff"><b>الموبايلات دي على أمازون مصر:</b><br>\n' + '<br>\n'.join(lines) + '\n</div>'


def nextstep(links, note):
    return ('<div class="nextstep"><h2>الخطوة اللي بعد كده</h2><p>مقارنات تانية في نفس المدى:</p><div class="nsl">'
            + ''.join(f'<a href="{h}">{t}</a>' for h, t in links)
            + f'</div><p class="nsa">وفي كمان: {note}.</p></div>')


def sources(keys):
    names = '، و'.join(M[k]['name'] for k in keys)
    return (f'<p class="srcnote">المصادر: صفحة كل موديل على موقع سامسونج مصر ({names})، مقروءة في {READ}، '
            f'والأسعار من صفحات متجر سامسونج مصر مقروءة في نفس اليوم الساعة {TIME_AR} بتوقيت القاهرة. '
            'مفيش أرقام من تجربة استخدام، ومفيش سعر من غير تاريخ.</p>')


def build(page):
    keys = page['models']
    body = [head(page['title'], page['desc'], page['slug'], page['h1'], page['jsonld'])]
    body.append('<div class="wrap"><div class="pagegrid"><article class="post">')
    body.append('<span class="meta"><a href="index.html">الرئيسية</a> / <a href="comps.html">مقارنات</a></span>')
    body.append(f'<h1>{page["h1"]}</h1>')
    body.append(f'<p class="sub">{page["sub"]}</p>')
    body.append(f'<div class="meta">بقلم محمود صلاح {META_SEP} نُشر {PUBLISH_DATE} {META_SEP} آخر تحديث {DATE_AR}</div>')
    body.append(spec_card(keys, page['scnote']))
    body.append(verdict(page['verdict']))
    body.append(''.join(f'<p>{p}</p>' for p in page['intro']))
    for sec in page['sections']:
        body.append(model_section(**sec))
    body.append(table(keys))
    body.append(f'<h2>مين يناسبه إيه</h2>\n' + ''.join(f'<p>{p}</p>' for p in page['who']))
    body.append(f'<h2>الأسعار</h2>\n<p>{page["prices"]}</p>')
    body.append('<h2>العلامات دي إيه؟</h2>\n<div class="notebox">مش درجات من عشر. العلامة نسبية جوّه الصفحة دي بس، '
                'يعني «الأقوى» هنا أقوى من التانيين اللي في الصفحة، ومش معناها الأقوى في مصر. '
                'ولو رقم مش منشور من الشركة بنقول إنه غير معلن، وبنحطش رقم من عندنا.</div>')
    body.append(aff_block(keys))
    body.append(sources(keys))
    body.append(nextstep(page['links'], page['nsnote']))
    body.append('</article></div></div>')
    body.append(FOOTER)
    return '\n'.join(body)


PAGES = []

# ---------------- c23 ----------------
PAGES.append(dict(
    slug='c23.html',
    title='سامسونج فئة A: A17 ولا A26 5G ولا A37 5G | اشتري صح',
    jsonld='سامسونج فئة A: A17 ولا A26 5G ولا A37 5G',
    desc=('تلات موبايلات سامسونج فئة A بأسعار سامسونج مصر المقروءة في 7 ديسمبر 2026: '
          'A17 بـ18,350 جنيه، وA26 5G بـ20,140، وA37 5G بـ35,815، والفرق في المعالج والكاميرا والمساحة.'),
    h1='سامسونج فئة A: A17 ولا A26 5G ولا A37 5G',
    sub='من 18,350 لـ35,815 جنيه، والأرقام كلها من صفحة سامسونج مصر',
    models=['A17', 'A26 5G', 'A37 5G'],
    scnote='المواصفات والأسعار من صفحات سامسونج مصر، مقروءة 7 ديسمبر 2026. شوف صفحة المنتج يوم الشراء.',
    verdict=[
        '<b>لو عايز أقل سعر:</b> A17 بـ18,350 جنيه، وبيعطيك نفس الشاشة ونفس الكاميرا الرئيسية ونفس المساحة اللي في A26 5G.',
        '<b>لو محتاج 5G وشاشة 120 هرتز:</b> A26 5G بـ20,140 جنيه، والفرق عن A17 1,790 جنيه بس.',
        '<b>لو عايز أقوى معالج وأطول دعم:</b> A37 5G بـ35,815 جنيه، بس أغلى من A26 5G بـ15,675 جنيه.',
    ],
    intro=[
        'التلات موبايلات دول كلهم من فئة A عند سامسونج، وكلهم شاشة 6.7 بوصة AMOLED بدقة FHD+ وذاكرة 256 جيجا، '
        'والفرق الحقيقي بينهم في المعالج والكاميرا والرام وسنين الدعم. الأسعار من صفحة سامسونج مصر نفسها، '
        f'مقروءة في {DATE_AR} الساعة {TIME_AR} بتوقيت القاهرة، ودي الأسعار اللي أقدر أقراها بتاريخ مكتوب النهاردة.',
        'وفي حاجة لازم تتقال بصراحة: الصفحة دي فيها تلات موبايلات سامسونج بس، مش كل اللي في السوق في المدى ده. '
        'السبب إن الأسعار اللي عندي بتاريخ مكتوب هي أسعار سامسونج مصر، والباقي هيتضاف لما يتقرأ بنفس الطريقة. '
        'ومعدل تحديث شاشة A17 مش مذكور على صفحته، فمش هتلاقي له رقم هنا، والشرطة معناها إن الشركة مش ناشرة الرقم.',
    ],
    sections=[
        dict(k='A17', tierline=f'السعر: 18,350 جنيه ({STORE}، {DATE_AR})',
             pros=['8 جيجا رام و256 جيجا تخزين، نفس اللي في A26 5G',
                   'الكاميرا الرئيسية بمثبت بصري، وده اللي بيفرق في الفيديو',
                   'NFC موجود، يعني دفع بالموبايل',
                   'أرخص واحد في التلاتة بـ18,350 جنيه',
                   'الدعم الأمني مكتوب لحد 30 سبتمبر 2031'],
             cons=['من غير 5G',
                   'معالجه 2.2 جيجاهرتز، أبطأ من A26 5G وA37 5G',
                   'معدل تحديث الشاشة مش مذكور على صفحة سامسونج',
                   'الكاميرا الألترا وايد 5 ميجابكسل بس'],
             yes='مكالمات وواتساب وسوشيال وتصوير عادي، ومش محتاج 5G ولا شاشة 120 هرتز.',
             no='بتلعب ألعاب تقيلة، أو محتاج 5G، أو بتصور فيديو كتير بالكاميرا الواسعة.',
             marks=[('السعر', 'best', 'الأقوى'), ('المعالج', 'worst', 'الأضعف'), ('الكاميرا', 'worst', 'الأضعف'),
                    ('المساحة', 'worst', 'الأضعف'), ('الوزن', 'best', 'الأقوى'),
                    ('الدعم', 'mid', 'بين الاتنين'), ('تشغيل الفيديو', '—', '—')],
             srcnote='المصدر: صفحة جالاكسي A17 على سامسونج مصر، مقروءة 7 ديسمبر 2026.'),
        dict(k='A26 5G', tierline=f'السعر: 20,140 جنيه ({STORE}، {DATE_AR})',
             pros=['5G، وده اللي A17 مش فيه',
                   'شاشة 120 هرتز، أعلى من أي رقم منشور لـA17',
                   'كاميرا 50 + 8 + 2، الألترا وايد 8 ميجابكسل أحسن من 5',
                   '8 جيجا رام و256 جيجا، زي A17',
                   'الفرق عن A17 1,790 جنيه بس'],
             cons=['معالجه 2.4 جيجاهرتز، أقل من 2.75 في A37 5G',
                   'الدعم الأمني لحد مارس 2031، أقصر واحد في التلاتة',
                   'أتقل واحد فيهم، 200 جرام',
                   'تشغيل فيديو 17 ساعة، أقل رقم منشور في الصفحة'],
             yes='عايز 5G وشاشة 120 هرتز بأقل فرق سعر عن A17.',
             no='بتلعب ألعاب تقيلة أو عايز أطول فترة دعم، فالأفضل تدفع زيادة على A37 5G.',
             marks=[('السعر', 'mid', 'بين الاتنين'), ('المعالج', 'mid', 'بين الاتنين'), ('الكاميرا', 'mid', 'بين الاتنين'),
                    ('المساحة', 'worst', 'الأضعف'), ('الوزن', 'worst', 'الأضعف'),
                    ('الدعم', 'worst', 'الأضعف'), ('تشغيل الفيديو', 'worst', 'الأضعف')],
             srcnote='المصدر: صفحة جالاكسي A26 5G على سامسونج مصر، مقروءة 7 ديسمبر 2026.'),
        dict(k='A37 5G', tierline=f'السعر: 35,815 جنيه ({STORE}، {DATE_AR})',
             pros=['معالج 2.75 جيجاهرتز، أسرع واحد في التلاتة',
                   '12 جيجا رام، أكتر من 8 في الاتنين التانيين',
                   'كاميرا 50 + 8 + 5، أقوى ألترا وايد فيهم',
                   'تشغيل فيديو لحد 29 ساعة، أطول رقم منشور',
                   'الدعم الأمني لحد مارس 2032، أطول واحد'],
             cons=['أغلى من A26 5G بـ15,675 جنيه',
                   'السيلفي 12 ميجابكسل، أقل من 13 في A17 وA26 5G',
                   'أغلى من A17 بـ17,465 جنيه، يعني الضعف تقريبا'],
             yes='بتستخدم الموبايل في شغل تقيل وألعاب، وعايز أطول دعم وأحسن كاميرا، وميزانيتك تعدي الـ35 ألف.',
             no='ميزانيتك حوالي 20 ألف، لأن الفرق كبير ومش هتحس بيه في الاستخدام العادي.',
             marks=[('السعر', 'worst', 'الأضعف'), ('المعالج', 'best', 'الأقوى'), ('الكاميرا', 'best', 'الأقوى'),
                    ('المساحة', 'best', 'الأقوى'), ('الوزن', 'mid', 'بين الاتنين'),
                    ('الدعم', 'best', 'الأقوى'), ('تشغيل الفيديو', 'best', 'الأقوى')],
             srcnote='المصدر: صفحة جالاكسي A37 5G على سامسونج مصر، مقروءة 7 ديسمبر 2026.'),
    ],
    who=[
        'لو ميزانيتك حوالي 18 ألف ومش محتاج 5G، A17 هو اللي بياخد أقل سعر وبيعطيك نفس الشاشة ونفس المساحة. '
        'ولو محتاج 5G وشاشة 120 هرتز، الفرق 1,790 جنيه بس لـA26 5G، وده أرخص فرق في التلاتة.',
        'A37 5G مش نسخة أحسن من A26 5G بشوية، هو أغلى بـ15,675 جنيه. اللي بيدفعه الفرق ده بياخده في المعالج '
        'والرام والكاميرا الألترا وايد وسنتين دعم زيادة. لو استخدامك عادي، الفرق ده مش هيبان معاك.',
    ],
    prices=('التلات أسعار من سامسونج مصر، مش من متجر وسيط، ومقروءين في 7 ديسمبر 2026 الساعة 9:26 مساءً بتوقيت القاهرة. '
            'سعر سامسونج الرسمي ممكن يكون أعلى من سعر التاجر على أمازون أو غيره، وده مش غلط في حد منهم: '
            'الاتنين سعرين حقيقيين في نفس اليوم، والفرق إن سعر سامسونج ثابت ومصدره الشركة. '
            'ولو لقيت الموبايل أرخص في متجر تاني، اتأكد إنه نفس النسخة بنفس المساحة، لأن نفس الموديل بيتباع بأكتر من نسخة.'),
    links=[('c25.html', 'A17 ولا A17 5G'), ('c22.html', 'سامسونج A07s ولا A07'), ('c16.html', 'من 10 لـ15 ألف'), ('phones.html', 'كل الموبايلات')],
    nsnote='<a href="comps.html">كل المقارنات</a>',
))

# ---------------- c24 ----------------
PAGES.append(dict(
    slug='c24.html',
    title='A57 5G ولا S26 FE ولا S25 FE: سامسونج بـ48 ألف | اشتري صح',
    jsonld='سامسونج بـ48 ألف: A57 5G ولا S26 FE ولا S25 FE',
    desc=('تلات موبايلات سامسونج من 45,950 لـ48,400 جنيه بأسعار سامسونج مصر المقروءة في 7 ديسمبر 2026: '
          'S26 FE وA57 5G وS25 FE، والفرق في المعالج والمساحة والوزن وسنين الدعم.'),
    h1='سامسونج بـ48 ألف: A57 5G ولا S26 FE ولا S25 FE',
    sub='تلات موبايلات في نفس المدى السعري، والفرق بينهم في المعالج والمساحة والوزن',
    models=['S26 FE', 'A57 5G', 'S25 FE'],
    scnote='المواصفات والأسعار من صفحات سامسونج مصر، مقروءة 7 ديسمبر 2026. شوف صفحة المنتج يوم الشراء.',
    verdict=[
        '<b>لو عايز أحدث معالج وأطول دعم:</b> S26 FE بـ45,950 جنيه، وأرخص واحد في التلاتة كمان.',
        '<b>لو المساحة أهم حاجة:</b> A57 5G بـ12/512 جيجا وبـ48,360 جنيه، وأخف واحد فيهم 179 جرام.',
        '<b>S25 FE بـ48,400 جنيه:</b> مساحته 512 زي A57 5G، بس معالجه أقدم من S26 FE ودعمه أقصر. أغلى من A57 بـ40 جنيه بس.',
    ],
    intro=[
        'التلات موبايلات دول في نفس المدى السعري تقريبا: من 45,950 لـ48,400 جنيه. واحد فيهم FE جديد، '
        'وواحد FE من السنة اللي فاتت، وواحد من فئة A بمساحة أكبر. الأرقام كلها من صفحة سامسونج مصر، '
        f'مقروءة في {DATE_AR} الساعة {TIME_AR} بتوقيت القاهرة.',
        'الكاميرا مش هي اللي بتفرق هنا: التلاتة بكاميرا 50 + 12 + 8 ميجابكسل وسيلفي 12 ميجابكسل. '
        'الفرق في المعالج والمساحة والوزن وسنين الدعم، ودي الحاجات اللي هتحس بيها بعد سنة من الاستخدام أكتر من رقم الكاميرا. '
        'وفي حاجة لازم تتقال: الصفحة دي فيها تلات موبايلات سامسونج بس، والباقي في المدى ده هيتضاف لما يتقرأ بنفس الطريقة.',
    ],
    sections=[
        dict(k='S26 FE', tierline=f'السعر: 45,950 جنيه ({STORE}، {DATE_AR})',
             pros=['أرخص واحد في التلاتة بـ45,950 جنيه',
                   'معالج عشاري النواة بسرعة 3.3 جيجاهرتز، أعلى رقم فيهم',
                   'الدعم الأمني لحد سبتمبر 2033، أطول واحد بسنة كاملة',
                   'تشغيل فيديو لحد 29 ساعة، أعلى رقم مع A57 5G',
                   'شاشة Dynamic AMOLED 2X بمعدل 120 هرتز'],
             cons=['8/256 جيجا، أقل مساحة في التلاتة',
                   'أتقل واحد فيهم، 193 جرام',
                   'بطاريته 4900 مللي، أقل من 5000 في A57 5G'],
             yes='عايز أحدث معالج وأطول فترة دعم بأقل سعر في المدى ده، ومش محتاج 512 جيجا.',
             no='بتخزن فيديوهات وملفات كتير، أو عايز أخف موبايل، فـA57 5G أنسب.',
             marks=[('السعر', 'best', 'الأقوى'), ('المعالج', 'best', 'الأقوى'),
                    ('المساحة', 'worst', 'الأضعف'), ('الوزن', 'worst', 'الأضعف'),
                    ('الدعم', 'best', 'الأقوى'), ('تشغيل الفيديو', 'best', 'الأقوى')],
             srcnote='المصدر: صفحة جالاكسي S26 FE على سامسونج مصر، مقروءة 7 ديسمبر 2026.'),
        dict(k='A57 5G', tierline=f'السعر: 48,360 جنيه ({STORE}، {DATE_AR})',
             pros=['12 جيجا رام و512 جيجا تخزين، أكتر مساحة فيهم',
                   'أخف واحد في التلاتة، 179 جرام',
                   'بطارية 5000 مللي، أعلى من 4900 في الاتنين التانيين',
                   'تشغيل فيديو لحد 29 ساعة',
                   'أرخص من S25 FE بـ40 جنيه'],
             cons=['معالجه 2.9 جيجاهرتز، أقل من 3.3 في S26 FE',
                   'الدعم لحد مارس 2032، أقصر واحد في التلاتة',
                   'كاميرته الألترا وايد 5 ميجابكسل، أقل من 8 في الاتنين التانيين'],
             yes='بتخزن كتير، أو عايز أخف موبايل، أو محتاج بطارية 5000 مللي، والفرق في المعالج مش هيبان معاك.',
             no='بتلعب ألعاب تقيلة أو عايز أطول دعم، فـS26 FE أرخص وأحدث.',
             marks=[('السعر', 'mid', 'بين الاتنين'), ('المعالج', 'worst', 'الأضعف'),
                    ('المساحة', 'best', 'الأقوى'), ('الوزن', 'best', 'الأقوى'),
                    ('الدعم', 'worst', 'الأضعف'), ('تشغيل الفيديو', 'best', 'الأقوى')],
             srcnote='المصدر: صفحة جالاكسي A57 5G على سامسونج مصر، مقروءة 7 ديسمبر 2026.'),
        dict(k='S25 FE', tierline=f'السعر: 48,400 جنيه ({STORE}، {DATE_AR})',
             pros=['512 جيجا تخزين، زي A57 5G',
                   'معالج عشاري بسرعة 3.2 جيجاهرتز، أعلى من A57 5G',
                   'شاشة Dynamic AMOLED 2X بمعدل 120 هرتز',
                   'أخف من S26 FE بـ3 جرام'],
             cons=['أغلى واحد في التلاتة بـ48,400 جنيه',
                   'معالجه أقدم من S26 FE، والفرق 100 ميجاهرتز بس',
                   'تشغيل فيديو 28 ساعة، أقل ساعة من الاتنين التانيين',
                   'الدعم لحد سبتمبر 2032، أقصر من S26 FE بسنة'],
             yes='عايز 512 جيجا وشاشة Dynamic AMOLED 2X، ومش مستعجل على أحدث معالج.',
             no='عايز أطول دعم بأقل سعر، فـS26 FE هو الاختيار المنطقي.',
             marks=[('السعر', 'worst', 'الأضعف'), ('المعالج', 'mid', 'بين الاتنين'),
                    ('المساحة', 'mid', 'بين الاتنين'), ('الوزن', 'mid', 'بين الاتنين'),
                    ('الدعم', 'mid', 'بين الاتنين'), ('تشغيل الفيديو', 'worst', 'الأضعف')],
             srcnote='المصدر: صفحة جالاكسي S25 FE على سامسونج مصر، مقروءة 7 ديسمبر 2026.'),
    ],
    who=[
        'الاختيار هنا مش بين موبايل أحسن وموبايل أوحش، هو اختيار بين أولويات. S26 FE بياخد المعالج والدعم والسعر، '
        'وA57 5G بياخد المساحة والوزن والبطارية، وS25 FE بينهم في كل حاجة.',
        'لو هتستخدم الموبايل 4 أو 5 سنين، الدعم في S26 FE لحد سبتمبر 2033 هو أطول واحدة، وده اللي بيفرق في الآخر. '
        'ولو بتخزن فيديوهات وصور كتير، 512 جيجا في A57 5G وS25 FE بتوفر عليك كارت ميموري أو ترقية.',
    ],
    prices=('التلات أسعار من سامسونج مصر، مقروءين في 7 ديسمبر 2026 الساعة 9:26 مساءً بتوقيت القاهرة. '
            'الفرق بين أرخص واحد وأغلى واحد فيهم 2,450 جنيه بس، فالسعر مش هو اللي بيحسم الاختيار هنا. '
            'ولو لقيت واحد منهم أرخص في متجر تاني، اتأكد إنه نفس النسخة بنفس المساحة، لأن النسخ بتختلف في السعر أكتر من الموديل نفسه.'),
    links=[('c23.html', 'سامسونج فئة A من 18 لـ36 ألف'), ('c20.html', 'من 25 لـ35 ألف'), ('c22.html', 'سامسونج A07s ولا A07'), ('phones.html', 'كل الموبايلات')],
    nsnote='<a href="comps.html">كل المقارنات</a>',
))

# ---------------- c25 ----------------
PAGES.append(dict(
    slug='c25.html',
    title='سامسونج A17 ولا A17 5G: تستاهل 5,500 جنيه زيادة؟ | اشتري صح',
    jsonld='سامسونج A17 ولا A17 5G: الفرق وأيهما يستاهل',
    desc=('A17 بـ18,350 جنيه وA17 5G بـ23,850 جنيه، بأسعار سامسونج مصر المقروءة في 7 ديسمبر 2026: '
          'الفرق 5,500 جنيه، والفرق الحقيقي في الشبكة ومعدل تحديث الشاشة وساعات الفيديو.'),
    h1='سامسونج A17 ولا A17 5G: تستاهل 5,500 جنيه زيادة؟',
    sub='نفس الشاشة ونفس الكاميرا ونفس المساحة، والفرق في الشبكة',
    models=['A17', 'A17 5G'],
    scnote='المواصفات والأسعار من صفحات سامسونج مصر، مقروءة 7 ديسمبر 2026. شوف صفحة المنتج يوم الشراء.',
    verdict=[
        '<b>لو مش محتاج 5G:</b> A17 بـ18,350 جنيه، وبتوفر 5,500 جنيه على نفس الشاشة والكاميرا والمساحة.',
        '<b>لو عايز 5G:</b> A17 5G بـ23,850 جنيه، وصفحته بتقول 90 هرتز و18 ساعة فيديو، وهما الرقمين اللي مش منشورين على صفحة A17.',
        '<b>اللي مشترك بينهم:</b> شاشة 6.7 بوصة AMOLED بدقة FHD+، كاميرا 50 + 5 + 2 بمثبت بصري، سيلفي 13 ميجابكسل، 8/256، بطارية 5000 مللي، وكارت ميموري.',
    ],
    intro=[
        'الموبايلين دول نفس الموبايل تقريبا: نفس الشاشة، نفس الكاميرا، نفس المساحة، ونفس البطارية. '
        'الفرق الحقيقي إن واحد فيهم 5G والتاني لأ، ومعاه فرق 5,500 جنيه في السعر. '
        f'A17 بـ18,350 جنيه وA17 5G بـ23,850 جنيه، الاتنين من صفحة سامسونج مصر مقروءين في {DATE_AR} الساعة {TIME_AR} بتوقيت القاهرة.',
        'وفيه فرق تاني أصغر: صفحة A17 5G بتقول 90 هرتز و18 ساعة تشغيل فيديو، وصفحة A17 مش ناشرة الرقمين دول، '
        'فمش هتلاقي لهم رقم في الجدول هنا. والشرطة (—) في الجدول معناها إن الشركة مش ناشرة الرقم، مش إن الرقم صفر.',
    ],
    sections=[
        dict(k='A17', tierline=f'السعر: 18,350 جنيه ({STORE}، {DATE_AR})',
             pros=['أرخص بـ5,500 جنيه',
                   'نفس الكاميرا 50 + 5 + 2 بمثبت بصري',
                   'نفس المساحة 8/256 جيجا',
                   'NFC موجود، يعني دفع بالموبايل',
                   'الدعم لحد سبتمبر 2031، شهر أطول من A17 5G',
                   'أخف بـ2 جرام بس، 190 جرام'],
             cons=['من غير 5G',
                   'معدل تحديث الشاشة مش مذكور على صفحة سامسونج',
                   'ساعات تشغيل الفيديو مش معلنة'],
             yes='شبكتك 4G وعايز توفر 5,500 جنيه، والفرق في السرعة مش هيبان معاك.',
             no='هتفضل معاك السنتين الجايين ومحتاج 5G، أو عايز رقم مكتوب لمعدل تحديث الشاشة.',
             marks=[('السعر', 'best', 'الأقوى'), ('الشبكة', 'worst', 'الأضعف'), ('الوزن', 'best', 'الأقوى')],
             srcnote='المصدر: صفحة جالاكسي A17 على سامسونج مصر، مقروءة 7 ديسمبر 2026.'),
        dict(k='A17 5G', tierline=f'السعر: 23,850 جنيه ({STORE}، {DATE_AR})',
             pros=['5G Sub6، وده اللي A17 مش فيه',
                   'شاشة 90 هرتز مكتوبة على صفحة سامسونج',
                   '18 ساعة تشغيل فيديو مكتوبة',
                   'نفس الكاميرا والمساحة بالظبط',
                   'الدعم لحد أغسطس 2031، شهر أقصر من A17'],
             cons=['أغلى بـ5,500 جنيه',
                   'أثقل بـ2 جرام، 192 جرام',
                   'NFC مش مذكور في مواصفات صفحته',
                   'نفس الشاشة ونفس الكاميرا، فمفيش ترقية في التصوير'],
             yes='محتاج 5G، أو عايز أرقام مكتوبة لمعدل التحديث وساعات الفيديو، والفرق مش مشكلة عندك.',
             no='شبكتك 4G ومش هتستخدم 5G، فالـ5,500 جنيه دول زيادة على حاجة مش هتحس بيها.',
             marks=[('السعر', 'worst', 'الأضعف'), ('الشبكة', 'best', 'الأقوى'), ('الوزن', 'worst', 'الأضعف')],
             srcnote='المصدر: صفحة جالاكسي A17 5G على سامسونج مصر، مقروءة 7 ديسمبر 2026.'),
    ],
    who=[
        'الفرق 5,500 جنيه على حاجة واحدة بس: الشبكة. لو شبكتك 4G ومش ناوي تغيرها، A17 بيعمل نفس الشغل بنفس الشاشة ونفس الكاميرا. '
        'ولو محتاج 5G في الشغل أو في البيت، أو هتفضل معاك الموبايل سنين، A17 5G هو اللي يستاهل الفرق.',
        'وفيه حاجة صغيرة بس مهمة: معدل تحديث الشاشة مكتوب على صفحة A17 5G (90 هرتز) ومش مكتوب على صفحة A17. '
        'ده مش معناه إن شاشة A17 أقل، معناه إن سامسونج مش ناشرة الرقم، ومش هنحط رقم من عندنا.',
    ],
    prices=('السعرين من سامسونج مصر، مقروءين في 7 ديسمبر 2026 الساعة 9:26 مساءً بتوقيت القاهرة. '
            'الفرق 5,500 جنيه، وده حوالي 30% من سعر A17. ولو لقيت A17 5G أرخص في متجر تاني، اتأكد إنه نفس النسخة 8/256، '
            'لأن النسخ الأقل مساحة بتتباع بسعر أقل ومش هي اللي في الصفحة دي.'),
    links=[('c23.html', 'A17 ولا A26 5G ولا A37 5G'), ('c22.html', 'A07s ولا A07'), ('c16.html', 'من 10 لـ15 ألف'), ('phones.html', 'كل الموبايلات')],
    nsnote='<a href="comps.html">كل المقارنات</a>',
))



# ---------------- c26 ----------------
PAGES.append(dict(
    slug='c26.html',
    title='موبايل سامسونج في حدود 15 ألف جنيه: A18 ولا A08 ولا A07 | اشتري صح',
    jsonld='موبايل سامسونج في حدود 15 ألف جنيه: A18 ولا A08 ولا A07',
    desc=('A07 بـ11,700 جنيه، وA18 بـ14,240، وA08 بـ14,760، بأسعار سامسونج مصر المقروءة في 7 ديسمبر 2026: '
          'الفرق في الشاشة والبطارية والكاميرا وسنين الدعم.'),
    h1='موبايل سامسونج في حدود 15 ألف جنيه: A18 ولا A08 ولا A07',
    sub='تلات موبايلات تحت 15 ألف، والفرق بينهم في الشاشة والبطارية والكاميرا',
    models=['A07', 'A18', 'A08'],
    scnote='المواصفات والأسعار من صفحات سامسونج مصر، مقروءة 7 ديسمبر 2026. شوف صفحة المنتج يوم الشراء.',
    verdict=[
        '<b>لو عايز أرخص واحد:</b> A07 بـ11,700 جنيه، وأرخص من A18 بـ2,540 جنيه.',
        '<b>لو البطارية أهم حاجة:</b> A08 بـ14,760 جنيه، وبطاريته 6000 مللي أمبير، أعلى بـ1,000 مللي من الاتنين.',
        '<b>لو الشاشة والكاميرا أهم:</b> A18 بـ14,240 جنيه، والوحيد فيهم بشاشة Super AMOLED بدقة FHD+ وكاميرا 50 + 5 + 2 وسيلفي 13 ميجابكسل.',
    ],
    intro=[
        'التلات موبايلات دول تحت 15 ألف جنيه، والفرق بينهم مش في السعر بس: A07 وA08 شاشتهم LCD بدقة HD+، '
        'وA18 شاشته AMOLED بدقة FHD+. وA08 بطاريته 6000 مللي، وA18 كاميرته أحسن ودعمه أطول. '
        f'الأسعار من صفحة سامسونج مصر، مقروءة في {DATE_AR} الساعة {TIME_AR} بتوقيت القاهرة.',
        'وفي حاجة لازم تتقال: الصفحة دي فيها تلات موبايلات سامسونج بس، والباقي في المدى ده هيتضاف لما يتقرأ بنفس الطريقة. '
        'وساعات تشغيل الفيديو مش منشورة على صفحات التلاتة، فمش هتلاقي لها رقم في الجدول، والشرطة (—) معناها إن الشركة مش ناشرة الرقم.',
    ],
    sections=[
        dict(k='A07', tierline=f'السعر: 11,700 جنيه ({STORE}، {DATE_AR})',
             pros=['أرخص واحد بـ11,700 جنيه، وأرخص من A18 بـ2,540 جنيه',
                   '6 جيجا رام، أكتر من 4 في A18',
                   'أخف واحد في التلاتة، 184 جرام',
                   'شحن 25 واط مذكور على صفحة سامسونج',
                   'كارت ميموري، وشريحتين'],
             cons=['شاشة LCD بدقة HD+، أقل من AMOLED FHD+ في A18',
                   'كاميرا 50 + 2، من غير ألترا وايد',
                   'الدعم لحد أغسطس 2031، أقصر واحد في التلاتة',
                   'بطارية 5000 مللي، أقل من 6000 في A08'],
             yes='ميزانيتك حوالي 11–12 ألف، واستخدامك مكالمات وسوشيال وواتساب، والمساحة 128 جيجا كفاية.',
             no='بتتفرج على فيديو كتير أو بتصور، فالشاشة والكاميرا في A18 يستاهلوا الفرق.',
             marks=[('السعر', 'best', 'الأقوى'), ('الكاميرا', 'worst', 'الأضعف'), ('البطارية', 'worst', 'الأضعف'),
                    ('المساحة', 'best', 'الأقوى'), ('الوزن', 'best', 'الأقوى'),
                    ('الدعم', 'worst', 'الأضعف'), ('تشغيل الفيديو', '—', '—')],
             srcnote='المصدر: صفحة جالاكسي A07 على سامسونج مصر، مقروءة 7 ديسمبر 2026.'),
        dict(k='A18', tierline=f'السعر: 14,240 جنيه ({STORE}، {DATE_AR})',
             pros=['الشاشة الوحيدة Super AMOLED بدقة FHD+ في التلاتة',
                   'كاميرا 50 + 5 + 2 وسيلفي 13 ميجابكسل، أحسن كاميرا فيهم',
                   'NFC موجود، يعني دفع بالموبايل',
                   'الدعم الأمني لحد أكتوبر 2032، أطول واحد',
                   'أرخص من A08 بـ520 جنيه'],
             cons=['4 جيجا رام بس، أقل من 6 في الاتنين التانيين',
                   'بطارية 5000 مللي، أقل من 6000 في A08',
                   'وزنه 196 جرام، أتقل من A07 بـ12 جرام',
                   'مفيش رقم منشور لساعات تشغيل الفيديو'],
             yes='بتتفرج على فيديو كتير وبتصور، وعايز شاشة AMOLED وكاميرا أحسن، والرام 4 جيجا كفاية لاستخدامك.',
             no='بتفتح تطبيقات كتير في نفس الوقت أو بتلعب، فالـ6 جيجا رام في A07 وA08 هيفرقوا معاك.',
             marks=[('السعر', 'mid', 'بين الاتنين'), ('الكاميرا', 'best', 'الأقوى'), ('البطارية', 'worst', 'الأضعف'),
                    ('المساحة', 'worst', 'الأضعف'), ('الوزن', 'mid', 'بين الاتنين'),
                    ('الدعم', 'best', 'الأقوى'), ('تشغيل الفيديو', '—', '—')],
             srcnote='المصدر: صفحة جالاكسي A18 على سامسونج مصر، مقروءة 7 ديسمبر 2026.'),
        dict(k='A08', tierline=f'السعر: 14,760 جنيه ({STORE}، {DATE_AR})',
             pros=['بطارية 6000 مللي أمبير، أعلى بـ1,000 من الاتنين',
                   'تصنيف IP64، أعلى من IP54 في A07',
                   '6 جيجا رام و128 جيجا تخزين',
                   'الدعم الأمني لحد سبتمبر 2032',
                   'شحن 25 واط مذكور على صفحة سامسونج'],
             cons=['أغلى واحد في التلاتة بـ14,760 جنيه',
                   'شاشة LCD بدقة HD+ زي A07',
                   'كاميرا 50 + 2 من غير ألترا وايد',
                   'أتقل واحد فيهم، 197 جرام'],
             yes='البطارية هي اللي بتوقفك، وعايز موبايل يقعد معاك يومين من غير شاحن، والشاشة مش أولوية.',
             no='بتتفرج على محتوى كتير، فشاشة A18 الـAMOLED تستاهل الـ520 جنيه الفرق.',
             marks=[('السعر', 'worst', 'الأضعف'), ('الكاميرا', 'worst', 'الأضعف'), ('البطارية', 'best', 'الأقوى'),
                    ('المساحة', 'best', 'الأقوى'), ('الوزن', 'worst', 'الأضعف'),
                    ('الدعم', 'mid', 'بين الاتنين'), ('تشغيل الفيديو', '—', '—')],
             srcnote='المصدر: صفحة جالاكسي A08 على سامسونج مصر، مقروءة 7 ديسمبر 2026.'),
    ],
    who=[
        'الاختيار الحقيقي هنا بين A18 وA08، والفرق بينهم 520 جنيه بس. A08 بيديك بطارية 6000 مللي وIP64 و6 جيجا رام، '
        'وA18 بيديك شاشة AMOLED بدقة FHD+ وكاميرا 50 + 5 + 2 وسيلفي 13 وNFC ودعم أطول شهر. '
        'يعني اختار اللي بيوقفك فعلا: البطارية ولا الشاشة والكاميرا.',
        'ولو ميزانيتك 11–12 ألف، A07 بيديك نفس المساحة ونفس الرام ونفس الكاميرا الخلفية اللي في A08، '
        'بس بشاشة LCD ودعم أقصر وبطارية 5000، وده الفرق اللي بتدفعه في الـ3,060 جنيه.',
        'وحاجة من صفحة سامسونج نفسها: صفحة A08 بتقارنه بـA07 وتقول إن البطارية بقت 6000 بدل 5000، '
        'والتصنيف بقى IP64 بدل IP54، والدعم الأمني لحد سبتمبر 2032. الأرقام دي مطابقة لللي في الجدول فوق.',
    ],
    prices=('التلات أسعار من سامسونج مصر، مقروءين في 7 ديسمبر 2026 الساعة 9:26 مساءً بتوقيت القاهرة. '
            'أرخص واحد وأغلى واحد بينهم فرقهم 3,060 جنيه. ولو لقيت واحد منهم أرخص في متجر تاني، '
            'اتأكد إنه نفس النسخة بنفس المساحة، لأن النسخ الأقل مساحة بتتباع بسعر أقل ومش هي اللي في الصفحة دي.'),
    links=[('c23.html', 'A17 ولا A26 5G ولا A37 5G'), ('c22.html', 'A07s ولا A07'), ('c16.html', 'من 10 لـ15 ألف'), ('phones.html', 'كل الموبايلات')],
    nsnote='<a href="comps.html">كل المقارنات</a>',
))

def main():
    for p in PAGES:
        html_out = build(p)
        open(ROOT + '/' + p['slug'], 'w', encoding='utf-8').write(html_out)
        print(p['slug'], len(html_out))


if __name__ == '__main__':
    main()
