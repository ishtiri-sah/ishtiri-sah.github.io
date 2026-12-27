#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One page, one title. One page, one description.

149 pages shared a title with another page in 58 groups: three Samsung A07 phones (128/4,
128/6, 256/8) all titled «سعر موبايل سمارت سامسونج جلاكسى A07 في مصر», and five pages titled
«سعر موبايل سمارت شريحتين اتصال سامسونج في مصر» with no model in the title at all. The h1 of
each page already carries the model, the storage, the RAM and the colour; the title was built
from a shorter name and stopped at the first comma.

So the title is rebuilt from the h1, in full. Where two pages still share a name, the part of
the h1 that differs between them goes into the title, and if even that is identical the page's
own SKU is the last resort. Descriptions get the same treatment.

    python3 build/fix-dup-meta.py [--apply]
"""
import glob, html, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
BRAND = ' | اشتري صح'
TITLE = re.compile(r'<title>(.*?)</title>', re.S)
DESC = re.compile(r'(<meta name="description" content=")([^"]*)(")')
H1 = re.compile(r'<h1[^>]*>(.*?)</h1>', re.S)
NOINDEX = re.compile(r'<meta name="robots" content="[^"]*noindex')
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')


def clean(s):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', s)).strip()


def name_of(text):
    m = H1.search(text)
    if not m:
        return ''
    h = clean(m.group(1))
    if not h.startswith('سعر'):
        return ''
    n = re.sub(r'^سعر\s+', '', h)
    n = re.sub(r'\s+في مصر$', '', n)
    return n.strip()


def title_for(name):
    t = 'سعر %s في مصر%s' % (name, BRAND)
    if len(t) > 78:                      # keep the model, drop the brand suffix
        t = 'سعر %s في مصر' % name
    return t


def main():
    pages = {}
    for p in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        text = open(p, encoding='utf-8', errors='replace').read()
        if NOINDEX.search(text):
            continue
        n = name_of(text)
        if not n:
            continue
        pages[p] = {'text': text, 'name': n}

    # 1. the title is the full h1
    for p, d in pages.items():
        d['title'] = title_for(d['name'])

    # 2. two pages with the same name: the h1 tail that differs between them is the tie-break
    by_name = {}
    for p, d in pages.items():
        by_name.setdefault(d['name'], []).append(p)
    renamed = 0
    for name, group in by_name.items():
        if len(group) < 2:
            continue
        for p in group:
            d = pages[p]
            tail = ''
            for other in group:
                if other == p:
                    continue
                a, b = d['name'], pages[other]['name']
                if a == b:
                    tail = ''
                    break
                # the differing piece: whatever the other name does not contain
                tail = a if a not in b else ''
                break
            if not tail:
                tail = os.path.basename(p).rsplit('.', 1)[0].replace('-', ' ')[-24:].strip()
            d['title'] = title_for('%s (%s)' % (d['name'], tail))
            renamed += 1

    # 3. last resort: still equal, so the SKU goes in
    seen = {}
    for p, d in pages.items():
        t = d['title']
        if t in seen:
            d['title'] = title_for('%s (%s)' % (d['name'], os.path.basename(p).rsplit('.', 1)[0]))
        seen[d['title']] = p

    # 4. descriptions: a generic one gets the product's own name, and a group that still
    # shares a description gets the same tie-break the title got
    for p, d in pages.items():
        text = open(p, encoding='utf-8', errors='replace').read()
        m = DESC.search(text)
        if not m:
            continue
        # the description is read back from the page, where it is already escaped: escaping it
        # again on every build multiplied «eSIM &amp; SIM» into 200 copies of «&amp;amp;amp;…»
        # on prices/mobiles/raneen-el1141274org-1.html (25 Dec)
        desc = html.unescape(m.group(2).strip())
        if desc.startswith('سعر هذا المنتج') or desc[:30].find('راجع صفحة المنتج') >= 0:
            date = re.search(r'مقروء(?:ة)?\s*(?:في)?\s*(\d{1,2}\s+\S+\s+\d{4})', text)
            desc = '%s: راجع صفحة المنتج على المتجر، لأن السعر بيتغير من غير إشعار.%s' % (
                d['name'], ' آخر قراية %s.' % date.group(1) if date else '')
        d['desc'] = desc
    by_desc = {}
    for p, d in pages.items():
        if 'desc' in d:
            by_desc.setdefault(d['desc'], []).append(p)
    for desc, group in by_desc.items():
        if len(group) < 2:
            continue
        for p in group:
            d = pages[p]
            d['desc'] = '%s (%s).' % (d['desc'].rstrip('.'), os.path.basename(p).rsplit('.', 1)[0])
    for p, d in pages.items():
        if 'desc' not in d:
            continue
        text = open(p, encoding='utf-8', errors='replace').read()
        new = DESC.sub(lambda m: m.group(1) + html.escape(d['desc'], quote=True) + m.group(3), text, count=1)
        if new != text:
            if APPLY:
                open(p, 'w', encoding='utf-8').write(new)

    written = 0
    for p, d in pages.items():
        text = d['text']
        new = TITLE.sub(lambda m: '<title>%s</title>' % d['title'], text, count=1)
        if new != text:
            written += 1
            if APPLY:
                open(p, 'w', encoding='utf-8').write(new)
    print('%d product pages · %d titles rebuilt · %d needed a tie-break%s'
          % (len(pages), written, renamed, '' if APPLY else ' (dry run)'))


if __name__ == '__main__':
    main()
