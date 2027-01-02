#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A comparison page's quote date is the quoted page's own read date, read from that page.

A page that copies a date goes stale the moment the product is read again, and a copied date is
a claim nobody measured. This finds each quoted product link on a comparison page, takes the
newest read of the page that carries that product, and writes that date into the quote.

    python3 build/sync-quote-dates.py [--apply]
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
AR = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر',
      'أكتوبر', 'نوفمبر', 'ديسمبر']
STAMP = re.compile(r'(<span class="stamp">[^<]*?)(\d{1,2}\s+)(يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر)(\s+\d{4})')
LINK = re.compile(r'href="(https://(?:2b\.com\.eg|www\.raneen\.com)/[^"]+)"')


def page_reads():
    """newest read per page, and the page that carries each quoted product url."""
    newest, by_url, by_src = {}, {}, {}
    for line in open(os.path.join(ROOT, 'build', 'data', 'price-history.jsonl'), encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        o = json.loads(line)
        page, ra = o.get('page'), str(o.get('read_at') or '')
        if not page:
            continue
        if ra > newest.get(page, ('', ''))[0]:
            newest[page] = (ra, o.get('source') or '')
        src = (o.get('source') or '').split('?')[0].rstrip('/')
        if src:
            by_url.setdefault(src, page)
            if ra > by_src.get(src, ''):
                by_src[src] = ra
    return newest, by_url, by_src


def main():
    newest, by_url, by_src = page_reads()
    changed_pages = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
        s = open(path, encoding='utf-8').read()
        if 'class="stamp"' not in s:
            continue
        changed = 0

        def one(m):
            nonlocal changed
            head = m.group(1)
            # the stamp and the product link are siblings inside one priceline: taking the last
            # link anywhere before the stamp picked the neighbouring product
            start = s.rfind('<div class="priceline">', 0, m.start())
            block = s[start:m.end()] if start >= 0 else s[max(0, m.start() - 700):m.start()]
            links = LINK.findall(block)
            # a block with more than one product link cannot say which product the stamp is about
            if len(links) != 1:
                return m.group(0)
            url = links[0].split('?')[0]
            page = by_url.get(url)
            if not page or page not in newest:
                return m.group(0)
            # main, 2 Jan: an article page logs a read per product. Taking the page's newest read
            # put one product's date on another product's quote (c77: 28 Dec on a URL whose last
            # read is 23 Dec). The date belongs to the URL that was read.
            ra = by_src.get(url) or newest[page][0]
            dm = re.match(r'(\d{4})-(\d{2})-(\d{2})', ra)
            if not dm:
                return m.group(0)
            want = '%d %s %s' % (int(dm.group(3)), AR[int(dm.group(2)) - 1], dm.group(1))
            have = (m.group(2) + m.group(3) + m.group(4)).strip()
            if have == want:
                return m.group(0)
            changed += 1
            return head + want
        new = STAMP.sub(one, s)
        if changed:
            changed_pages += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
    print('quote dates: %d page(s) %s' % (changed_pages, 'written' if APPLY else 'would change'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
