#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""An index page says when the prices it lists were read — the oldest of them, never today.

A hub that lists 48 phones cannot claim one fresh read: the honest line is the oldest read among
the prices it shows. This writes that line after the h1 and keeps it idempotent.

    python3 build/hub-read-dates.py [--apply]
"""
import glob, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import priceread  # noqa: E402  one definition of a hub's date, shared with check-hub-dates

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
# 31 Dec: writing every hub at once moved 90 pages, so a fix for two of them landed on 88 others.
# --only names the pages a run may touch; the whole-site run stays available when it is wanted.
ONLY = [sys.argv[i + 1] for i, a in enumerate(sys.argv) if a == '--only' and i + 1 < len(sys.argv)]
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
    products = priceread.all_products()  # computed once: asking per page took minutes
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)) + \
            sorted(glob.glob(os.path.join(ROOT, '*.html'))) + [os.path.join(ROOT, 'sitemap.html')]:
        if not os.path.exists(path):
            continue
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if ONLY and rel not in ONLY:
            continue
        text = open(path, encoding='utf-8').read()
        # a hub is any page that already carries this line, or a section index
        if not (is_hub(path, text) or 'أقدم قراية' in text):
            continue
        # the line this script wrote last time is not evidence: strip it first
        body = re.sub(r'<p class="sub readline">.*?</p>', '', text, flags=re.S)
        # the hub's date is the oldest price read among the product pages under it —
        # never a saved field on the page, never a guide's publication date (16 Dec fix)
        # the date is priceread.hub_date's answer, the same call check-hub-dates makes: this
        # file used to scan product text itself and the two disagreed on 17 hubs
        base = os.path.dirname(path)
        rel_self = os.path.relpath(path, ROOT).replace(os.sep, '/')
        oldest = priceread.hub_date(rel_self, body, products)
        if not oldest:
            # a hub whose products live in other sections (prices/models): use the pages it links
            for href in set(re.findall(r'href="([^"#?]+\.html)"', body)):
                rel = os.path.normpath(os.path.join(base, href))
                rel = os.path.relpath(rel, ROOT).replace(os.sep, '/')
                if not rel.startswith('prices/') or os.path.basename(rel) in ('all.html', 'index.html'):
                    continue
                if not os.path.exists(rel):
                    continue
                d = newest(rel)
                if d and (not oldest or d < oldest):
                    oldest = d
        if not oldest:
            # a hub with no product page under it must not claim a read date at all
            if 'class="sub readline"' in text:
                new = re.sub(r'<p class="sub readline">.*?</p>', '', text, flags=re.S)
                if new != text:
                    done += 1
                    if APPLY:
                        open(path, 'w', encoding='utf-8').write(new)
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
