#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A hub's «أقدم قراية» must equal the oldest price read among the product pages under it.

Three ways a hub can lie, all faults:
  1. it prints a date older than every product under it (a stale saved field);
  2. it prints a date newer than its oldest product (hiding an old price);
  3. it prints a date although it has no product page with a price under it.

    python3 build/check-hub-dates.py
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
     'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
READ = re.compile(r'(?:مقروء|مقروءة)[^0-9٠-٩]{0,40}(\d{1,2})\s+(' + '|'.join(M) + r')\s+(\d{4})')
PRICE = re.compile(r'[\d٠-٩][\d,٠-٩.]*\s*(?:ج\.م|جنيه)')
STATED = re.compile(r'أقدم قراية:\s*<b>(\d{1,2})\s+(\S+)\s+(\d{4})</b>')


def newest(path):
    try:
        t = open(path, encoding='utf-8').read().translate(AR)
    except OSError:
        return None
    if not PRICE.search(t):
        return None
    ds = [(int(c), M[b], int(a)) for a, b, c in READ.findall(t)]
    return max(ds) if ds else None


def products_under(d):
    out = []
    for p in glob.glob(os.path.join(d, '**', '*.html'), recursive=True):
        if os.path.basename(p) in ('index.html', 'all.html'):
            continue
        if '/prices/' not in p.replace(os.sep, '/'):
            continue
        t = open(p, encoding='utf-8').read()
        if 'http-equiv="refresh"' in t:
            continue
        out.append(p)
    return out


def main():
    faults = []
    hubs = [os.path.join(ROOT, 'prices', 'index.html'),
            os.path.join(ROOT, 'prices', 'all.html'),
            os.path.join(ROOT, 'sitemap.html')]
    hubs += sorted(glob.glob(os.path.join(ROOT, 'prices', '**', 'index.html'), recursive=True))
    seen = set()
    for hub in hubs:
        if hub in seen or not os.path.exists(hub):
            continue
        seen.add(hub)
        rel = os.path.relpath(hub, ROOT).replace(os.sep, '/')
        text = open(hub, encoding='utf-8').read().translate(AR)
        m = STATED.search(text)
        stated = (int(m.group(3)), M[m.group(2)], int(m.group(1))) if m and m.group(2) in M else None
        d = os.path.dirname(hub)
        kids = [newest(p) for p in products_under(d)]
        kids = [k for k in kids if k]
        if not kids:
            # products live in other sections: the pages this hub links are its children
            text_body = re.sub(r'<p class="sub readline">.*?</p>', '', open(hub, encoding='utf-8').read(), flags=re.S)
            for href in set(re.findall(r'href="([^"#?]+\.html)"', text_body)):
                rel_p = os.path.normpath(os.path.join(d, href))
                if '/prices/' not in rel_p.replace(os.sep, '/') or not os.path.exists(rel_p):
                    continue
                if os.path.basename(rel_p) in ('index.html', 'all.html'):
                    continue
                k = newest(rel_p)
                if k:
                    kids.append(k)
        if not kids:
            if stated:
                faults.append('%s: prints «أقدم قراية» but no product page with a price is under it' % rel)
            continue
        real = min(kids)
        if not stated:
            faults.append('%s: %d product pages with prices but no «أقدم قراية» line' % (rel, len(kids)))
        elif stated != real:
            faults.append('%s: says %04d-%02d-%02d but its oldest product is %04d-%02d-%02d'
                          % ((rel,) + stated + real))
    for f in faults:
        print(f)
    print('\n%d hub date faults' % len(faults))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
