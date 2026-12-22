#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DO NOT USE — this script implements a rule main reversed on 22 December 2026.

It removes the price from out-of-stock pages. The live rule is the opposite: an unavailable
product KEEPS its dated price and loses its buy button (build/clear-oos-buy-links.py). Running this
took the price box off 186 pages on 22 Dec and no gate noticed, which is why check-price-coverage
exists. Kept only as the record of what was tried.

An unavailable product carries no published price.

The newest read decides, and nothing else:

  * newest read says in stock -> the page keeps the number it shows. The read is the newest
    evidence we have and it belongs on the page.
  * newest read says out of stock -> the number comes off the page. A price on something the
    store has stopped selling is not a price: it is the last unit at any number, a different
    offer, or a page error, and a dated number reads as a current one.

The same pass writes build/data/unavailable-now.json from the reads, so the list is a
consequence of what we read, never a hand-kept file. A page the file already carries and no
read has ever landed on stays listed: nothing there contradicts it.

    python3 build/legacy-remove-oos-prices-DO-NOT-USE.py [--apply]
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
DATA = os.path.join(ROOT, 'build', 'data', 'unavailable-now.json')
MARK = '<!--unavailable-notice-->'
PBX = re.compile(r'<div class="pbx"[^>]*>.*?</div>', re.S)
NOTICE = ('<div class="unavail" data-delisted="1" style="border:2px solid #b45309;background:#fff7ed;'
          'border-radius:12px;padding:12px 14px;margin:10px 0 14px">'
          'المنتج ده مش معروض للبيع دلوقتي، وبنعرض البديل الأقرب.</div>')


def newest_reads():
    newest = {}
    for line in open(LOG, encoding='utf-8'):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        page = o.get('page')
        if not page:
            continue
        if page not in newest or o['read_at'] > newest[page]['read_at']:
            newest[page] = o
    return newest


def main():
    apply = '--apply' in sys.argv
    newest = newest_reads()
    old = json.load(open(DATA, encoding='utf-8'))
    # the list follows the reads: out of stock now stays, back in stock leaves, no read at all
    # keeps whatever the list already said
    want = {}
    for page, o in newest.items():
        if o.get('available') == 'out_of_stock':
            key = page[len('prices/'):-len('.html')]
            want[key] = {'since': o['read_at'][:10]}
    for key, meta in old.items():
        if key not in want and 'prices/%s.html' % key not in newest:
            want[key] = meta
    dropped = len(old) - len([k for k in old if k in want])
    off = stripped = 0
    for page, o in newest.items():
        if o.get('available') != 'out_of_stock':
            continue
        path = os.path.join(ROOT, page)
        if not os.path.exists(path):
            continue
        t = open(path, encoding='utf-8').read()
        out = t
        m = PBX.search(out)
        if m:
            out = out[:m.start()] + NOTICE + out[m.end():]
            stripped += 1
        if MARK in out:
            i = out.find(MARK)
            j = out.find('</div>', i) + len('</div>')
            k = i - 1 if i and out[i - 1] == '\n' else i
            out = out[:k] + out[j:]
            off += 1
        if out != t and apply:
            open(path, 'w', encoding='utf-8').write(out)
    if apply and want != old:
        json.dump(want, open(DATA, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('out of stock: %d pages without a price · %d stale notices off · %d entries left the list'
          '%s' % (stripped, off, dropped, '' if apply else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
