#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Record a browser sweep of 2b links: dead, alive with a price, or offered without a price.

A dead 2b product answers with a search results page, never a 404. A b2b product can be a real
page with no price shown at all — the third state, «معروض من غير سعر»: the product is there, the
price is not, so the page shows neither a price nor a read date and is not treated as incomplete.

    python3 build/apply-2b-sweep.py --file sweep.json [--apply]

sweep.json: [{page, url, status: dead|alive|no-price, price, was, checked_at}]
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
DEAD = os.path.join(ROOT, 'build', 'data', '2b-dead.json')
LOG = os.path.join(ROOT, 'build', 'data', '2b-sweep.jsonl')
NOPRICE_TEXT = 'معروض على المتجر من غير سعر منشور'


def arg(n):
    for i, a in enumerate(sys.argv):
        if a == n and i + 1 < len(sys.argv):
            return sys.argv[i + 1]


def main():
    rows = json.load(open(arg('--file'), encoding='utf-8'))
    dead = json.load(open(DEAD, encoding='utf-8')) if os.path.exists(DEAD) else []
    dead_urls = {d['url'] if isinstance(d, dict) else d for d in dead}
    # main, 22 Dec: when three or more different products come back at the exact same price in one
    # run, hold them for review instead of recording them. Two repeats happen on a real shop; three
    # in a day usually means the extractor is reading something that is not the product price.
    from collections import Counter
    price_counts = Counter(r.get('price') for r in rows if r.get('status') == 'alive' and r.get('price'))
    suspects = {pr for pr, n in price_counts.items() if n >= 3}
    done = {'dead': 0, 'alive': 0, 'no-price': 0}
    review = 0
    for r in rows:
        done[r['status']] = done.get(r['status'], 0) + 1
        if r.get('status') == 'alive' and r.get('price') in suspects:
            r['review'] = 'three or more products share this exact price in one run'
            r.pop('price', None)
            review += 1
        if r['status'] == 'dead' and r['url'] not in dead_urls:
            dead.append({'url': r['url'], 'checked': r.get('checked_at', ''), 'signal': 'search-results page'})
            dead_urls.add(r['url'])
        if r['status'] == 'no-price' and r.get('page'):
            p = os.path.join(ROOT, r['page'])
            if os.path.exists(p):
                s = open(p, encoding='utf-8').read()
                new = re.sub(r'<p class="pnum"[^>]*>.*?</p>',
                             '<p class="pnum" data-noprice="1">%s</p>' % NOPRICE_TEXT,
                             s, count=1, flags=re.S)
                new = re.sub(r'<p class="psrc">.*?</p>',
                             '<p class="psrc">المنتج معروض على المتجر، والسعر مش منشور عليه.</p>',
                             new, count=1, flags=re.S)
                if new != s and APPLY:
                    open(p, 'w', encoding='utf-8').write(new)
    if APPLY:
        json.dump(dead, open(DEAD, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        with open(LOG, 'a', encoding='utf-8') as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + '\n')
    print('2b sweep: %d dead · %d alive · %d offered without a price · %d held for review%s'
          % (done.get('dead', 0), done.get('alive', 0), done.get('no-price', 0), review,
             '' if APPLY else ' (dry run)'))


if __name__ == '__main__':
    main()
