#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""An index page says when the prices it lists were read — the oldest of them, never today.

A hub that lists 48 phones cannot claim one fresh read: the honest line is the oldest read among
the prices it shows. This writes that line after the h1 and keeps it idempotent.

    python3 build/hub-read-dates.py [--apply]
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
     'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
READ = re.compile(r'(?:مقروء|مقروءة)[^0-9٠-٩]{0,40}(\d{1,2})\s+(' + '|'.join(M) + r')\s+(\d{4})')
PRICE = re.compile(r'[\d٠-٩][\d,٠-٩.]*\s*(?:ج\.م|جنيه)')
LINE = '<p class="sub readline">الأسعار المعروضة هنا مقروءة من صفحات المنتجات — أقدم قراية: <b>%s</b>.</p>'


def fmt(d):
    for name, num in M.items():
        if num == d[1]:
            return '%d %s %d' % (d[2], name, d[0])


def newest(path):
    try:
        t = open(path, encoding='utf-8').read().translate(AR)
    except OSError:
        return None
    ds = [(int(c), M[b], int(a)) for a, b, c in READ.findall(t)]
    return max(ds) if ds else None


def is_hub(path, text):
    rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
    if rel in ('prices/all.html', 'prices/index.html', 'sitemap.html'):
        return True
    return rel.startswith('prices/') and rel.endswith('/index.html')


def main():
    done = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)) + \
            sorted(glob.glob(os.path.join(ROOT, '*.html'))) + [os.path.join(ROOT, 'sitemap.html')]:
        if not os.path.exists(path):
            continue
        text = open(path, encoding='utf-8').read()
        # a hub is any page that already carries this line, or a section index
        if not (is_hub(path, text) or 'أقدم قراية' in text):
            continue
        # the line this script wrote last time is not evidence: strip it, or the page
        # keeps repeating its own old date forever (feedback loop found 16 Dec)
        body = re.sub(r'<p class="sub readline">.*?</p>', '', text, flags=re.S)
        # the oldest date the page itself prints next to a price — what the reader sees
        oldest = None
        for row in re.findall(r'<tr>(.*?)</tr>', body, re.S):
            flat_row = re.sub(r'<[^>]+>', ' ', row).translate(AR)
            for a, b, c in READ.findall(flat_row):
                d = (int(c), M[b], int(a))
                if not oldest or d < oldest:
                    oldest = d
        if not oldest:
            # list-style hubs print no dates: take them from the product pages they link to
            for href in set(re.findall(r'href="([^"#?]+\.html)"', body)):
                rel = os.path.normpath(os.path.join(os.path.dirname(path), href))
                if os.path.basename(rel) == 'index.html' or '/prices/' not in rel.replace(os.sep, '/'):
                    continue
                if os.path.basename(rel) in ('all.html', 'sitemap.html'):
                    continue
                # only a product page that actually shows a price can set the read date:
                # guides (p10, c13) and the sitemap carry other dates, not a price read
                if '/prices/' not in rel.replace(os.sep, '/'):
                    continue
                try:
                    if not PRICE.search(open(rel, encoding='utf-8').read()):
                        continue
                except OSError:
                    continue
                d = newest(rel)
                if d and (not oldest or d < oldest):
                    oldest = d
        if not oldest:
            # a section of sections (storage -> microsd/, ssd/): take its children's claim
            for href in set(re.findall(r'href="([^"#?]+/)"', body)):
                rel = os.path.normpath(os.path.join(os.path.dirname(path), href, 'index.html'))
                try:
                    sub = open(rel, encoding='utf-8').read()
                except OSError:
                    continue
                m = re.search(r'أقدم قراية:\s*<b>(\d{1,2})\s+(\S+)\s+(\d{4})</b>', sub)
                if m and m.group(2) in M:
                    d = (int(m.group(3)), M[m.group(2)], int(m.group(1)))
                    if not oldest or d < oldest:
                        oldest = d
        if not oldest:
            # last resort: prose on the page itself
            for a, b, c in READ.findall(body.translate(AR)):
                d = (int(c), M[b], int(a))
                if not oldest or d < oldest:
                    oldest = d
        if not oldest:
            continue
        line = LINE % fmt(oldest)
        if 'class="sub readline"' in text:
            new = re.sub(r'<p class="sub readline">.*?</p>', line, text, flags=re.S)
        else:
            h = re.search(r'</h1>', text)
            if not h:
                continue
            new = text[:h.end()] + line + text[h.end():]
        if new != text:
            done += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
    print('%d index pages given an honest oldest-read line%s' % (done, '' if APPLY else ' (dry run)'))


if __name__ == '__main__':
    main()
