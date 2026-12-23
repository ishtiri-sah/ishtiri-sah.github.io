#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""صفحة لكل موديل: جدول بيقارن سعره في المتاجر اللي بنتابعها.

صفحة السعر بتعرض سعر متجر واحد، فالكلام عن «اشتري صح» مكانه مش ظاهر: الزائر مش
شايف إن المتجر التاني أغلى أو أرخص، ولا إن المتجر ده أصلاً مش عنده الجهاز. الصفحة
دي بتقرا build/data/model-stores.json وبتطلع سطر لكل متجر: السعر، الحالة، تاريخ
وساعة القراءة، ولينك المنتج. المتجر اللي مش عنده الموديل بيفضل في الجدول بحالته
بدل ما يتشال، والمتجر اللي اتقرا وماكانش فيه سعر بيقول كده بالكلام.

    python3 build/build-model-pages.py [--apply]
"""
import glob, json, os, re, sys, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
DATA = os.path.join(ROOT, 'build', 'data', 'model-stores.json')
OUT = os.path.join(ROOT, 'prices', 'models')
SAMPLE = os.path.join(ROOT, 'prices', 'mobiles', 'raneen-realme-c75-8-256-black-vooc-2.html')
HUB = os.path.join(OUT, 'index.html')
MONTHS = {1: 'يناير', 2: 'فبراير', 3: 'مارس', 4: 'أبريل', 5: 'مايو', 6: 'يونيو',
          7: 'يوليو', 8: 'أغسطس', 9: 'سبتمبر', 10: 'أكتوبر', 11: 'نوفمبر', 12: 'ديسمبر'}


def ar_date(stamp):
    d = stamp[:10].split('-')
    day, mon = int(d[2]), int(d[1])
    hh, mm = int(stamp[11:13]), int(stamp[14:16])
    if hh < 12:
        part, h12 = 'صباحاً', hh if hh else 12
    else:
        part, h12 = 'مساءً', hh - 12 if hh > 12 else 12
    return '%d %s %s' % (day, MONTHS.get(mon, ''), d[0]), '%d:%02d %s' % (h12, mm, part)


def money(n):
    return '{:,}'.format(int(n))


def esc(s):
    return html.escape(s, quote=True)


STATUS = {
    'no_price': 'الصفحة موجودة، السعر مش معروض',
    'absent': 'مش موجود',
}


def row(st):
    name = esc(st['store'])
    if st['status'] == 'price':
        day, clock = ar_date(st['read_at'])
        price = '<td class="num" data-label="السعر">%s جنيه</td>' % money(st['price'])
        state = ('<td data-label="التوفر">متوفر، أضف للسلة</td>' if st.get('stock') == 'in'
                 else '<td data-label="التوفر">معروض بسعره على صفحة المنتج</td>')
        when = '<td data-label="تاريخ القراءة" dir="ltr">%s، %s</td>' % (day, clock)
        link = '<td data-label="لينك المنتج"><a href="%s" target="_blank" rel="noopener">صفحة المنتج على %s</a></td>' % (esc(st['url']), name)
    elif st['status'] == 'other':
        price = '<td class="num" data-label="السعر">—</td>'
        state = '<td data-label="التوفر">%s</td>' % esc(st['other'])
        when = '<td data-label="تاريخ القراءة" dir="ltr">—</td>'
        link = '<td data-label="لينك المنتج"><a href="%s">صفحتنا بالسعة دي</a></td>' % esc(st['href'])
    else:
        price = '<td class="num" data-label="السعر">—</td>'
        state = '<td data-label="التوفر">%s</td>' % esc(STATUS[st['status']])
        if st.get('checked_at'):
            d, c = ar_date(st['checked_at'])
            when = '<td data-label="تاريخ القراءة" dir="ltr">%s، %s</td>' % (d, c)
        else:
            when = '<td data-label="تاريخ القراءة" dir="ltr">—</td>'
        link = '<td data-label="لينك المنتج">—</td>'
    return '<tr><td data-label="المتجر">%s</td>%s%s%s%s</tr>' % (name, price, state, when, link)


def shell(title, desc, canonical, body):
    s = open(SAMPLE, encoding='utf-8').read()
    head_prefix = s[:s.index('<title>')]
    tail = s[s.index('<meta name="theme-color"'):s.index('</head>')]
    # the sample page's own structured data describes the sample's product, not this one:
    # it must never be copied into a page about another model
    tail = re.sub(r'<script type="application/ld\+json">[\s\S]*?</script>', '', tail)
    tail = re.sub(r'<meta (?:property="og:|name="twitter:)[^>]*>', '', tail)
    head = (head_prefix + '<title>%s</title>\n<meta name="description" content="%s">\n'
            '<link rel="canonical" href="%s">\n' % (esc(title), esc(desc), canonical)
            + '<meta property="og:type" content="article"><meta property="og:title" content="%s">'
              '<meta property="og:description" content="%s"><meta property="og:url" content="%s">'
            % (esc(title), esc(desc), canonical) + tail + '</head>')
    header = s[s.index('<header class="top">'):s.index('</header>') + len('</header>')]
    footer = s[s.index('<footer'):]
    return head + '\n<body>\n' + header + '\n' + body + '\n' + footer


def page(slug, m):
    priced = [s for s in m['stores'] if s['status'] == 'price']
    day, clock = ar_date(priced[0]['read_at'])
    name = m['name']
    multi = len(priced) >= 2
    title = (('سعر %s في مصر: مقارنة بين المتاجر | اشتري صح' if multi else 'سعر %s في مصر | اشتري صح')
             % name)
    desc = ('سعر %s في المتاجر اللي بنتابعها: %s. كل سطر بتاريخ وساعة القراءة ولينك المنتج.'
            % (name, '، '.join('%s %s جنيه' % (s['store'], money(s['price'])) for s in priced)))
    canonical = 'https://ishtiri-sah.github.io/prices/models/%s.html' % slug
    rows = ''.join(row(s) for s in m['stores'])
    product = {
        '@context': 'https://schema.org', '@type': 'Product', 'name': name,
        'brand': {'@type': 'Brand', 'name': m['brand']},
    }
    if priced:
        # a Product with no priced store is not an offer: leave the offers out entirely
        product['offers'] = [{'@type': 'Offer', 'price': str(s['price']), 'priceCurrency': 'EGP',
                              'availability': 'https://schema.org/InStock', 'url': s['url'],
                              'seller': {'@type': 'Organization', 'name': s['store']}} for s in priced]
    # the breadcrumb is built from this page's own product name, never copied from a sample
    crumb = {
        '@context': 'https://schema.org', '@type': 'BreadcrumbList',
        'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'الرئيسية',
             'item': 'https://ishtiri-sah.github.io/'},
            {'@type': 'ListItem', 'position': 2, 'name': 'الأسعار',
             'item': 'https://ishtiri-sah.github.io/prices/'},
            {'@type': 'ListItem', 'position': 3, 'name': 'موديلات',
             'item': 'https://ishtiri-sah.github.io/prices/models/'},
            {'@type': 'ListItem', 'position': 4, 'name': name, 'item': canonical},
        ],
    }
    ld = [product, crumb]
    body = f'''<div class="wrap"><div class="simple">
<span class="meta"><a href="../../index.html">الرئيسية</a> / <a href="../../prices/">الأسعار</a> / <a href="./">موديلات</a> / {esc(name)}</span>
<h1>سعر {esc(name)} في مصر{': مقارنة بين المتاجر' if multi else ''}</h1>
<div class="meta">بقلم محمود صلاح | آخر تحديث {day}، {clock}</div>
<p>الجهاز ده ({esc(m['config'])}) {'بنقارن سعره في المتاجر اللي بنتابعها' if multi else 'سعره مقروء من'}: <b>{esc(' · '.join(s['store'] for s in m['stores']))}</b>. كل سطر في الجدول متقرأ من صفحة المتجر نفسه، وجنبه تاريخ وساعة القراءة ولينك الصفحة اللي اتقرا منها. المتجر اللي مش عنده الجهاز موجود في الجدول بحالته، مش مشال.</p>
<div class="sec-h"><h2>الأسعار في المتاجر</h2></div>
<p class="psrc">أحدث قراءة: مقروء {day} الساعة {clock} بتوقيت القاهرة، من صفحة المنتج على {esc(priced[0]['store'])}.</p>
<table class="cmp"><thead><tr><th>المتجر</th><th>السعر</th><th>التوفر</th><th>تاريخ القراءة</th><th>لينك المنتج</th></tr></thead><tbody>{rows}</tbody></table>
<p class="psrc">كل رقم فوق متقرأ من صفحة المنتج على المتجر في التاريخ المكتوب جنبه، بتوقيت القاهرة. السعر بيتغير من غير إشعار، فالسعر اللي بتحسم بيه هو اللي هتلاقيه على صفحة المتجر يوم الشراء. إحنا مش بنبيع، وبناخد عمولة لو اشتريت من لينك أفلييت على صفحات تانية.</p>
<div class="sec-h"><h2>ليه السعة والرام مكتوبين في العنوان</h2></div>
<p>موديل واحد بيتنزل بأكتر من سعة، والسعر بيفرق بينهم أكتر من أي حاجة تانية. عشان كده كل صفحة هنا بسعة واحدة ورام واحد، واللينك بيوديك على نفس السعة بالظبط. لو المتجر عنده سعة تانية بس، السطر بيقول كده وبيوديك على صفحتنا بالسعة المتاحة عنده.</p>
<div class="sec-h"><h2>الأسعار بتتقرا إمتى</h2></div>
<p>بنقرا صفحات المتاجر كل يوم الصبح، وبنكتب تاريخ وساعة كل قراءة. لو متجر مالوش سعر معروض بنكتب «السعر مش معروض» بدل ما نسيب خانة فاضية، ولو الصفحة مش موجودة بنكتب «مش موجود» مع تاريخ الفحص.</p>
<div class="pstrip"><a href="./">كل الموديلات</a><a href="../">قسم الأسعار</a><a href="../mobiles/">أسعار الموبايلات</a><a href="../../comps.html">المقارنات</a></div>
<p class="updline">آخر تحديث للصفحة: {day}، {clock} بتوقيت القاهرة.</p>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</div></div>'''
    return shell(title, desc, canonical, body)


def hub_block(models):
    def first_store(m):
        hit = next((s for s in m['stores'] if s['status'] == 'price'), None)
        return hit['store'] if hit else '—'
    rows = ''.join('<tr><td><a href="./%s.html">%s</a></td><td>%s</td><td>%s</td></tr>'
                   % (slug, esc(m['name']), esc(m['config']), esc(first_store(m)))
                   for slug, m in models.items())
    return ('<!-- model-stores:start --><div class="sec-h"><h2>موديلات بسعرها في أكتر من متجر</h2></div>'
            '<p>الجدول ده للموديلات اللي بنقارن سعرها بين المتاجر. كل سطر فيه لينك لصفحة الموديل '
            'وفيها سعر كل متجر بتاريخه ولينك منتجه.</p>'
            '<table class="cmp"><thead><tr><th>الموديل</th><th>السعة</th><th>المتجر اللي فيه سعر مقروء</th></tr></thead>'
            '<tbody>%s</tbody></table><!-- model-stores:end -->' % rows)


def prune(folder, keep):
    """امسح صفحة أي صف اتشال من البيانات: المولّد بيكتب ومش بيمسح، والصفحة اليتيمة
    بسعر منتج مش موجود أسوأ من عدم وجودها."""
    if not os.path.isdir(folder):
        return []
    gone = []
    for p in glob.glob(os.path.join(folder, '*.html')):
        name = os.path.basename(p)
        if name == 'index.html' or name in keep:
            continue
        os.remove(p)
        gone.append(name)
    return gone


def main():
    data = json.load(open(DATA, encoding='utf-8'))
    models = data['models']
    for slug, m in models.items():
        path = os.path.join(OUT, slug + '.html')
        out = page(slug, m)
        if APPLY:
            open(path, 'w', encoding='utf-8').write(out)
        print(('wrote ' if APPLY else 'would write ') + os.path.relpath(path, ROOT))
    gone = prune(OUT, {slug + ".html" for slug in models})
    if gone:
        print("removed %d stale page(s): %s" % (len(gone), ", ".join(gone)))
    hub = open(HUB, encoding='utf-8').read()
    block = hub_block(models)
    if '<!-- model-stores:start -->' in hub:
        hub = re.sub(r'<!-- model-stores:start -->.*?<!-- model-stores:end -->', block, hub, flags=re.S)
    else:
        hub = hub.replace('<p class="updline">23 موبايل', block + '<p class="updline">23 موبايل', 1)
    if APPLY:
        open(HUB, 'w', encoding='utf-8').write(hub)
    print('hub card block ' + ('updated' if APPLY else 'would update'))


main()
