#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Make every section index say the number its own table proves.

A section index carried a title like «٩ موديلات من ٢٠,٩٩٩ جنيه» while the table under it listed
7 models starting at 21,999: the count and the price were written once and never followed the
table when a price was re-read. A reader who clicks that title lands on a page that contradicts
it, and a search result that promises a price the page does not show is worse than no number.

Everything here is computed from the page's own priced rows — the `class="num"` cells — and
written back into the title, the description, the social tags and the hub-depth prose block.
Idempotent: running it again changes nothing.

    python3 build/fix-index-claims.py [--apply]
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')  # + ٬ below: the Arabic thousands mark
NUMCELL = re.compile(r'class="num"[^>]*>\s*([\d,٠-٩]+)')
COUNT = re.compile(r'(\d+)(\s*)(موديلات|موديل|منتج)')
MINPRICE = re.compile(r'(من\s*)([\d,]+)(\s*جنيه)')
UPDLINE = re.compile(r'(\d+)(\s*منتج في القايمة)')
PROSE = re.compile(r'(\d+)(\s*موديل في القايمة، من\s*)([\d,]+)(\s*جنيه لـ)([\d,]+)(\s*جنيه)')
DIFF = re.compile(r'(الفرق بين أرخص واحد وأغلى واحد\s*)([\d,]+)(\s*جنيه)')
CHEAPEST = re.compile(r'(أرخصهم\s*)([\d,]+)(\s*جنيه)')
DEAREST = re.compile(r'(أغلاهم\s*)([\d,]+)(\s*جنيه)')
THPRICE = re.compile(r'(</th>|<th[^>]*>[^<]*?—\s*)([\d,]+)(\s*جنيه</th>)')
# the dual form carries no digit: «موديلين» can survive a table that dropped to one model
DUAL = re.compile(r'(موديلين|منتجين)')
RANGE = re.compile(r'(من\s*)([\d,]+)(\s*لـ)([\d,]+)(\s*جنيه)')


ROW = re.compile(r'<tr\b[^>]*>(.*?)</tr>', re.S)
LINK = re.compile(r'<a href="([^"#]+\.html)"')


def prices_of(text):
    """One price per product, not per row.

    A hub can show the same watch in the «متوفر» table and again under its price band: nine
    rows for five watches. The rows are the evidence, the product is the count.
    """
    flat = text.translate(AR).replace('\u066c', ',')
    seen, order, out = set(), [], []
    for row in ROW.findall(flat):
        lk = LINK.search(row)
        if not lk:
            continue          # a comparison row is not a product
        key = lk.group(1)
        if key in seen:
            continue
        seen.add(key)
        order.append(key)
        m = NUMCELL.search(row)
        if m:
            out.append(int(m.group(1).replace(',', '')))
    if order:
        return order, out
    vals = [int(v.replace(',', '')) for v in NUMCELL.findall(flat)]
    return vals, vals


def counted(n, word):
    """Arabic says two models as موديلين, not 2 موديلات."""
    if n == 2:
        return 'موديلين' if word.startswith('موديل') else word + 'ين'
    if 3 <= n <= 10:
        return '%d %s' % (n, word)
    return '%d %s' % (n, word.rstrip('ات') if word.endswith('ات') else word)


def fix_text(t, n, lo, hi=None):
    """Rewrite the count and the cheapest price wherever this page states them."""
    t = COUNT.sub(lambda m: counted(n, m.group(3)), t, count=1)
    t = DUAL.sub(lambda m: counted(n, 'موديل' if m.group(1) == 'موديلين' else 'منتج'), t, count=1)
    if n == 1:
        # one model has no range: «من 899 لـ1,999» on a page that shows 899 is a false promise
        t = RANGE.sub(lambda m: 'بسعر %s%s' % (format(lo, ','), m.group(5)), t, count=1)
    elif hi is not None:
        t = RANGE.sub(lambda m: '%s%s%s%s%s' % (m.group(1), format(lo, ','), m.group(3),
                                                format(hi, ','), m.group(5)), t, count=1)
    t = MINPRICE.sub(lambda m: '%s%s%s' % (m.group(1), format(lo, ','), m.group(3)), t, count=1)
    t = CHEAPEST.sub(lambda m: '%s%s%s' % (m.group(1), format(lo, ','), m.group(3)), t, count=1)
    if hi is not None:
        t = DEAREST.sub(lambda m: '%s%s%s' % (m.group(1), format(hi, ','), m.group(3)), t, count=1)
    return t


def fix_page(path):
    text = open(path, encoding='utf-8').read()
    products, prices = prices_of(text)
    if not prices:
        return None
    # the count is the products the page lists; the prices are the ones it can prove
    n, lo, hi = len(products), min(prices), max(prices)
    out = text

    # <title>, <meta description>, social tags — the lines a search result shows
    def tag(m):
        return m.group(1) + fix_text(m.group(2), n, lo, hi) + m.group(3)
    out = re.sub(r'(<title>)(.*?)(</title>)', tag, out, count=1, flags=re.S)
    out = re.sub(r'(<meta name="description" content=")([^"]*)(")', tag, out, count=1)
    out = re.sub(r'(<meta property="og:title" content=")([^"]*)(")', tag, out, count=1)
    out = re.sub(r'(<meta property="og:description" content=")([^"]*)(")', tag, out, count=1)
    out = re.sub(r'(<meta name="twitter:title" content=")([^"]*)(")', tag, out, count=1)
    out = re.sub(r'(<meta name="twitter:description" content=")([^"]*)(")', tag, out, count=1)

    # the table's own counter and the hub-depth prose
    out = UPDLINE.sub(lambda m: '%d%s' % (n, m.group(2)), out, count=1)
    out = PROSE.sub(lambda m: '%d%s%s%s%s%s' % (n, m.group(2), format(lo, ','), m.group(4),
                                                format(hi, ','), m.group(6)), out, count=1)
    out = DIFF.sub(lambda m: '%s%s%s' % (m.group(1), format(hi - lo, ','), m.group(3)), out, count=1)

    # the cheapest/dearest comparison header: first th carries the cheapest, second the dearest
    heads = list(THPRICE.finditer(out))
    if len(heads) >= 2:
        out = out[:heads[0].start(2)] + format(lo, ',') + out[heads[0].end(2):]
        heads = list(THPRICE.finditer(out))
        out = out[:heads[1].start(2)] + format(hi, ',') + out[heads[1].end(2):]

    if out == text:
        return dict(n=n, lo=lo, changed=False)
    if APPLY:
        open(path, 'w', encoding='utf-8').write(out)
    return dict(n=n, lo=lo, changed=True)


def main():
    changed = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', 'index.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.startswith('prices/brands') or rel == 'prices/models/index.html':
            continue
        r = fix_page(path)
        if not r:
            continue
        if r['changed']:
            changed += 1
            print('%-42s %d موديل · أرخص %s جنيه%s'
                  % (rel, r['n'], format(r['lo'], ','), '' if APPLY else ' [dry]'))
    print('%d section indexes changed' % changed)


if __name__ == '__main__':
    main()
