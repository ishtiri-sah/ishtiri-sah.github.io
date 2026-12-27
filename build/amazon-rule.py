#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The rule the user decided on 27 Dec: a page that shows a price carries no Amazon link.

Amazon's own Operating Policies allow a price on the page only when Amazon serves it or when it
comes from the PA API. Our prices are read from other Egyptian stores, and 1,229 pages showed one
of those prices next to a tagged Amazon link — a comparison, in Amazon's words, without Amazon's
price in it. The user chose: keep the price with the shop it was read from, drop the Amazon link.

So the site's rule is one line, and both the writer and the gate ask this module for it:

    a page that prints a price may not carry an Amazon affiliate link

A page with no price keeps its Amazon block (nothing to compare), and the one exception the user
named — a price whose source has no link to offer — keeps the Amazon link and loses the price.
"""
import re

TAG = 'ishtirisah-21'
START = '<!-- amz:start -->'
END = '<!-- amz:end -->'

AMZ_LINK = re.compile(r'<a\b[^>]*href="https?://(?:www\.)?amazon\.[a-z.]+/[^"]*tag=' + TAG + r'[^"]*"[^>]*>.*?</a>',
                      re.S | re.I)
AMZ_ANY = re.compile(r'https?://(?:www\.)?amazon\.[a-z.]+/[^"\'\s<>]*tag=' + TAG + r'[^"\'\s<>]*')
PRICE = re.compile(r'<p class="pnum"[^>]*>(.*?)</p>', re.S)
# a listing page shows its prices in the table, not in a pnum block: 5g.html and under-15k.html
# were the last two pages carrying an Amazon link beside a table of prices (27 Dec)
NUMCELL = re.compile(r'<td class="num"[^>]*>\s*[\d,]{2,}\s*جنيه')
# any price the reader can see: a comparison page prints it in the card ("<b>3,500 ج.م</b>"),
# a listing page in a line under the model, a product page in the pnum block. main, 27 Dec: the
# comparison pages show store prices beside Amazon cards, so they are the same case.
PRICE_TEXT = re.compile(r'[\d,]{2,}\s*(?:جنيه|ج\.م)')
PBUTTON = re.compile(r'<a class="pbtn"[^>]*href="(https?://[^"]+)"')
# a shop page the reader can buy from. An image link to the shop's CDN is not one: those pages
# printed a price with no way to reach the product at all (218 of them on 27 Dec).
STORE_ANCHOR = re.compile(r'<a\b[^>]*href="(https?://[^"]*(?:2b\.com\.eg|raneen\.com|btech\.com|'
                          r'samsung\.com|lg\.com|xiaomi\.com|hp\.com|lenovo\.com|anker\.com|'
                          r'jumia\.com\.eg|midea|zanussi|ariston|philips|braun|kenwood|delonghi|'
                          r'tefal|sokany|mienta|carrefour)[^"]*)"', re.I)
IMAGE = re.compile(r'(\.jpe?g|\.png|\.webp|\.gif|/media/)', re.I)


def has_pnum(text):
    """True when the page has a price block of its own (a product page, priced or withdrawn)."""
    return bool(PRICE.search(text))


def has_price(text):
    """True when the page prints a price: a pnum block that holds a digit, or a price table."""
    if NUMCELL.search(text) or PRICE_TEXT.search(text):
        return True
    m = PRICE.search(text)
    if not m:
        return False
    # the price may sit inside a span (a struck-through old price, a currency mark): read the
    # text of the block, not its first text node, or 25 priced pages look price-less
    return bool(re.search(r'\d', re.sub(r'<[^>]+>', '', m.group(1))))


def has_amazon(text):
    return bool(AMZ_ANY.search(text))


def store_href(text):
    """The shop link the price points at, when the page has one the reader can use."""
    m = PBUTTON.search(text)
    if m:
        return m.group(1)
    for a in STORE_ANCHOR.finditer(text):
        if not IMAGE.search(a.group(1)):
            return a.group(1)
    return None


def strip(text):
    """The page without its Amazon block and without any tagged Amazon anchor left behind."""
    # a block that stood on its own line takes the line with it: leaving the empty line is a
    # blank line the page did not have, and the build refuses to grow blank lines (27 Dec)
    out = re.sub(r'(?ms)^[ \t]*' + re.escape(START) + r'.*?' + re.escape(END) + r'[ \t]*\n', '',
                 text)
    out = re.sub(re.escape(START) + r'.*?' + re.escape(END), '', out, flags=re.S)
    out = AMZ_LINK.sub('', out)
    # a removed block leaves the line it stood on empty; the site has no blank runs, and the
    # gate that proves it compares against HEAD, so the strip tidies what it took out
    out = re.sub(r'\n{3,}', '\n\n', out)
    return out


def amazon_urls(text):
    return AMZ_ANY.findall(text)
