#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""c99.html (A17 vs A36) carries no typed price: the numbers come from the A17 page itself.

A price typed into a comparison goes stale the day the shop changes it, and then the page
claims a reading that never happened. Every {{A17_PRICE}} / {{A17_READ}} in c99.html is
filled here from the A17 price box, and a page with no price box says so instead.

    python3 build/fill-a17-vs-a36.py [--apply]
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
SRC = os.path.join(ROOT, 'prices', 'mobiles', 'samsung-galaxy-a17.html')
DST = os.path.join(ROOT, 'c99.html')


def main():
    if not (os.path.exists(SRC) and os.path.exists(DST)):
        print('a17 vs a36: missing page')
        return 0
    s = open(SRC, encoding='utf-8').read()
    price = re.search(r'class="pnum"[^>]*>\s*([\d,]+)\s*جنيه', s)
    # the newest read on the page: the first match can be an older line inside an alternatives
    # block, and the comparison must quote the read the price box carries
    M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'ابريل': 4, 'مايو': 5, 'يونيو': 6,
         'يوليو': 7, 'أغسطس': 8, 'اغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'اكتوبر': 10,
         'نوفمبر': 11, 'ديسمبر': 12}
    found = [m.group(1) for m in re.finditer(r'مقروء\s*(\d{1,2}\s+\S+\s+\d{4})', s)]
    read = None
    best = None
    for f in found:
        d, mo, y = f.split()[0], f.split()[1], f.split()[2]
        if mo not in M:
            continue
        key = (int(y), M[mo], int(d))
        if not best or key > best[0]:
            best = (key, f)
    if best:
        class _R(object):
            def __init__(self, v):
                self._v = v
            def group(self, i):
                return self._v
        read = _R(best[1])
    t = open(DST, encoding='utf-8').read()
    if price and read:
        shown = '%s جنيه' % price.group(1)
        when = 'مقروء %s' % read.group(1)
    else:
        # the A17 page shows no price: the comparison says that instead of a number
        shown = 'مفيش سعر منشور دلوقتي'
        when = ('آخر قراية %s' % read.group(1)) if read else 'مفيش قراية'
    # every build rewrites the marked spans, so the page follows the A17 page for good
    out = t.replace('{{A17_PRICE}}', shown).replace('{{A17_READ}}', when)
    out = re.sub(r'(<b data-a17-price>)[^<]*(</b>)', lambda m: m.group(1) + shown + m.group(2), out)
    out = re.sub(r'(<span data-a17-read>)[^<]*(</span>)', lambda m: m.group(1) + when + m.group(2), out)
    out = re.sub(r'(<small data-a17-read>)[^<]*(</small>)', lambda m: m.group(1) + when + m.group(2), out)
    # the page may already carry a rendered answer from the day it was built: the A17 cell and
    # the description sentences are rewritten from the A17 page, so a fresh read reaches them
    if price and read:
        out = re.sub(r'(<td><b>)[^<]*(</b><br><small>)[^<]*(</small></td><td>مفيش سعر مقروء)',
                     lambda m: '%s%s%s%s%s' % (m.group(1), shown, m.group(2), when, m.group(3)),
                     out, count=1)
        out = out.replace('بـمفيش سعر منشور دلوقتي', 'بـ' + shown)
        out = re.sub(r'مقروء \d{1,2} \S+ \d{4}\. وA36', 'مقروء %s. وA36' % read.group(1), out)
        out = re.sub(r'آخر قراية \d{1,2} \S+ \d{4}(?=[^<]*</small></td><td>مفيش سعر مقروء)',
                     'آخر قراية %s' % read.group(1), out, count=1)
        out = re.sub(r'(السعر بيتحدّث على صفحة A17 على متجر سامسونج مصر، )مقروء \d{1,2} \S+ \d{4}',
                     lambda m: m.group(1) + 'مقروء ' + read.group(1), out)
        # while A17 publishes a price, the description may not say the price is still being updated:
        # one sentence stating "18,350 جنيه" and "السعر بيتحدّث" is the page contradicting itself
        out = out.replace('السعر بيتحدّث على صفحة A17 على متجر سامسونج مصر، ',
                          'السعر من صفحة A17 على متجر سامسونج مصر، ')
    if out != t:
        if APPLY:
            open(DST, 'w', encoding='utf-8').write(out)
        print('a17 vs a36: filled %s · %s' % (shown, when))
    return 0


if __name__ == '__main__':
    sys.exit(main())
