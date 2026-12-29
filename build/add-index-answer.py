#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Put the answer in the first screen of every price index.

A reader who lands on «أخف موبايلات سامسونج» from Google wants the number, not a paragraph about
weight. Four indexes opened with prose and mentioned no price in their first hundred words, so
the answer sat below the fold. This writes one sentence — the cheapest model, its price and the
day that price was read — taken from the page's own table, and nothing else.

    python3 build/add-index-answer.py [--apply]
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
START = '<!-- index-answer:start -->'
END = '<!-- index-answer:end -->'
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
ROW = re.compile(r'<tr[^>]*>(.*?)</tr>', re.S)
LINK = re.compile(r'<a href="[^"#]+\.html"[^>]*>(.*?)</a>', re.S)
DATE = re.compile(r'(\d{1,2})\s+(\S+)\s+(\d{4})')


def price_cell(row):
    m = re.search(r'class="num"[^>]*>\s*([\d,]+)', row)
    if m:
        return m
    m = re.search(r'data-label="السعر"[^>]*>\s*([\d,]+)', row)
    if m:
        return m
    return re.search(r'>\s*([\d,]{3,})\s*(?:جنيه|ج\.م)', row)


DEPTH = re.compile(r'أرخص موديل:\s*(.*?)\s*بسعر\s*([\d,]+)\s*جنيه')


def cheapest(t):
    """The cheapest model on the page — from the page's own summary when it has one.

    main, 29 Dec: prices/index.html said «أرخص اللي في القايمة دي … 129 جنيه» at the top while its
    own summary block said «أرخص موديل … 99 جنيه». Two writers, two sources, one page. The summary
    block is computed from the models the page shows, so it wins, and the top line repeats it.
    """
    m = DEPTH.search(re.sub(r'<[^>]+>', ' ', t))
    if m:
        return (int(m.group(2).replace(',', '')), re.sub(r'\s+', ' ', m.group(1)).strip(), '')
    best = None
    for row in ROW.findall(t):
        flat = row.translate(AR).replace('\u066c', ',')
        p = price_cell(flat)
        if not p:
            continue
        val = int(p.group(1).replace(',', ''))
        name = LINK.search(row)
        # the read date is the one that follows the price, never an earlier column such as a
        # support-until date — «مقروء في 31 أغسطس 2032» would be a date nobody read anything on
        tail = re.sub('<[^>]+>', ' ', flat[p.end():p.end() + 200])
        date = DATE.search(tail)
        label = re.sub(r'\s+', ' ', re.sub('<[^>]+>', '', name.group(1))).strip() if name else ''
        if not best or val < best[0]:
            best = (val, label, ' '.join(date.groups()) if date else '')
    return best


def first_words(t, n=100):
    body = t[t.find('<article'):] if '<article' in t else t
    txt = re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', re.sub(r'<(script|style).*?</\1>', '', body, flags=re.S)))
    return ' '.join(txt.split()[:n])


def main():
    changed = 0
    candidates = sorted(glob.glob(os.path.join(ROOT, 'prices', '**', 'index.html'), recursive=True))
    for flat in sorted(glob.glob(os.path.join(ROOT, 'prices', '*.html'))):
        text = open(flat, encoding='utf-8', errors='replace').read()
        if sum(1 for r in ROW.findall(text) if LINK.search(r)) >= 3:
            candidates.append(flat)  # a flat list page such as /prices/20-30k.html
    for path in candidates:
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel in ('prices/models/index.html', 'prices/updates.html'):
            # models lists every model with or without a price; updates is about support dates,
            # so «أرخص اللي في القايمة» answers a question that page is not asking
            continue
        t = open(path, encoding='utf-8').read()
        # the block this script writes is not evidence that «the number is already on the
        # first screen»: measuring it made the sentence write itself once and never follow
        # the price again, so every hub kept the price it had on the day it was built
        head = first_words(re.sub(re.escape(START) + '.*?' + re.escape(END), '', t, flags=re.S))
        if START not in t and re.search(r'[\d,]{3,}\s*(جنيه|ج\.م)', head):
            continue  # the number is already on the first screen; an existing block is
            # refreshed even when the table's own prices are in that window, because the
            # sentence must follow the row it names
        best = cheapest(t)
        h1 = re.search(r'<h1[^>]*>(.*?)</h1>', t, re.S)
        if not best or not h1:
            continue
        val, name, date = best
        label = re.sub(r'\s+', ' ', re.sub('<[^>]+>', '', h1.group(1))).strip()
        sentence = ('<p class="sub answer">أرخص اللي في القايمة دي: <b>%s</b> بـ<b>%s جنيه</b>%s.</p>'
                    % (name or label, format(val, ','),
                       ('، والسعر مقروء في ' + date) if date else ''))
        block = START + sentence + END
        if START in t:
            t = re.sub(re.escape(START) + '.*?' + re.escape(END), block, t, flags=re.S)
        else:
            t = t[:h1.end()] + block + t[h1.end():]
        if APPLY:
            open(path, 'w', encoding='utf-8').write(t)
        changed += 1
        print('%s: %s بـ%s جنيه' % (rel, (name or label)[:40], format(val, ',')))
    print('index answers: %d pages %s' % (changed, 'written' if APPLY else '[dry]'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
