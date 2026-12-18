#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One tagged Amazon link per model card on the comparison pages that had none.

Eighteen comparison pages carried no Amazon link at all — the mobile comparisons and the
how-to pages — while the rest of the site had one on every card. The link is a search for the
model exactly as the card names it, because a search link needs no ASIN and still earns on
whatever the reader buys in that session. Where an ASIN is known, build/fix-amazon-blocks.py
writes the direct product link instead.

The block sits at the end of the card, never beside the price.

    python3 build/add-amazon-cards.py [--apply]
"""
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
TAG = 'ishtirisah-21'
START = '<!-- amz:start -->'
END = '<!-- amz:end -->'
LEAD = ('<p class="amz-lead">مش بنبيع الجهاز ده. اللينك بيوديك على أمازون، '
        'وبناخد عمولة لو اشتريت منه.</p>')
DISC = ('<p><span class="aff-disc">لو اشتريت من لينك أمازون على الصفحة دي بناخد عمولة، '
        'والسعر وتوفره على أمازون نفسه.</span></p>')

PAGES = ['c22.html', 'c23.html', 'c24.html', 'c25.html', 'c26.html', 'c27.html', 'c28.html',
         'c29.html', 'c40.html', 'c54.html', 'c63.html', 'c68.html', 'c72.html', 'c73.html',
         'c78.html', 'c91.html', 'c92.html', 'c19.html']


def model_name(section):
    h = re.search(r'<h3[^>]*>(.*?)</h3>', section, re.S)
    if not h:
        return None
    name = re.sub('<[^>]+>', ' ', h.group(1))
    name = re.sub(r'\s+', ' ', name).strip()
    name = re.sub(r'[،,./\\()\[\]«»"\'!؟?;:—–-]+', ' ', name)
    name = re.sub(r'\s+', ' ', name).strip()
    return name or None


def block(q):
    href = 'https://www.amazon.eg/s?k=%s&tag=%s' % (urllib.parse.quote_plus(q), TAG)
    return (START + '<div class="amz"><div class="amz-h">متاح على أمازون مصر</div>' + LEAD + DISC +
            '<a href="%s" target="_blank" rel="sponsored nofollow noopener">'
            'شوف الموديل ده على أمازون مصر</a></div>' % href + END)


def main():
    added = 0
    for rel in PAGES:
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            print('missing', rel)
            continue
        t = open(path, encoding='utf-8').read()
        out = t
        n = 0
        for m in re.finditer(r'<section class="model">(.*?)</section>', t, re.S):
            sec = m.group(1)
            if 'amazon.eg' in sec:
                continue
            q = model_name(sec)
            if not q:
                continue
            fixed = m.group(0).replace('</section>', block(q) + '</section>', 1)
            out = out.replace(m.group(0), fixed, 1)
            n += 1
        if n:
            if APPLY:
                open(path, 'w', encoding='utf-8').write(out)
            added += n
            print('%s: %d cards%s' % (rel, n, '' if APPLY else ' [dry]'))
    print('amazon on comparison cards: %d %s' % (added, 'written' if APPLY else '[dry]'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
