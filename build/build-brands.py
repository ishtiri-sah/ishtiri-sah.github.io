#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Brand pages: one page per brand inside each price section, plus /prices/brands/.

Why: people search "أسعار موبايلات هونر في مصر", not a price band. The section pages
are sorted by price, so a brand has no landing page of its own.

Rules this follows:
  - a brand gets a page only when the section holds at least two of its models
  - the numbers are the ones already published on the product pages (price + read
    date), never re-typed here
  - the page carries real prose: what the brand is about and who it suits, then the
    models from the cheapest up
  - the section page links to its brands, so the pages are crawled without a sitemap

Run from the repo root: python3 build/build-brands.py [--apply]
"""
import glob
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv

# slug prefix -> (Arabic name, one honest line about what the brand is about)
BRANDS = [
    ('tp-link', 'تي بي لينك', 'شبكات وواي فاي: راوترات ومقويات إشارة لكل البيت.'),
    ('d-link', 'دي لينك', 'شبكات: راوترات ومحولات شبكة للمنزل والمكتب الصغير.'),
    ('mercusys', 'ميركسيس', 'ماركة شبكات اقتصادية من نفس عائلة تي بي لينك، بأسعار أقل.'),
    ('ruijie', 'رويجي', 'شبكات: راوترات ومعدات شبكة للمكاتب والاستخدام المتوسط.'),
    ('samsung', 'سامسونج', 'أجهزة وموبايلات وشاشات: أكبر تشكيلة على المتاجر اللي بنتابعها.'),
    ('apple', 'آبل', 'آيفون: نظام iOS ودعم تحديثات طويل، وسعر بيفضل عالي بعد السنة الأولى.'),
    ('honor', 'هونر', 'موبايلات بشاشات كبيرة وبطارية كبيرة، وأسعار في الفئة المتوسطة.'),
    ('infinix', 'إنفينكس', 'موبايلات اقتصادية ببطارية كبيرة وسعر منخفض.'),
    ('tecno', 'تكنو', 'موبايلات اقتصادية بتصميم حديث وسعر منخفض.'),
    ('oppo', 'أوبو', 'موبايلات بشحن سريع وكاميرا، من الاقتصادي للمتوسط.'),
    ('realme', 'ريلمي', 'موبايلات بمواصفات عالية مقابل السعر في الفئة المتوسطة.'),
    ('vivo', 'فيفو', 'موبايلات بكاميرا وشحن سريع في الفئة المتوسطة.'),
    ('xiaomi', 'شياومي', 'موبايلات بمواصفات قوية مقابل السعر، وريدمي أرخص فئاتها.'),
    ('lenovo', 'لينوفو', 'لابتوبات وشاشات: تشكيلة مكتبية واقتصادية.'),
    ('hp', 'اتش بي', 'طابعات ليزر وحبر سمارت تانك للاستخدام المنزلي والمكتبي.'),
    ('canon', 'كانون', 'طابعات بيكسيما للحبر وi-SENSYS لليزر.'),
    ('epson', 'إبسون', 'طابعات إيكو تانك بتانك حبر بدل الخرطوشة.'),
    ('viewsonic', 'فيو سونيك', 'شاشات كمبيوتر وألعاب بمعدلات تحديث عالية.'),
    ('lg', 'إل جي', 'أجهزة منزلية وتكييفات وشاشات.'),
    ('toshiba', 'توشيبا', 'أجهزة منزلية ومكانس وتلفزيونات.'),
    ('fresh', 'فريش', 'أجهزة منزلية مصرية: بوتاجازات وسخانات وشواطات.'),
    ('beko', 'بيكو', 'أجهزة منزلية: غسالات وثلاجات بضمان محلي.'),
    ('ariston', 'أريستون', 'غسالات وسخانات بمحركات وضمان محلي.'),
    ('bosch', 'بوش', 'أجهزة ومكانس بمعايير ألمانية وسعر أعلى.'),
    ('midea', 'ميديا', 'تكييفات وأجهزة منزلية بأسعار متوسطة.'),
    ('tornado', 'تورنيدو', 'أجهزة منزلية مصرية: مكاوي ومراوح وأجهزة مطبخ.'),
    ('haier', 'هاير', 'أجهزة منزلية وتكييفات.'),
    ('karcher', 'كارشر', 'مكانس غسيل وتنظيف بمياه.'),
    ('braun', 'براون', 'أجهزة عناية شخصية ومكاوي.'),
    ('amazfit', 'أمازفيت', 'ساعات ذكية ببطارية طويلة وأسعار متوسطة.'),
    ('philips', 'فيليبس', 'أجهزة عناية ومطبخ وإضاءة.'),
    ('anker', 'أنكر', 'شواحن وسماعات وإكسسوارات.'),
    ('jbl', 'JBL', 'سماعات محمولة بصوت عالي.'),
]
BRANDS.sort(key=lambda b: -len(b[0]))

NOUN = {
    'mobiles': 'موبايلات', 'printers': 'طابعات', 'routers': 'راوترات', 'monitors': 'شاشات',
    'irons': 'مكاوي', 'watches': 'ساعات', 'air-conditioners': 'تكييفات', 'blenders': 'خلاطات',
    'microwaves': 'ميكروويف', 'vacuums': 'مكانس', 'fans': 'مراوح', 'dispensers': 'موزعات مياه',
    'laptops': 'لابتوبات', 'audio': 'سماعات', 'storage': 'تخزين', 'furniture': 'أثاث',
    'kitchen': 'أجهزة مطبخ', 'home': 'أجهزة منزلية',
    'appliances/refrigerators': 'تلاجات', 'appliances/washers': 'غسالات',
    'appliances/tvs': 'تليفزيونات', 'appliances/heaters': 'سخانات', 'dishwashers': 'غسالات أطباق', 'appliances/heaters/instant': 'سخانات فورية',
}

TITLE = re.compile(r'<title>سعر (.*?) في مصر')
DESC = re.compile(r'على ([^ ]+) ([0-9,]+) جنيه، مقروء[ة]? ([0-9]+ [أ-ي]+ [0-9]{4})')
H1 = re.compile(r'<h1>(.*?)</h1>', re.S)



ISO = re.compile(r'[A-Za-z][A-Za-z0-9 .+\-]*[A-Za-z0-9]|[A-Za-z]')


def iso(text):
    """Wrap Latin runs so an RTL line does not reorder them into the numbers."""
    return ISO.sub(lambda m: '<span dir="ltr" style="unicode-bidi:isolate">%s</span>' % m.group(0), text)


OLDEST = ['']


def read_products():
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        if rel.endswith('/index.html') or rel.count('/') < 2:
            continue
        section = os.path.dirname(rel)[len('prices/'):]
        slug = os.path.basename(rel)[:-5]
        s = open(p, encoding='utf-8').read()
        d = DESC.search(s)
        if d:
            store, price, date = d.group(1), int(d.group(2).replace(',', '')), d.group(3)
        else:
            # pages written by the other builders say "على متجر سامسونج مصر، مقروء 14 ديسمبر 2026"
            p2 = re.search(r'([0-9][0-9,]{2,})\s*جنيه', s)
            d2 = re.search(r'مقروء[ة]? ([0-9]+ [أ-ي]+ [0-9]{4})', s)
            if not (p2 and d2):
                continue
            store = 'سامسونج مصر' if 'متجر سامسونج' in s else 'المتجر'
            price, date = int(p2.group(1).replace(',', '')), d2.group(1)
        t = TITLE.search(s) or H1.search(s)
        name = re.sub('<[^>]+>', '', t.group(1)).strip() if t else slug
        out.append(dict(rel=rel, section=section, slug=slug, name=name,
                        store=store, price=price, date=date, href=os.path.basename(rel)))
    if out:
        OLDEST[0] = min(i['date'] for i in out)
    return out


def brand_of(slug):
    low = slug.lower()
    for key, ar, blurb in BRANDS:
        if low.startswith(key + '-'):
            return key, ar, blurb
    return None


def egp(n):
    return f'{n:,}'


def page_body(section, key, ar, blurb, items, other_brands):
    noun = NOUN.get(section, 'منتجات')
    lo, hi = min(i['price'] for i in items), max(i['price'] for i in items)
    cheapest = min(items, key=lambda i: i['price'])
    rows = '\n'.join(
        f'<tr><td><a href="../{i["href"]}">{iso(html.escape(i["name"]))}</a></td>'
        f'<td>{i["store"]}</td><td class="num">{egp(i["price"])} جنيه</td>'
        f'<td>{i["date"]}</td></tr>'
        for i in sorted(items, key=lambda i: i['price']))
    others = ''.join(f'<a href="../{k}/">{a}</a>' for k, a in other_brands)
    return f'''<div class="wrap"><div class="simple">
<span class="meta"><a href="../../../index.html">الرئيسية</a> / <a href="../../">الأسعار</a> / <a href="../">{NOUN.get(section, "قسم")}</a> / {ar}</span>
<h1>أسعار {noun} {ar} في مصر</h1>
<p class="sub">{blurb}</p>
<div class="meta">بقلم محمود صلاح | آخر تحديث {max(i["date"] for i in items)}</div>
<p>الصفحة دي فيها كل {noun} {ar} اللي لقيناها على المتاجر اللي بنتابعها: <b>{len(items)}</b> موديل، من <b>{egp(lo)}</b> لـ<b>{egp(hi)}</b> جنيه. كل سعر مقروء من صفحة المنتج عند التاجر، ومكتوب جنبه تاريخ القراءة — لأن السعر بيتغير من غير إشعار.</p>
<p>أرخص موديل هنا {iso(html.escape(cheapest["name"]))} بـ<b>{egp(cheapest["price"])}</b> جنيه. ولو عايز تقارن بالموديلات التانية في نفس الفئة، ارجع لـ<a href="../">{NOUN.get(section, "القسم")}</a> وشوف الجدول كامل.</p>
<div class="sec-h"><h2>{noun} {ar} بسعرها</h2></div>
<table class="cmp"><thead><tr><th>الموديل</th><th>المتجر</th><th>السعر</th><th>مقروء في</th></tr></thead><tbody>
{rows}
</tbody></table>
<div class="sec-h"><h2>ماركات تانية في {NOUN.get(section, "القسم")}</h2></div>
<div class="pstrip">{others or '<a href="../../brands/">كل الماركات</a>'}</div>
</div></div>
'''


def build():
    prods = read_products()
    groups = {}
    for p in prods:
        b = brand_of(p['slug'])
        if not b:
            continue
        groups.setdefault((p['section'], b[0]), []).append(p)

    groups = {k: v for k, v in groups.items() if len(v) >= 2}
    shell = open(os.path.join(ROOT, 'prices', 'audio', 'index.html'), encoding='utf-8').read()
    head = clean_head(shell)
    foot = shell[shell.find('<footer'):]
    written = 0
    by_section = {}
    for (section, key), items in sorted(groups.items()):
        ar, blurb = next((a, b) for k, a, b in BRANDS if k == key)
        others = sorted((k, a) for (s, k), _ in groups.items() if s == section and k != key
                        for k2, a, _b in BRANDS if k2 == k)
        title = f'أسعار {NOUN.get(section, "منتجات")} {ar} في مصر | اشتري صح'
        desc = (f'{len(items)} موديل من {ar} بأسعار مقروءة من صفحات المنتج: '
                f'من {egp(min(i["price"] for i in items))} لـ{egp(max(i["price"] for i in items))} جنيه.')
        doc = (head +
               f'<title>{title}</title><meta name="description" content="{html.escape(desc, quote=True)}">'
               f'<meta property="og:title" content="{title}"><meta property="og:description" content="{html.escape(desc, quote=True)}">'
               f'<meta property="og:url" content="https://ishtiri-sah.github.io/prices/{section}/{key}/">' +
               f'<link rel="canonical" href="https://ishtiri-sah.github.io/prices/{section}/{key}/">\n' +
               page_body(section, key, ar, blurb, items, others) + foot)
        out = os.path.join(ROOT, 'prices', section, key, 'index.html')
        by_section.setdefault(section, []).append((key, ar, len(items)))
        if APPLY:
            os.makedirs(os.path.dirname(out), exist_ok=True)
            open(out, 'w', encoding='utf-8').write(doc)
        written += 1
    print('brand pages:', written)
    for s, v in sorted(by_section.items()):
        print(' ', s, len(v), ', '.join(f'{a}({n})' for _, a, n in sorted(v)))
    return by_section


MARK = '<!--brands-block-->'
END = '<!--/brands-block-->'


def clean_head(shell):
    head = shell[:shell.find('</header>') + len('</header>')]
    head = re.sub(r'<title>.*?</title>', '', head, flags=re.S)
    head = re.sub(r'<title>.*?(?=<)', '', head, flags=re.S)
    head = re.sub(r'<meta name="description" content="[^"]*">', '', head, count=1)
    head = re.sub(r'<link rel="canonical" href="[^"]*">', '', head, count=1)
    head = re.sub(r'<meta property="og:title" content="[^"]*">', '', head, count=1)
    head = re.sub(r'<meta property="og:description" content="[^"]*">', '', head, count=1)
    head = re.sub(r'<meta property="og:url" content="[^"]*">', '', head, count=1)
    head = re.sub(r'<meta name="twitter:title" content="[^"]*">', '', head, count=1)
    head = re.sub(r'<meta name="twitter:description" content="[^"]*">', '', head, count=1)
    # a brand page sits three levels down, so a relative asset path from the section shell breaks
    head = head.replace('href="../../', 'href="/').replace('src="../../', 'src="/')
    return head


def brands_index(by_section, shell):
    head = clean_head(shell)
    foot = shell[shell.find('<footer'):]
    parts = []
    for section in sorted(by_section):
        noun = NOUN.get(section, 'منتجات')
        links = ''.join(f'<a href="{section}/{k}/">{a} ({n})</a>'
                        for k, a, n in sorted(by_section[section], key=lambda x: x[1]))
        parts.append(f'<div class="sec-h"><h2>{noun}</h2></div><div class="pstrip">{links}</div>')
    total = sum(len(v) for v in by_section.values())
    body = ('<div class="wrap"><div class="simple">'
            '<span class="meta"><a href="../../index.html">الرئيسية</a> / <a href="../">الأسعار</a> / الماركات</span>'
            '<h1>أسعار الماركات في مصر</h1>'
            f'<p class="sub">{total} صفحة ماركة، كل واحدة فيها موديلات الماركة بسعرها وتاريخ قراية السعر.</p>'
            '<p>بنعمل صفحة للماركة لما يبقى عندها موديلين على الأقل على المتاجر اللي بنتابعها. '
            'الصفحة بتحسب من صفحات المنتجات نفسها، فالسعر اللي فيها هو نفسه اللي على صفحة المنتج بتاريخه.</p>'
            + f'<p>كل سعر في صفحات الماركات مقروء من صفحة المنتج عند التاجر، وأقدم تاريخ قراءة فيها مقروء {OLDEST[0]}.</p>'
            + ''.join(parts) + '</div></div>')
    doc = (head + '<title>أسعار الماركات في مصر | اشتري صح</title>'
           '<meta name="description" content="كل ماركة بصفحة: موديلاتها وأسعارها وتاريخ قراءة كل سعر.">'
           '<link rel="canonical" href="https://ishtiri-sah.github.io/prices/brands/">\n' + body + foot)
    out = os.path.join(ROOT, 'prices', 'brands', 'index.html')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf-8').write(doc)
    print('brands index:', out)


def link_sections(by_section):
    for section, brands in by_section.items():
        idx = os.path.join(ROOT, 'prices', section, 'index.html')
        if not os.path.exists(idx):
            continue
        s = open(idx, encoding='utf-8').read()
        # The old marker had no closing tag, so removing it meant hunting for the next "-->" in
        # the file. When there was none the slice went to -1 and the whole document was pasted
        # in a second time: two <html> in one file. The block is now delimited at both ends.
        s = re.sub(re.escape(MARK) + r'.*?(?:' + re.escape(END) + r'|(?=<footer))', '', s, flags=re.S)
        noun = NOUN.get(section, 'منتجات')
        links = ''.join(f'<a href="{k}/">{a} ({n})</a>' for k, a, n in sorted(brands, key=lambda x: x[1]))
        block = (MARK + f'<div class="sec-h"><h2>ماركات {noun}</h2></div>'
                 f'<div class="pstrip">{links}<a href="../brands/">كل الماركات</a></div>' + END)
        j = s.rfind('<footer')
        if j < 0:
            print('no footer in', idx, '- skipped rather than write a broken page')
            continue
        s = s[:j] + block + s[j:]
        if s.count('<html') != 1:
            print('refusing to write %s: %d <html> in the result' % (idx, s.count('<html')))
            continue
        open(idx, 'w', encoding='utf-8').write(s)
    print('sections linked:', len(by_section))


if APPLY:
    shell2 = open(os.path.join(ROOT, 'prices', 'audio', 'index.html'), encoding='utf-8').read()


def main():
    bs = build()
    if APPLY:
        brands_index(bs, shell2)
        link_sections(bs)


if __name__ == '__main__':
    main()
