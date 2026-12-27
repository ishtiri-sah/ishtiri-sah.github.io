#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One definition of "when was this product's price read", used by every script that needs it.

Main, 23 Dec: the hub writer took the FIRST «مقروء» date on a product page and the hub gate took
the MAX, so the two disagreed on 17 hubs about a number that is supposed to be one fact. Two
implementations of one definition is the same fault as two dates on one line.

    product_read_date(text)  the read date of the price the page shows first — the current price
    is_live(text)            a product that is actually for sale
    hub_date(page, text)     the oldest read among the products a visitor can reach from the page

A product that is not for sale is left out of hub_date by design: its price is frozen, so
counting it would hold a hub's date at that day forever.
"""
import glob
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
          'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
NAMES = {v: k for k, v in MONTHS.items()}
READ = re.compile(r'(?:مقروء|مقروءة)[^0-9٠-٩]{0,40}(\d{1,2})\s+(' + '|'.join(MONTHS) + r')\s+(\d{4})')
PRICE = re.compile(r'[\d٠-٩][\d,٠-٩.]*\s*(?:ج\.م|جنيه)')
PNUM = re.compile(r'class="pnum"[^>]*>\s*([^<]*)')
STOCK = re.compile(r'<th>التوفر</th><td>\s*([^<]+?)\s*</td>')


def product_read_date(text):
    """The read date of the price the page puts first — the price the visitor is shown."""
    m = READ.search(text.translate(AR))
    if not m or m.group(2) not in MONTHS:
        return None
    return (int(m.group(3)), MONTHS[m.group(2)], int(m.group(1)))


def is_live(text):
    m = PNUM.search(text)
    if not m or not re.search(r'\d', m.group(1)):
        return False
    if '<div class="unavail"' in text:
        return False
    stock = STOCK.search(text)
    return bool(stock) and 'متوفر' in stock.group(1)


def label(date):
    return '%d %s %d' % (date[2], NAMES[date[1]], date[0])


def _products():
    """Every live product page that shows a price, with its read date.

    Keys are paths relative to the site root, the same form the hub scripts pass in, so a
    link resolved from a page matches a key: mixing absolute and relative paths here is what
    made every hub look like it listed no products at all.
    """
    out = {}
    for path in glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if os.path.basename(rel) == 'index.html':
            continue
        text = open(path, encoding='utf-8').read()
        if not PRICE.search(text) or not is_live(text):
            continue
        date = product_read_date(text)
        if date:
            out[rel] = date
    return out


def _linked(path, text, products):
    """The product pages this page links to, resolved through its own hrefs."""
    base = os.path.dirname(path)
    out = []
    for href in re.findall(r'href="([^"#?]+)"', text):
        if href.startswith(('http', '//')) or not href.endswith('.html'):
            continue
        target = os.path.normpath(os.path.join(base, href)).replace(os.sep, '/')
        if target in products:
            out.append(target)
    return out


SITEWIDE = ('prices/index.html', 'prices/all.html', 'sitemap.html')


def hub_date(path, text, products=None, sitewide=None):
    """Oldest read among the products a visitor can reach from this page.

    Shown and linked products first; the page's own folder is added as a wider net because a
    hub that shows fresh cards can still link down to an older product. The older of the two
    always wins: it can only under-claim freshness, never hide a stale price.
    """
    products = products if products is not None else _products()
    if sitewide is None:
        sitewide = path in SITEWIDE
    scope = _linked(path, text, products)
    folder = [q for q in products if q.startswith(os.path.dirname(path) + os.sep)]
    reachable = set(scope) | set(folder)
    if not reachable and sitewide:
        # only the site-wide indexes list every section; any other page that reaches no priced
        # product has nothing to date, and a date there would be a claim about nothing
        reachable = set(products)
    if not reachable:
        return None
    return min(products[q] for q in reachable)


def all_products():
    return _products()
