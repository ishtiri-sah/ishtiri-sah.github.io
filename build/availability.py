#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One definition of «is this product on sale», and the one wording that says it is not.

Main, 23 Dec: the read said out of stock and the page still offered the product with a live link.
The read was right and the gate was right; the page was wrong. Two writers carried that state —
mark-unavailable.py for prices/ pages, nothing at all for the cards inside a guide — so the same
defect sat unfixed on c41, c55, c57 and c07.

Everything here takes the state from one place: the newest read per source in
build/data/price-history.jsonl. The wording lives here too, so a card in a guide and a prices/
page say the same sentence in the same box.
"""
import json
import os
import re

# Every store a guide may quote. The writer that marks an out-of-stock card and the gate that
# checks it must read the same list, or the gate reports a box the writer was told not to write.
SHOP = re.compile(r'https://(?:www\.)?(?:2b\.com\.eg|samsung\.com|btech\.com|fresh\.com\.eg'
                  r'|raneen\.com)/[^"\s<]+')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
MARK = '<!--unavailable-notice-->'


def newest_by_source(log=LOG):
    """{source url: the newest read of it}, whatever that read said."""
    best = {}
    with open(log, encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            try:
                o = json.loads(line)
            except ValueError:
                continue
            src = (o.get('source') or '').strip()
            if not src.startswith('http'):
                continue
            if (o.get('read_at') or '') > (best.get(src, {}).get('read_at') or ''):
                best[src] = o
    return best


DELISTED = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'delisted.json')


def delisted():
    """{url: record} for products we confirmed the store no longer has a page for.

    Main, 24 Dec: c28 and c73 compared products btech had removed, passed all 108 gates, and
    offered a live price. A page that is gone is not "out of stock", so it gets its own file and
    its own wording - and the writer and the gate read this one file.
    """
    try:
        d = json.load(open(DELISTED, encoding='utf-8'))
    except Exception:
        return {}
    return {k: v for k, v in d.items() if not k.startswith('_')}


# main, 31 Dec: a guide can quote a store page this site has no product page for. That read has no
# page to live on in price-history, so it lives here, keyed by the store url the card carries — the
# same key the guide writer matches on. Without it c03 offered a product 2B had stopped selling.
STORE_STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'store-out-of-stock.json')


def store_state():
    try:
        d = json.load(open(STORE_STATE, encoding='utf-8'))
    except Exception:
        return {}
    return {k: v for k, v in d.items() if not k.startswith('_')}


def out_of_stock(newest=None):
    """{source url: read} for every product whose newest read came back out of stock."""
    newest = newest if newest is not None else newest_by_source()
    dead = {s: r for s, r in newest.items() if (r.get('available') or '') == 'out_of_stock'}
    for url, rec in store_state().items():
        dead.setdefault(url, {'available': 'out_of_stock', 'note': rec.get('note', ''),
                              'read_at': rec.get('read_at', '')})
    for url, rec in delisted().items():
        dead.setdefault(url, {'available': 'delisted', 'note': rec.get('why', ''),
                              'read_at': rec.get('checked', '')})
    return dead


def notice(meta, src=None):
    """The headline says what actually happened: a delisted product is not «غير متوفر».

    meta: {'note': ..., 'headline': optional}. The headline defaults to the out-of-stock wording.
    src: the store page this box is about. Carried as an attribute so a later pass can take the
    box away again when the product comes back — a pass that writes a state must be able to
    un-write it.
    """
    note = meta.get('note', 'المتجر مش عارضه للبيع')
    headline = meta.get('headline') or 'غير متوفر حاليًا'
    attr = ' data-src="%s"' % src if src else ''
    return (MARK + '<div class="unavail"%s style="border:2px solid #b45309;background:#fff7ed;'
            'border-radius:12px;padding:12px 14px;margin:10px 0 14px">'
            '<b style="color:#b45309">' % attr + headline + '</b> — '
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
        elif off is None:
            # a delisted product often has no offers object left at all (the shop URL was
            # dropped). Silence is not "no offer": it reads as a live product, so the state
            # has to be stated explicitly (check-delisted, 25 Dec)
            obj['offers'] = {'@type': 'Offer',
                             'availability': 'https://schema.org/Discontinued'}
        return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False) + '</script>'
    return re.sub(r'<script type="application/ld\+json">(.*?)</script>', fix, s, flags=re.S)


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


def neutral_priceline(s):
    """A guide card's price line on a product the shop stopped selling.

    The card carried a struck-through «was» price, a «خصم 29%» badge and a stamp saying «الرقم
    الكبير هو اللي المشتري بيدفعه». Once the product is off the shelf the discount belongs to a
    price nobody can pay. The read price and its date stay; the offer language goes.
    """
    s = re.sub(r'<span class="was">.*?</span>', '', s, count=1, flags=re.S)
    s = re.sub(r'<span class="disc-ar">.*?</span>', '', s, count=1, flags=re.S)
    s = s.replace('والرقم الكبير هو اللي المشتري بيدفعه',
                  'والمنتج مش معروض للبيع دلوقتي')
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
