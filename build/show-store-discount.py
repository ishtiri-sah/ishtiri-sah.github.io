#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A discount the store is showing and we have read belongs on the page.

main, 31 Dec: «الخصم اللي المتجر معلنه وانت قاريه = معلومة للزائر، مش ادّعاء». Fourteen products
came back from a browser re-read with a struck price; six were already on the page, eight were not.
The page showed the price alone, so a reader could not see that the shop had cut it.

A row is written for the price record first (so the page and the record agree), then the priceline
whose own price is the one that read saw gets the struck price and the percentage. A page with no
priceline at that price is reported, not guessed.

    python3 build/show-store-discount.py --file reads.json [--apply]
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
PL = re.compile(r'(<div class="priceline">\s*<b>)([\d,]+)( ج\.م</b>)(?!\s*<span class="was">)')


def arg(name):
    for i, a in enumerate(sys.argv):
        if a == name and i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return None


def main():
    path = arg('--file')
    if not path:
        print('need --file reads.json')
        return 2
    rows = json.load(open(path, encoding='utf-8'))
    if isinstance(rows, dict):
        rows = rows.get('rows') or []
    shown, already, missing = 0, 0, []
    for r in rows:
        was = r.get('seen_was')
        price = r.get('seen')
        page = r.get('page')
        if not page or not isinstance(was, (int, float)) or was <= 0 or not price:
            continue
        if was <= price:
            continue                     # a struck price below the price is not a discount
        p = os.path.join(ROOT, page)
        if not os.path.exists(p):
            missing.append(page)
            continue
        s = open(p, encoding='utf-8').read()
        want = '{:,}'.format(int(price))
        hit = {'n': 0}

        def one(m):
            if m.group(2) != want:
                return m.group(0)
            hit['n'] += 1
            pct = int(round((was - price) * 100.0 / was))
            return ('%s%s%s<span class="was">%s ج.م</span><span class="disc-ar">خصم %d%%</span>'
                    % (m.group(1), m.group(2), m.group(3), '{:,}'.format(int(was)), pct))

        new = PL.sub(one, s)
        if not hit['n']:
            if '<span class="was">' in s:
                already += 1
            else:
                missing.append('%s (no priceline at %s)' % (page, want))
            continue
        shown += 1
        if APPLY:
            open(p, 'w', encoding='utf-8').write(new)
    print('store discounts: %d page(s) %s · %d already showed one · %d unmatched'
          % (shown, 'written' if APPLY else 'to write', already, len(missing)))
    for m in missing[:10]:
        print('  unmatched: ' + m)
    return 0


if __name__ == '__main__':
    sys.exit(main())
