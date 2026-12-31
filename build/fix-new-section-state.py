#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Put the recorded state of a freshly built section on its pages.

build-price-section.py clones the price page template, and the template is an out-of-stock
page with its own product's numbers in it. This writes what the record actually says onto each
page: the price and the old price, the store line and its state, the availability row, the
schema, the stock notice (only when the store is not selling it), the price-history line, and
the photo (the store's own file when it downloaded, the store's URL when it did not).

    python3 build/fix-new-section-state.py --section dishwashers [--apply]
"""
import html as H
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv


def arg(n):
    for i, a in enumerate(sys.argv):
        if a == n and i + 1 < len(sys.argv):
            return sys.argv[i + 1]


def egp(n):
    # main, 31 Dec: a store's strikethrough price arrived with piasters (11,748.75) and the page
    # printed them, so the page carried a price no store quotes and the section gate read the
    # decimal tail as a second price. A pound price on a page is a whole pound.
    return '{:,}'.format(int(round(float(n))))


NOTE = ('<div class="unavail" style="border:2px solid #b45309;background:#fff7ed;border-radius:12px;'
        'padding:12px 14px;margin:10px 0 14px"><b style="color:#b45309">غير متوفر حاليًا</b> — '
        'المتجر مش عارضه للبيع. آخر سعر مقروء %s جنيه بتاريخ %s، الساعة %s %s بتوقيت القاهرة، '
        'ومش سعر بيع دلوقتي.</div>')


def main():
    section = arg('--section')
    only = arg('--slug')
    data = json.load(open(os.path.join(ROOT, 'build', 'data', 'section-%s.json' % section), encoding='utf-8'))
    changed = 0
    for rec in data:
        if only and rec.get('slug') != only:
            continue
        p = os.path.join(ROOT, 'prices', section, rec['slug'] + '.html')
        s = open(p, encoding='utf-8').read()
        orig = s
        price, old = egp(rec['price']), rec.get('old')
        label, host = rec.get('store_label', '2B'), rec.get('store_host', '2b.com.eg')
        # a section record that never says whether the store has it was read as in stock when the
        # page was built; absence of the field is not evidence that it went out of stock.
        rec.setdefault('avail', True)
        state = 'متوفر وقت القراءة' if rec['avail'] else 'مش متوفر وقت القراءة'
        clock = rec['clock']
        # 1. the price box
        pold = ''
        if old and old > rec['price']:
            pct = round((old - rec['price']) * 100.0 / old)
            pold = (' <span class="pold"><s>قبل الخصم %s جنيه</s> · خصم %d%%</span>' % (egp(old), pct))
        # main, 31 Dec: 189 pages showed a store price with no way to reach the product — the box
        # was written here without the button, and only a CDN image linked to the store. A price
        # with no exit is a dead end for the reader, so the button is part of the box now, and a
        # record with no product URL does not publish a price at all.
        url = (rec.get('url') or '').strip()
        btn = ('<a class="pbtn" href="%s" target="_blank" rel="noopener">شوف المنتج على %s</a>'
               % (H.escape(url), label)) if url else ''
        if rec['avail'] and not url:
            box = ('<div class="pbx" style="background:#f4f4f5;border-color:#d4d4d8">'
                   '<p class="plab">السعر على %s مش متاح دلوقتي</p>'
                   '<p class="psrc">السعر مقروء %s الساعة %s %s من صفحة المنتج على %s، بس مفيش لينك '
                   'للمنتج في الداتا، فمبنعرضش رقم من غير مخرج.</p></div>'
                   % (label, rec['date'], clock, rec['half'], host))
        elif rec['avail']:
            box = ('<div class="pbx"><p class="plab">السعر على %s</p><p class="pnum">%s جنيه%s</p>'
                   '<p class="psrc">%s · %s جنيه · %s · مقروء %s الساعة %s %s بتوقيت القاهرة، من صفحة '
                   'المنتج على <span class="mdl" dir="ltr" style="unicode-bidi:isolate;white-space:nowrap">%s</span>. '
                   'ده السعر المعروض على الصفحة في اللحظة دي، وممكن يتغيّر بعدها بدقايق.</p>%s</div>'
                   % (label, price, pold, label, price, state, rec['date'], clock, rec['half'], host, btn))
        else:
            box = ('<div class="pbx" style="background:#f4f4f5;border-color:#d4d4d8"><p class="plab">آخر سعر مقروء على %s</p>'
                   '<p class="pnum">%s جنيه%s</p>'
                   '<p class="psrc">%s · %s جنيه · %s · مقروء %s الساعة %s %s بتوقيت القاهرة، من صفحة '
                   'المنتج على <span class="mdl" dir="ltr" style="unicode-bidi:isolate;white-space:nowrap">%s</span>. '
                   'ده آخر سعر ظهر على الصفحة، مش سعر بيع دلوقتي.</p>%s</div>'
                   % (label, price, pold, label, price, state, rec['date'], clock, rec['half'], host, btn))
        s = re.sub(r'<div class="pbx"[^>]*>.*?</div>', box, s, count=1, flags=re.S)
        # 2. the stock notice
        # 28 Dec: a page that was out of stock and is back in stock kept its notice, because the
        # removal only matched the marker comment and the notice itself has no marker.
        s = re.sub(r'<!--unavailable-notice-->', '', s)
        s = re.sub(r'<div class="unavail"[^>]*>.*?</div>', '', s, count=1, flags=re.S)
        if not rec['avail']:
            s = s.replace('<div class="pbx"', NOTE % (price, rec['date'], clock, rec['half']) + '<div class="pbx"', 1)
        # 3. the availability row and the specs table
        rows = ['<tr><th>التوفر</th><td>%s</td></tr>' % ('متوفر' if rec['avail'] else 'مش متوفر')]
        for k, v in rec['specs'][:9]:
            rows.append('<tr><th>%s</th><td>%s</td></tr>' % (H.escape(k), H.escape(v)))
        s = re.sub(r'<table class="cmp(?: spec)?"><tbody>.*?</tbody></table>',
                   '<table class="cmp spec"><tbody>' + ''.join(rows) + '</tbody></table>', s, count=1, flags=re.S)
        # 4. schema
        # 28 Dec: this only ever moved OutOfStock -> InStock, and never touched the schema price,
        # so a page rebuilt from the phone template kept the template's number in its json-ld.
        s = re.sub(r'"availability":\s*"https://schema\.org/[A-Za-z]+"',
                   '"availability": "https://schema.org/%s"' % ('InStock' if rec['avail'] else 'OutOfStock'),
                   s, count=1)
        s = re.sub(r'("price":\s*"?)[0-9.]+("?)', lambda m: m.group(1) + str(rec['price']) + m.group(2), s, count=1)
        # 5. price history: one read is the whole history on a page that was just built
        s = re.sub(r'<!--history:start-->.*?<!--history:end-->',
                   '<!--history:start--><div class="sec-h"><h2>تاريخ السعر</h2></div><p>آخر قراية: '
                   '<b>%s جنيه</b> في %s. الصفحة دي بدأت بقراية واحدة، وكل قراية جديدة بتتضاف عليها بتاريخها.'
                   '</p><!--history:end-->' % (price, rec['date']), s, count=1, flags=re.S)
        # 6. the photo
        local = os.path.join(ROOT, rec['img'])
        src = '../../' + rec['img'] if os.path.exists(local) else rec['img_source']
        s = re.sub(r'<img src="[^"]*" width="1000" height="1000" alt="[^"]*"',
                   '<img src="%s" width="1000" height="1000" alt="صورة %s"' % (src, H.escape(rec['name'])), s, count=1)
        if s != orig:
            changed += 1
            if APPLY:
                open(p, 'w', encoding='utf-8').write(s)
    print('%s: %d of %d pages %s' % (section, changed, len(data), 'written' if APPLY else 'would change'))


if __name__ == '__main__':
    main()
