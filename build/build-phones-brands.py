#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Price pages for phone brands the Samsung store does not sell (Infinix, Tecno, Oppo, iPhone, Honor).

Source of truth is the PUBLISHED page prices/mobiles/vivo-y05e-2b.html: the builders are
frozen (build/GENERATORS-FROZEN.md), so this script clones that page's markup and swaps the
per-model fields instead of re-rendering a template of its own.

Data: build/data/phones-brands-<date>.json — one record per model, every figure read off the
merchant's own product page with the exact Cairo read time. Nothing is estimated: a spec the
page does not publish is written «مش منشورة على صفحة المنتج».

Also inserts a row per model into the matching price band of /prices/mobiles/index.html and
/prices/models/index.html (idempotent: a model already listed is skipped).

    python3 build/build-phones-brands.py [--apply]
"""
import glob, html, json, os, re, sys
from urllib.parse import quote_plus

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
TEMPLATE = os.path.join(ROOT, 'prices', 'mobiles', 'vivo-y05e-2b.html')
STORE_LABEL = '2B'
STORE_HOST = '2b.com.eg'

BANDS = [(15000, 'تحت 15 ألف'), (25000, 'من 15 لـ25 ألف'), (40000, 'من 25 لـ40 ألف'),
         (60000, 'من 40 لـ60 ألف'), (10 ** 9, 'فوق 60 ألف')]


def band_for(price):
    for limit, name in BANDS:
        if price < limit:
            return name
    return BANDS[-1][1]


def egp(n):
    return '{:,}'.format(int(n))


def load_records():
    files = sorted(glob.glob(os.path.join(ROOT, 'build', 'data', 'phones-brands-*.json')))
    if not files:
        sys.exit('no build/data/phones-brands-*.json')
    out = []
    for f in files:
        out.extend(json.load(open(f, encoding='utf-8')))
    return out


# Keys that only a phone publishes: a monitor has a screen size, a laptop has RAM, so
# neither of those makes a record a phone.
PHONE_SPEC_KEYS = ['الكاميرا الرئيسية', 'الكاميرا الاماميه', 'الشريحة', 'سعة الرامات',
                   'المساحة الداخلية', 'الرقائق (Chipset)']
SPEC_NOISE = ['اختار من الفئات', 'MPN', 'باركود', 'اسم الموديل', 'كود المنتج', 'SKU',
              'بلد المنشا', 'بلد الصناعة', 'تفاصيل أخرى', 'وصف المنتج', 'الوصف']


def generic_spec_rows(specs):
    """A non-phone product shows its own published specs, never a phone's field names."""
    rows, seen = [], set()
    for k, v in specs:
        if not v or k in SPEC_NOISE or k in seen:
            continue
        seen.add(k)
        if len(v) > 160:
            v = v[:157].rstrip() + '…'
        rows.append((k, v))
        if len(rows) == 8:
            break
    return rows or [('المواصفات', 'مش منشورة على صفحة المنتج')]


def spec_rows(specs):
    """2B spec key -> (label, value) in the order the price pages use."""
    src = dict(specs)
    if not any(k in src for k in PHONE_SPEC_KEYS):
        return generic_spec_rows(specs)
    want = [('الشاشة', ['حجم الشاشة']), ('المعالج', ['الرقائق (Chipset)', 'البروسيسور (CPU)']),
            ('الرام', ['سعة الرامات']), ('التخزين', ['المساحة الداخلية']),
            ('الكاميرا', ['الكاميرا الرئيسية']), ('الكاميرا الأمامية', ['الكاميرا الاماميه']),
            ('البطارية', ['البطاريه']), ('الشريحة', ['الشريحة']),
            ('النظام', ['اصدار نظام التشغيل', 'نظام التشغيل']), ('الضمان', ['الضمان'])]
    rows = []
    for label, keys in want:
        val = ''
        for k in keys:
            if src.get(k):
                val = src[k]
                break
        rows.append((label, val or 'مش منشورة على صفحة المنتج'))
    return rows


def build_page(rec, tpl, cfg=None):
    name, brand = rec['name'], rec['brand']
    price, old = rec['price'], rec.get('old')
    url = rec['url']
    img = rec['img']
    img_src = rec['img_source']
    date = rec['date']            # e.g. «14 ديسمبر 2026»
    clock = rec['clock']          # e.g. «1:30:19»
    half = rec['half']            # صباحاً / مساءً

    label = rec.get('store_label', STORE_LABEL)
    host = rec.get('store_host', STORE_HOST)
    desc = f'سعر {name} على {label} {egp(price)} جنيه، مقروء {date} مع المواصفات المنشورة وتاريخ قراءة السعر.'
    if old and old > rec.get('price', 0):
        pct = round((old - rec['price']) * 100.0 / old)
        old_html = (f' <span class="pold"><s>قبل الخصم {egp(old)} جنيه</s>'
                    f' · خصم {pct}%</span>')
    else:
        old_html = ''
    spec_html = ''.join(f'<tr><th>{html.escape(l)}</th><td>{html.escape(v)}</td></tr>'
                        for l, v in spec_rows(rec['specs']))

    h = tpl
    # 28 Dec: the note block and the category links under it belong to the phone this page was cut
    # from. On another section they survived and the page explained a phone instead of its own
    # product. Write the section's own line there instead.
    if cfg and cfg.get('note'):
        h = re.sub(r'<!-- note:start -->.*?<!-- note:end -->',
                   '<!-- note:start --><p class="sub">%s</p><!-- note:end -->'
                   % cfg['note'], h, count=1, flags=re.S)
        h = re.sub(r'<p>والسعر لوحده مش بيقولك يناسبك ولا لأ\..*?</p>',
                   '<p>المواصفات فوق منقولة من صفحة المنتج نفسها، وأي خانة مش منشورة مكتوب '
                   'جنبها إنها مش منشورة.</p>', h, count=1, flags=re.S)
    h = h.replace('<title>سعر فيفو Y05e، 4 جيجا رام، 64 جيجا في مصر | اشتري صح</title>',
                  f'<title>سعر {name} في مصر | اشتري صح</title>')
    h = h.replace('content="سعر فيفو Y05e، 4 جيجا رام، 64 جيجا على 2B 8,599 جنيه، مقروء 11 ديسمبر 2026 مع المواصفات المنشورة وتاريخ قراءة السعر."',
                  f'content="{desc}"')
    h = h.replace('https://ishtiri-sah.github.io/prices/mobiles/vivo-y05e-2b.html',
                  f'https://ishtiri-sah.github.io/prices/mobiles/{rec["slug"]}.html')
    h = h.replace('سعر فيفو Y05e، 4 جيجا رام، 64 جيجا في مصر | اشتري صح', f'سعر {name} في مصر | اشتري صح')
    h = h.replace('<a href="../../prices/">الأسعار</a> / موبايلات / فيفو Y05e، 4 جيجا رام، 64 جيجا',
                  f'<a href="../../prices/">الأسعار</a> / موبايلات / {name}')
    h = h.replace('<h1>سعر فيفو Y05e، 4 جيجا رام، 64 جيجا في مصر</h1>', f'<h1>سعر {name} في مصر</h1>')
    h = h.replace('بقلم محمود صلاح | آخر تحديث 11 ديسمبر 2026', f'بقلم محمود صلاح | آخر تحديث {date}')
    h = re.sub(r'(<p class="plab">السعر على )[^<]*(</p>)', lambda m: m.group(1) + label + m.group(2), h, count=1)
    # 28 Dec: this matched one hardcoded price string; when the template page's own price moved
    # (vivo 8,599 -> 12,099) the match stopped and every new page printed the template's number.
    h = re.sub(r'<p class="pnum">.*?</p>',
               lambda m: '<p class="pnum">%s جنيه%s</p>' % (egp(price), old_html), h, count=1)
    h = re.sub(r'<p class="psrc">.*?</p>',
               f'<p class="psrc">مقروء {date} الساعة {clock} {half} بتوقيت القاهرة، من صفحة المنتج على '
               f'<span class="mdl" dir="ltr" style="unicode-bidi:isolate;white-space:nowrap">{host}</span>. '
               'ده السعر المعروض على الصفحة في اللحظة دي، وممكن يتغيّر بعدها بدقايق.</p>', h, count=1)
    h = re.sub(r'<a class="pbtn" href="[^"]+"', f'<a class="pbtn" href="{url}"', h, count=1)
    h = re.sub(r'<p class="updline">.*?</p>',
               f'<p class="updline">آخر تحديث للصفحة: {date}، {clock} {half} بتوقيت القاهرة.</p>', h, count=1)
    h = re.sub(r'<p>فيفو Y05e، 4 جيجا رام، 64 جيجا سعره .*?</p>',
               f'<p>{name} سعره {egp(price)} جنيه على {label}، والسعر ده مقروء {date} الساعة {clock} {half}. '
               'والمواصفات تحت منقولة من صفحة المنتج نفسها، وأي خانة مش منشورة مكتوب جنبها إنها مش منشورة.</p>', h, count=1)
    h = re.sub(r'<img src="\.\./\.\./img/mobiles/[^"]+"[^>]*alt="[^"]*"',
               f'<img src="../../{img}" width="1000" height="1000" alt="صورة {name}"', h, count=1)
    h = re.sub(r'<figcaption.*?</figcaption>',
               f'<figcaption style="font-size:.85rem;color:#6b6b6b;margin-top:6px">صورة المنتج من صفحة المنتج على {label}. '
               f'<a href="{img_src}" target="_blank" rel="noopener">مصدر الصورة</a></figcaption>', h, count=1)
    h = re.sub(r'<table class="cmp(?: spec)?"><tbody>.*?</tbody></table>',
               f'<table class="cmp spec"><tbody>{spec_html}</tbody></table>', h, count=1)
    if rec.get('note'):
        h = re.sub(r'<!-- note:start -->.*?<!-- note:end -->',
                   '<!-- note:start --><p class="sub">%s</p><!-- note:end -->'
                   % (rec.get('note') or (cfg or {}).get('note') or ''), h, count=1, flags=re.S)
    if rec.get('store_line'):
        h = re.sub(r'(<p class="updline">.*?</p>)',
                   lambda m: m.group(1) + '\n<p class="note">' + rec['store_line'] + '</p>', h, count=1, flags=re.S)
    h = re.sub(r'"name": "فيفو Y05e، 4 جيجا رام، 64 جيجا"', f'"name": "{name}"', h)
    h = re.sub(r'"brand": \{"@type": "Brand", "name": "فيفو"\}', f'"brand": {{"@type": "Brand", "name": "{brand}"}}', h)
    h = re.sub(r'"price": "8599"', f'"price": "{price}"', h)
    h = h.replace('https://2b.com.eg/en/vivo-y05e-4gb-ram-64gb-teal.html', url)
    # the template's own product also sits in the schema image, in the Amazon search link and in
    # the meta description's price. Each one is a claim about this page, so each one is rebuilt
    # from the record: a page that names one product in its title and another in its schema, or
    # one price in its box and another in its meta, is the contradiction the gates exist for.
    h = re.sub(r'"image": "https://ishtiri-sah\.github\.io/img/[^"]*"',
               '"image": "https://ishtiri-sah.github.io/%s"' % img, h)
    h = re.sub(r'href="https://www\.amazon\.eg/s\?k=[^"]*"',
               lambda m: 'href="https://www.amazon.eg/s?k=' + quote_plus(name) + '"', h)
    h = re.sub(r'(<meta name="description" content=")([^"]*)(")',
               lambda m: m.group(1) + desc + m.group(3), h, count=1)
    h = re.sub(r'(<meta property="og:description" content=")[^"]*(")', lambda m: m.group(1) + desc + m.group(2), h, count=1)
    h = re.sub(r'(<meta name="twitter:description" content=")[^"]*(")', lambda m: m.group(1) + desc + m.group(2), h, count=1)
    # whatever still carries the template's own product name is bleed: og/twitter titles, the
    # schema name, the breadcrumb span. Sweep it before the page leaves the builder.
    h = h.replace('فيفو Y05e، 4 جيجا رام، 64 جيجا', name).replace('فيفو Y05e', name)
    return h


def insert_row(index_path, rec, kind, prefix=''):
    """kind='mobiles' -> 5-col row with a page link; kind='models' -> row with specs cell."""
    name, price = rec['name'], rec['price']
    band = band_for(price)
    h = open(index_path, encoding='utf-8').read()
    if rec['slug'] in h:
        return None
    # find the band heading then the first tbody after it
    m = re.search(r'<h2[^>]*>' + re.escape(band) + r'[^<]*</h2>(.*?)<tbody>(.*?)</tbody>', h, re.S)
    if not m:
        return f'band «{band}» not found in {os.path.basename(index_path)}'
    tbody = m.group(2)
    if kind == 'mobiles':
        row = (f'<tr><td><a href="{prefix}{rec["slug"]}.html">{name}</a></td><td>{STORE_LABEL}</td>'
               f'<td class="num">{egp(price)} جنيه</td><td>{rec["date"]}</td>'
               f'<td><a href="{prefix}{rec["slug"]}.html">السعر والمواصفات</a></td></tr>')
    else:
        specs = ' · '.join(v for _, v in spec_rows(rec['specs'])[:3])
        row = (f'<tr><td><a href="{prefix}{rec["slug"]}.html">{name}</a></td><td>{STORE_LABEL}</td>'
               f'<td>{specs}</td><td class="num">{egp(price)} جنيه</td><td>{rec["date"]}</td></tr>')
    # keep the band sorted by price
    rows = re.findall(r'<tr>.*?</tr>', tbody, re.S)
    prices = []
    for r in rows:
        pm = re.search(r'class="num">([\d,]+) جنيه', r)
        prices.append((int(pm.group(1).replace(',', '')) if pm else 10 ** 9, r))
    prices.append((price, row))
    prices.sort(key=lambda x: x[0])
    new_tbody = '\n' + ''.join(r for _, r in prices) + '\n'
    h = h[:m.start(2)] + new_tbody + h[m.end(2):]
    open(index_path, 'w', encoding='utf-8').write(h)
    return None


TEMPLATE_IDENTITY = ('vivo-y05e-2b', 'Y05e', 'فيفو Y05e', 'فيفو y05e')
TEMPLATE_SLUG = 'vivo-y05e-2b'


def template_bleed(rec, page):
    """The page template is a published product page. If a page built for another model still
    carries the template model's name or slug, the template leaked and the page is a lie about
    which product it describes. Return the marker found, or None."""
    if rec['slug'] == TEMPLATE_SLUG:
        return None
    for marker in TEMPLATE_IDENTITY:
        if marker in page:
            return marker
    return None


def self_test():
    fake = {'slug': 'some-other-phone', 'name': 'تست'}
    cases = [(fake, '<h1>فيفو Y05e</h1>', True),
             (fake, '<a href="vivo-y05e-2b.html">x</a>', True),
             (fake, '<h1>تكنو سبارك</h1>', False),
             ({'slug': TEMPLATE_SLUG}, '<h1>فيفو Y05e</h1>', False)]
    bad = 0
    for rec, page, want in cases:
        got = template_bleed(rec, page) is not None
        if got != want:
            bad += 1
            print('SELFTEST FAIL', rec['slug'], repr(page[:20]), 'want', want, 'got', got)
    print('self-test: %d cases, %d failures' % (len(cases), bad))
    return bad


def main():
    if '--self-test' in sys.argv:
        sys.exit(1 if self_test() else 0)
    tpl = open(TEMPLATE, encoding='utf-8').read()
    recs = load_records()
    print(f'records: {len(recs)}')
    problems = []
    for rec in recs:
        out = os.path.join(ROOT, 'prices', 'mobiles', rec['slug'] + '.html')
        page = build_page(rec, tpl)
        bleed = template_bleed(rec, page)
        if bleed:
            problems.append('%s: template bleed - the built page still carries %r' % (rec['slug'], bleed))
            print('REFUSED (template bleed) ' + os.path.relpath(out, ROOT))
            continue
        if APPLY:
            open(out, 'w', encoding='utf-8').write(page)
        print(('wrote ' if APPLY else 'would write ') + os.path.relpath(out, ROOT))
        for idx, kind, prefix in ((os.path.join(ROOT, 'prices', 'mobiles', 'index.html'), 'mobiles', ''),
                                  (os.path.join(ROOT, 'prices', 'models', 'index.html'), 'models', '../mobiles/')):
            if APPLY:
                err = insert_row(idx, rec, kind, prefix)
                if err:
                    problems.append(err)
    for p in problems:
        print('PROBLEM:', p)


if __name__ == '__main__':
    main()
