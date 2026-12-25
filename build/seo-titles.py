#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rewrite a page's title and description from facts already on the page.

The title leads with what people actually type ("سعر <model> في مصر") and then gives one reason
to click: the price and the day it was read. Nothing is invented: the price, store and date are
read out of the page itself.

    python3 build/seo-titles.py prices/x.html [more] [--apply]
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
BRAND = ' | اشتري صح'


def facts(html):
    flat = html.translate(AR)
    h1 = re.search(r'<h1[^>]*>(.*?)</h1>', html, re.S)
    name = re.sub(r'<[^>]+>', ' ', h1.group(1)).strip() if h1 else ''
    name = re.sub(r'\s+', ' ', name)
    price = re.search(r'([\d,]{3,})\s*جنيه', flat)
    date = re.search(r'مقروء(?:ة)?\s*(?:في)?\s*(\d{1,2}\s+\S+\s+\d{4})', flat)
    store = re.search(r'(2B|B\.TECH|سامسونج مصر|رنين|جوميا)', flat)
    return name, (price.group(1) if price else ''), (date.group(1) if date else ''), \
        (store.group(1) if store else '')


def hub(html):
    """Count, cheapest and dearest for a section hub, read off its own page."""
    flat = html.translate(AR)
    # the count and the two prices are counted off the table itself: the page's own summary line
    # went stale the moment a row moved, and a title that repeats it promises the wrong number
    cheap = re.search(r'أرخص موديل:[^<]*?([\d,]{3,})\s*جنيه', flat)
    dear = re.search(r'أغلى موديل:[^<]*?([\d,]{3,})\s*جنيه', flat)
    rows = [r for r in re.findall(r'<tr[^>]*>(.*?)</tr>', flat, re.S) if 'جنيه' in r]
    if rows and cheap and dear:
        return str(len(rows)), cheap.group(1), dear.group(1)
    prices = []
    for r in re.findall(r'<tr>(.*?)</tr>', flat, re.S):
        cells = re.sub(r'<[^>]+>', ' ', r)
        prices += [int(x.replace(',', '')) for x in re.findall(r'([\d,]{3,})\s*جنيه', cells)]
    if len(prices) < 3:
        return None
    return str(len(prices)), '{:,}'.format(min(prices)), '{:,}'.format(max(prices))


def fit(title, brand=BRAND):
    """Drop the brand suffix when it would push the readable part past what Google shows."""
    if len(title) > 60 and title.endswith(brand):
        return title[:-len(brand)]
    return title


def plural(n):
    """Arabic counting: 1 موديل، 2 موديلين، 3-10 موديلات، 11+ موديلًا."""
    n = int(n)
    if n == 1:
        return 'موديل واحد'
    if n == 2:
        return 'موديلين'
    if 3 <= n <= 10:
        return '%d موديلات' % n
    return '%d موديلًا' % n


def main():
    pages = [a for a in sys.argv[1:] if not a.startswith('--')]
    apply = '--apply' in sys.argv
    hubs = '--hubs' in sys.argv
    for rel in pages:
        path = os.path.join(ROOT, rel)
        html = open(path, encoding='utf-8').read()
        if hubs:
            got = hub(html)
            lead = re.search(r'<h1[^>]*>(.*?)</h1>', html, re.S)
            lead = re.sub(r'<[^>]+>', ' ', lead.group(1)).strip() if lead else ''
            if not got or not lead:
                print('%-58s skipped (no numbers)' % rel)
                continue
            n, cheap, dear = got
            title = fit('%s: %s من %s جنيه%s' % (lead, plural(n), cheap, BRAND))
            desc = '%s، كل واحد بسعره وتاريخ قراءته من صفحة المتجر. أرخصهم %s جنيه وأغلاهم %s جنيه.' % (
                plural(n), cheap, dear)
            old_t = re.search(r'<title>(.*?)</title>', html, re.S)
            new = re.sub(r'<title>.*?</title>', lambda m: '<title>%s</title>' % title, html, count=1, flags=re.S)
            new = re.sub(r'(<meta name="description" content=")[^"]*(")', lambda m: m.group(1) + desc + m.group(2), new, count=1)
            print('== %s\n   OLD: %s\n   NEW: %s  [%d chars]' % (rel, old_t.group(1).strip() if old_t else '', title, len(title)))
            if apply and new != html:
                open(path, 'w', encoding='utf-8').write(new)
            continue
        name, price, date, store = facts(html)
        if not (name and price and date):
            print('%-58s skipped (no name/price/date)' % rel)
            continue
        # the h1 already reads like the query ("سعر <model> في مصر"); add the click reason
        # no date in the title: it eats the characters Google shows before truncating
        title = fit('%s %s جنيه%s' % (name, price, BRAND))
        desc = '%s بـ%s جنيه%s، والسعر مقروء %s. المواصفات من صفحة الشركة والسعر من صفحة المتجر.' % (
            name, price, (' على ' + store) if store else '', date)
        old_t = re.search(r'<title>(.*?)</title>', html, re.S)
        new = re.sub(r'<title>.*?</title>', lambda m: '<title>%s</title>' % title, html, count=1, flags=re.S)
        new = re.sub(r'(<meta name="description" content=")[^"]*(")',
                     lambda m: m.group(1) + desc + m.group(2), new, count=1)
        print('== %s\n   OLD: %s\n   NEW: %s  [%d chars]' % (rel, old_t.group(1).strip() if old_t else '', title, len(title)))
        if apply and new != html:
            open(path, 'w', encoding='utf-8').write(new)


if __name__ == '__main__':
    main()
