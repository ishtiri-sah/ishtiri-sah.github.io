#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A product the merchant has stopped stocking stays published.

The page still answers the search that finds it ("is this still sold?"), so it keeps its
last read price with its date, stays in the sitemap, and carries a plain notice at the
top saying it is not available right now. Removal is a decision for 30 days out, not for
the day the stock runs out.

Data: build/data/unavailable-now.json  — {"slug": {"since": "2026-12-17", "note": "..."}}
Run from the repo root: python3 build/mark-unavailable.py [--apply]
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'build', 'data', 'unavailable-now.json')
APPLY = '--apply' in sys.argv
MARK = '<!--unavailable-notice-->'


def notice(meta):
    """The headline says what actually happened: a delisted product is not «غير متوفر».

    meta: {'note': ..., 'headline': optional}. The headline defaults to the out-of-stock wording.
    """
    note = meta.get('note', 'المتجر مش عارضه للبيع')
    headline = meta.get('headline') or 'غير متوفر حاليًا'
    return (MARK + '<div class="unavail" style="border:2px solid #b45309;background:#fff7ed;'
            'border-radius:12px;padding:12px 14px;margin:10px 0 14px">'
            '<b style="color:#b45309">' + headline + '</b> — '
            + note +
            '. السعر اللي تحت هو آخر سعر مقروء من صفحة المنتج بتاريخه، مش سعر بيع دلوقتي.</div>')


def delisted_schema(s):
    """A delisted product's structured data must not offer a dead link.

    The Offer still carried the shop URL that now answers 404, with no availability field, so
    search engines read it as a live offer. Discontinued says what happened, and the dead URL goes.
    """
    def fix(m):
        try:
            obj = json.loads(m.group(1))
        except Exception:
            return m.group(0)
        if not isinstance(obj, dict) or obj.get('@type') != 'Product':
            return m.group(0)
        off = obj.get('offers')
        if isinstance(off, dict):
            off['availability'] = 'https://schema.org/Discontinued'
            off.pop('url', None)
        return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False) + '</script>'
    return re.sub(r'<script type="application/ld\+json">(.*?)</script>', fix, s, flags=re.S)


def strip(path):
    """Take a notice out when the JSON no longer lists the page: the JSON is the one source.

    Until 19 Dec this pass only added notices, so a page whose mark was withdrawn kept the
    notice in its HTML for ever and the next build copied it forward. A pass that writes a
    state has to be able to un-write it.
    """
    s = open(path, encoding='utf-8').read()
    i = s.find(MARK)
    if i < 0:
        return False
    j = s.find('</div>', i) + len('</div>')
    if APPLY:
        open(path, 'w', encoding='utf-8').write(s[:i] + s[j:].lstrip('\n'))
    return True


def neutral_box(s):
    """The price box on a product the shop stopped selling must not read as an offer.

    It was green, carried «قبل الخصم» and a «خصم 25%» badge, and said the price was «المعروض على
    الصفحة في اللحظة دي». None of that is true once the product is off the shelf: the discount
    belongs to a price nobody can pay. The read price and its date stay, in a neutral box, with
    the same link to the shop.
    """
    s = s.replace('<div class="pbx">',
                  '<div class="pbx" style="background:#f4f4f5;border-color:#d4d4d8">', 1)
    s = re.sub(r'\s*<span class="pold">.*?</span>', '', s, count=1, flags=re.S)
    s = s.replace('<p class="plab">السعر على', '<p class="plab">آخر سعر مقروء على', 1)
    s = s.replace('ده السعر المعروض على الصفحة في اللحظة دي، وممكن يتغيّر بعدها بدقايق.',
                  'ده آخر سعر قرأناه على صفحة المنتج، والمنتج مش معروض للبيع دلوقتي.', 1)
    return s


def out_of_stock_schema(s):
    """Structured data must agree with the page: an unavailable product is OutOfStock.

    The Offer carried a price and no availability, so a search engine read a live offer at that
    price while the page said the store had stopped selling it.
    """
    def add(m):
        block = m.group(0)
        if '"availability"' in block:
            # main, 23 Dec: a page that says «غير متوفر» cannot offer InStock. A stale InStock
            # is the same lie as a missing field, so it is replaced, not respected.
            block = re.sub(r'"availability"\s*:\s*"[^"]*"',
                           '"availability": "https://schema.org/OutOfStock"', block, count=1)
            return block
        return block.replace('"price"', '"availability": "https://schema.org/OutOfStock", "price"', 1)

    return re.sub(r'"@type"\s*:\s*"Offer".{0,400}?\}', add, s, flags=re.S)


def main():
    if not os.path.exists(DATA):
        print('no data file:', os.path.relpath(DATA, ROOT))
        return
    data = json.load(open(DATA, encoding='utf-8'))
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        slug = rel[len('prices/'):-len('.html')]
        if slug in data or rel.endswith('index.html'):
            continue
        if MARK in open(path, encoding='utf-8').read() and strip(path):
            print('notice removed:', slug)
    for slug, meta in data.items():
        path = os.path.join(ROOT, 'prices', slug + '.html')
        if not os.path.exists(path):
            print('missing page:', slug)
            continue
        s = open(path, encoding='utf-8').read()
        i = s.find(MARK)
        if i >= 0:
            j = s.find('</div>', i) + len('</div>')
            # drop the newline that came with the notice, so a re-run does not pile up blank lines
            k = i - 1 if i and s[i - 1] == '\n' else i
            s = s[:k] + s[j:]
        box = s.find('<div class="pbx"')
        if box < 0:
            print('no price box:', slug)
            continue
        s = s[:box] + notice(meta) + '\n' + s[box:]
        if meta.get('headline'):
            s = delisted_schema(s)
        else:
            s = out_of_stock_schema(s)
            s = neutral_box(s)
        if APPLY:
            open(path, 'w', encoding='utf-8').write(s)
        print(('marked ' if APPLY else 'would mark ') + slug)


if __name__ == '__main__':
    main()
