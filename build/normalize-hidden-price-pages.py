#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page that hides its price must not publish one anywhere else.

When a read withdraws a price the page shows «السعر بيتحدّث، شوفه على المتجر». The price box moves,
but the structured data, the meta description and the stock notice were left behind: the Offer
kept its price and said InStock, and the meta kept a number the visitor cannot see. Google reads
both, and a page that states two contradictory things is the fault the parity gate exists for.

    python3 build/normalize-hidden-price-pages.py [--apply]
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
PNUM = re.compile(r'<p class="pnum"[^>]*>(.*?)</p>', re.S)
META = re.compile(r'(<meta (?:name|property)="(?:description|og:description|twitter:description)" content=")([^"]*)(")')


ABOVE = re.compile(r'<p>السعر اللي فوق هو اللي كان على صفحة (?:المتجر|المنتج) وقت القراءة،[^<]*</p>')
HONEST = ('<p>السعر مش منشور على صفحة المتجر دلوقتي، فمفيش رقم بنقارن بيه هنا. '
          'اللي بيفرق في الاختيار مرتب تحت، ولما السعر ينزل على الصفحة هنكتبه بتاريخ قرايته.</p>')


def main():
    touched, meta_fixed = [], 0
    for p in glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True):
        if os.path.basename(p) == 'index.html':
            continue
        s = open(p, encoding='utf-8').read()
        m = PNUM.search(s)
        if not m:
            continue
        box = re.sub(r'<[^>]+>', '', m.group(1))
        if re.search(r'[0-9٠-٩]', box):
            continue                      # the page publishes a price: nothing to do here
        orig = s
        # the Offer may not carry a price the visitor cannot see, and it cannot promise InStock
        s = re.sub(r'"availability": "https://schema\.org/InStock"',
                   '"availability": "https://schema.org/OutOfStock"', s)
        s = re.sub(r',\s*"price": "[^"]*"', '', s)
        s = re.sub(r'"price": "[^"]*",\s*', '', s)
        # the meta may not promise a number either
        def fix(mm):
            c = mm.group(2)
            if re.search(r'[\d٠-٩][\d,٠-٩]*\s*جنيه', c):
                c = re.sub(r'\s*[\d٠-٩][\d,٠-٩]*\s*جنيه،?\s*مقروء\s*\d{1,2}\s+\S+\s+\d{4}', '', c)
                c = re.sub(r'\s*[\d٠-٩][\d,٠-٩]*\s*جنيه', '', c)
                c = re.sub(r'،\s*،', '،', c).replace('  ', ' ')
                if 'مش منشور' not in c:
                    c = re.sub(r'( على [^،]+)،', r'\1، مش منشور دلوقتي،', c, count=1)
                globals()['_mf'] = True
            return mm.group(1) + c + mm.group(3)
        s = META.sub(fix, s)
        # a hidden price has nothing "above" to refer to, so the sentence that says "the price
        # above is what the store showed" becomes a lie the moment the price is withdrawn
        s = ABOVE.sub(HONEST, s, count=1)
        if s != orig:
            touched.append(os.path.relpath(p, ROOT))
            if APPLY:
                open(p, 'w', encoding='utf-8').write(s)
    print('hidden-price pages normalised: %d%s' % (len(touched), '' if APPLY else ' (dry run)'))
    for t in touched[:12]:
        print('  ' + t)


if __name__ == '__main__':
    main()
