#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fail the build when the structured data publishes a price the visitor cannot see.

Three faults, all of them shipped at least once:

  1. an Offer carries a price while the page hides it — the visitor reads
     «السعر بيتحدّث» or «السعر مش منشور دلوقتي» and Google is told 49,999.
  2. a page shows a number in its price box and, in the line under it, says the
     price is not published. One of the two is wrong, and the reader cannot tell
     which.
  3. an Offer says InStock on a page whose price is hidden: availability is a
     claim about a shop, and a page that cannot show the price cannot back it.

The rule this enforces: a price either shows on the page with the date it was
read, or it is absent — from the page and from the schema alike.

  4. the Product name and the page title name different products: when the title
     carries a model code (A36, C75, SMS6ECI83T) the Product name has to carry it
     too. This is how four /prices/models/ pages ended up publishing a Realme C75
     under a Samsung title.

  5. one page carries one Product. Two Product blocks means the page publishes
     two products, and Google picks one of them.
  6. the last BreadcrumbList item has to name the page's own product: a trail
     whose last crumb is another product tells Google this page is a child of it.

  7. a raneen page may not hide its price. The store renders its price in the
     browser, so a page whose HTML carries no price is not evidence that there is
     none: it has to be read in a browser and the price written, not shipped with
     «السعر بيتحدّث». One page shipped that way and the store was selling at 449.

  8. a page that publishes a price may not say in its meta description that the
     price is not published. The meta is what Google and every share card show, and
     the MK10 page kept «مش منشور دلوقتي» there after the price box got 449.

  9. the price in the meta description is the price in the box, and the date beside
     it is the read date. A page built from a template kept the template's 8,599 in
     its meta while the box said 26,049: the search result quoted a price the page
     does not show.

    python3 build/check-schema-price-parity.py [--report]
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PNUM = re.compile(r'<p class="pnum"[^>]*>(.*?)</p>', re.S)
PSRC = re.compile(r'<p class="psrc"[^>]*>(.*?)</p>', re.S)
LD = re.compile(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', re.S)
HIDDEN_WORDS = ('السعر مش منشور', 'السعر بيتحدّث', 'السعر غير معروض', 'شوفه على المتجر')
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
CODE = re.compile(r'\b[A-Z]{1,4}-?\d{2,4}[A-Z]{0,2}\b')
NOT_A_MODEL = {'5G', '4G', '3G', '2G', '12W', '20W', '25W', '30W', '35W', '45W', '65W', '67W'}
TITLE = re.compile(r'<title>(.*?)</title>', re.S)


def codes(text):
    return set(c.upper() for c in CODE.findall(text.translate(AR))) - NOT_A_MODEL


def strip(t):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', t)).strip()


def offers(html):
    out = []
    for m in LD.finditer(html):
        try:
            data = json.loads(m.group(1))
        except Exception:
            continue

        def walk(o):
            if isinstance(o, dict):
                if o.get('@type') == 'Offer':
                    out.append(o)
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(data)
    return out


def main():
    faults = []
    checked = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        html = open(path, encoding='utf-8', errors='replace').read()
        rel = os.path.relpath(path, ROOT)
        pnum = PNUM.search(html)
        psrc = strip(PSRC.search(html).group(1)) if PSRC.search(html) else ''
        shows_number = bool(pnum and re.search(r'\d', strip(pnum.group(1))))
        if not shows_number:
            # a model page prints its prices in a store table, not in a pnum box
            shows_number = bool(re.search(r'<td class="num"[^>]*>[\d,]+ جنيه', html))
        claims_hidden = ('data-stale="1"' in html) or any(w in psrc for w in HIDDEN_WORDS) \
            or any(w in html for w in ('السعر مش منشور', 'السعر بيتحدّث'))
        title = TITLE.search(html)
        title_codes = codes(title.group(1)) if title else set()
        blocks = []
        for m in LD.finditer(html):
            try:
                blocks.append(json.loads(m.group(1)))
            except Exception:
                blocks.append(None)
        products = [b for b in blocks if isinstance(b, dict) and b.get('@type') == 'Product']
        if len(products) > 1:
            faults.append('%s: %d Product blocks on one page' % (rel, len(products)))
        crumbs = [b for b in blocks if isinstance(b, dict) and b.get('@type') == 'BreadcrumbList']
        if crumbs and products:
            items = crumbs[0].get('itemListElement') or []
            last = items[-1] if items else None
            last_name = (last or {}).get('name') or ''
            prod_name = products[0].get('name') or ''
            lc, pc = codes(last_name), (title_codes or codes(prod_name))
            if pc and not (lc & pc):
                faults.append('%s: the last breadcrumb «%s» does not carry the model the title names (%s)'
                              % (rel, last_name[:40], ', '.join(sorted(pc))))
        marked_unavailable = bool(re.search(r'class="unavail"|data-delisted', html))
        if shows_number:
            box = re.search(r'<p class="pnum"[^>]*>\s*([\d,]+)', html)
            box_n = box.group(1) if box else ''
            read = re.search(r'مقروء\s*(\d{1,2}\s+\S+\s+\d{4})', html)
            for m in re.finditer(r'<meta (?:name|property)="(?:description|og:description|twitter:description)" content="([^"]*)"', html):
                meta_price = re.search(r'([\d,]+)\s*جنيه', m.group(1))
                if meta_price and box_n and meta_price.group(1) != box_n:
                    faults.append('%s: the meta description says %s جنيه, the price box says %s'
                                  % (rel, meta_price.group(1), box_n))
                    break
                meta_date = re.search(r'مقروء\s*(\d{1,2}\s+\S+\s+\d{4})', m.group(1))
                if meta_date and read and meta_date.group(1) != read.group(1):
                    faults.append('%s: the meta description says مقروء %s, the page read is %s'
                                  % (rel, meta_date.group(1), read.group(1)))
                    break
            for m in re.finditer(r'<meta (?:name|property)="(?:description|og:description|twitter:description)" content="([^"]*)"', html):
                if 'مش منشور' in m.group(1):
                    faults.append('%s: the meta description says the price is not published while the page shows one' % rel)
                    break
        if ('raneen.com' in html and (claims_hidden or not shows_number) and pnum
                and not marked_unavailable):
            faults.append('%s: a raneen page may not ship with the price hidden — read it in a browser'
                          % rel)
        offs = offers(html)
        for m in LD.finditer(html):
            try:
                data = json.loads(m.group(1))
            except Exception:
                continue
            if not isinstance(data, dict) or data.get('@type') != 'Product':
                continue
            name = data.get('name') or ''
            if title_codes and not (codes(name) & title_codes):
                faults.append('%s: Product name «%s» does not carry the model the title names (%s)'
                              % (rel, name[:40], ', '.join(sorted(title_codes))))
        if not offs and not pnum:
            continue
        checked += 1
        if claims_hidden and shows_number:
            faults.append('%s: the price box shows a number while the page says the price is not published' % rel)
        if (claims_hidden or not shows_number):
            for o in offs:
                if o.get('price'):
                    faults.append('%s: Offer publishes %s while the page hides the price'
                                  % (rel, o.get('price')))
                    break
            for o in offs:
                if str(o.get('availability', '')).endswith('InStock'):
                    faults.append('%s: Offer says InStock while the page hides the price' % rel)
                    break
    print('schema-price parity: %d fault(s) across %d page(s)' % (len(faults), checked))
    for f in faults:
        print('  ' + f)
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
