#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Every price a price page prints is a price its own record holds.

The page builder clones a template, and a template carries the template product's numbers.
On 25 Dec that shipped a page whose box said 26,049 and whose meta said 8,599. This gate runs
after any generation and before a push, and fails when:

  1. a price page prints a number that is not the price of its newest read;
  2. a printed price has no store name and read date beside it;
  3. an amazon.eg link or an Amazon price appears on a price page.

    python3 build/check-new-page-prices.py
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
PNUM = re.compile(r'<p class="pnum"[^>]*>\s*([\d,]+)\s*جنيه')
PSRC = re.compile(r'<p class="psrc">(.*?)</p>', re.S)
META = re.compile(r'<meta (?:name|property)="(?:description|og:description|twitter:description)" content="([^"]*)"')
AMAZON = re.compile(r'amazon\.(?:eg|com)', re.I)


# phrase -> the only pages it may appear on. Each one is a sentence that exists in one page and
# nowhere else on the site: the vivo Y05e page's own copy, which the builder used to carry over.
TEMPLATE_PHRASES = [
    ('فيفو Y05e', 'prices/mobiles/'),
    ('سبارك جو', 'prices/mobiles/'),
    ('بطارية 5150', 'prices/mobiles/'),
    ('OriginOS', 'prices/mobiles/'),
    ('موبايلات تحت 15 ألف', 'prices/'),
    ('موبايلات 5G في مصر', 'prices/'),
    ('موبايلات بكاميرا أحسن', 'prices/'),
]


def newest_reads():
    out = {}
    if not os.path.exists(LOG):
        return out
    for line in open(LOG, encoding='utf-8'):
        if not line.strip():
            continue
        try:
            o = json.loads(line)
        except ValueError:
            continue
        page = o.get('page') or ''
        if not page.startswith('prices/') or o.get('price') in (None, ''):
            continue
        if page not in out or str(o.get('read_at') or '') > str(out[page].get('read_at') or ''):
            out[page] = o
    return out


def main():
    reads = newest_reads()
    faults = []
    checked = 0
    for p in glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True):
        if p.endswith('index.html'):
            continue
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        html = open(p, encoding='utf-8').read()
        m = PNUM.search(html)
        if not m:
            continue
        checked += 1
        printed = int(m.group(1).replace(',', ''))
        rec = reads.get(rel)
        if not rec:
            faults.append('%s: prints %s جنيه and the log holds no read for the page' % (rel, m.group(1)))
            continue
        if int(rec['price']) != printed:
            faults.append('%s: prints %s جنيه, its newest read is %s' % (rel, m.group(1), rec['price']))
        psrc = PSRC.search(html)
        line = re.sub(r'<[^>]+>', '', psrc.group(1)) if psrc else ''
        head = line.split('·')[0].strip() if '·' in line else ''
        named = len(head) >= 2 or bool(re.search(r'[a-z0-9-]+\.(?:com|eg|net)|2b|raneen|سامسونج|متجر|btech', line, re.I))
        if not named:
            faults.append('%s: the price line names no store' % rel)
        if not re.search(r'مقروء\s*\d{1,2}\s+\S+\s+\d{4}', line):
            faults.append('%s: the price line carries no read date' % rel)
        for mm in META.finditer(html):
            meta_price = re.search(r'([\d,]+)\s*جنيه', mm.group(1))
            if meta_price and int(meta_price.group(1).replace(',', '')) != printed:
                faults.append('%s: the meta says %s جنيه, the box says %s'
                              % (rel, meta_price.group(1), m.group(1)))
                break
        if AMAZON.search(html):
            faults.append('%s: an Amazon link or price sits on a price page' % rel)
        # a price page cut from another section's template keeps that section's sentences.
        # Only phrases that belong to one template are listed here: a word that is fair on the
        # product itself (أندرويد on a headphone page, بطارية on a laptop) is not a bleed.
        for phrase, home in TEMPLATE_PHRASES:
            if phrase in html and not rel.startswith(home):
                faults.append('%s: carries %r, a phrase of the %s template'
                              % (rel, phrase, home.split('/')[1]))
    if faults:
        print('new page prices: %d fault(s) across %d priced page(s)' % (len(faults), checked))
        for f in faults[:15]:
            print('  ' + f)
        return 1
    print('new page prices: %d priced page(s), every number is the price of its own read, '
          'with its store and date, and no Amazon anywhere' % checked)
    return 0


if __name__ == '__main__':
    sys.exit(main())
