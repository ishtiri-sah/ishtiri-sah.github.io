#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Put a tagged Amazon Egypt link under every product page that has none.

A price page is the highest-intent page on the site: someone reading "سعر غسالة WW5000T"
is about to buy that machine. Until now those pages sent the reader to the store the price
was read from and earned nothing, while the comparison pages carried the affiliate links.

The link is a search for the model when we have no verified ASIN, and a direct product link
when build/fix-amazon-blocks.py knows the ASIN. Both carry tag=ishtirisah-21, rel="sponsored
nofollow noopener", and the disclosure sentence, so the reader always knows it is an ad.

The block goes at the end of the article, never beside the price: a price printed above an
affiliate link reads as the price of that link.

    python3 build/add-amazon-all.py [--apply]
"""
import glob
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


def is_stub(t):
    return 'http-equiv="refresh"' in t or 'location.replace(' in t


def query_of(t):
    """The model as the page itself names it, minus the price scaffolding."""
    h1 = re.search(r'<h1[^>]*>(.*?)</h1>', t, re.S)
    if not h1:
        return None
    name = re.sub('<[^>]+>', ' ', h1.group(1))
    name = re.sub(r'\s+', ' ', name).strip()
    name = re.sub(r'^سعر\s+', '', name)
    name = re.sub(r'\s+في مصر$', '', name)
    name = re.sub(r'\s*\|.*$', '', name)
    # a search box treats punctuation as noise: keep words and model codes only
    name = re.sub(r'[،,.\u060c/\\()\[\]«»"\'!؟?;:—–-]+', ' ', name)
    name = re.sub(r'\s+', ' ', name).strip()
    return name or None


def block(q):
    href = ('https://www.amazon.eg/s?k=%s&tag=%s'
            % (urllib.parse.quote_plus(q), TAG))
    return (START + '<div class="amz"><div class="amz-h">متاح على أمازون مصر</div>' + LEAD + DISC +
            '<a href="%s" target="_blank" rel="sponsored nofollow noopener">'
            'شوف الموديل ده على أمازون مصر</a></div>' % href + END)


def place(t, b):
    """Last thing in the article, never under the site footer."""
    for anchor in ('</article>', '<footer'):
        if anchor in t:
            return t.replace(anchor, b + '\n' + anchor, 1)
    return t.replace('</body>', b + '\n</body>', 1)


def main():
    added = []
    skipped = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
        if rel.endswith('index.html'):
            continue
        t = open(p, encoding='utf-8').read()
        if is_stub(t):
            continue
        if 'amazon.eg' in t:
            m = re.search(re.escape(START) + '.*?' + re.escape(END), t, re.S)
            need_disc = m and 'aff-disc' not in m.group(0)
            misplaced = m and '<footer' in t and m.start() > t.find('<footer')
            if m and (need_disc or misplaced):
                t = t[:m.start()] + t[m.end():]
                t = place(t, block(query_of(t)))
                if APPLY:
                    open(p, 'w', encoding='utf-8').write(t)
                added.append(rel)
            continue
        q = query_of(t)
        if not q:
            skipped.append(rel)
            continue
        b = block(q)
        t = place(t, b)
        if APPLY:
            open(p, 'w', encoding='utf-8').write(t)
        added.append(rel)
    for s in skipped:
        print('  no model name to search: ' + s)
    print('amazon on product pages: %d %s' % (len(added), 'added' if APPLY else '[dry]'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
