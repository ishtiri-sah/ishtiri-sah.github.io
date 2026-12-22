#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read store prices without the tools CLI: a browser user-agent, eight workers, one live file.

refresh-prices.py shells out to `tools web_fetch`, which only exists in the tools box while the
repo lives in the workspace box. This does the same read with plain HTTP so the daily round can
run where the pages are, and writes the --live file refresh-prices.py already understands.

    python3 build/fetch-prices-direct.py --store raneen --out live-raneen.json [--limit N]
"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = ('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/122.0 Safari/537.36')
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
HOSTS = {'raneen': 'raneen.com', '2b': '2b.com.eg', 'samsung': 'samsung.com'}


def fetch(url):
    req = urllib.request.Request(url, headers={
        'User-Agent': UA,
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'ar,en;q=0.9',
    })
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 3:
                time.sleep(3 * (attempt + 1))
                continue
            raise
    raise RuntimeError('rate limited')


def read_price(html):
    t = html.translate(AR)
    # the seller box carries the offer actually on sale: amount, then the structured price
    m = (re.search(r'"amount"\s*:\s*"?([\d.]+)', t)
         or re.search(r'"price"\s*:\s*"?([\d.]+)', t)
         or re.search(r'السعر العادي[^\d]{0,6}([\d,]+)', t)
         or re.search(r'سعر خاص[^\d]{0,6}([\d,]+)', t))
    price = int(float(m.group(1).replace(',', ''))) if m else None
    # no stock flag: «Out of Stock» appears in the template of pages that are in stock, so the
    # word proves nothing. A page that shows no price is reported with price None, and the
    # caller checks the page itself before treating a product as gone.
    return price


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--store', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--skip', type=int, default=0)
    ap.add_argument('--older-than', help='only sources whose page was last read before this date')
    a = ap.parse_args()
    host = HOSTS[a.store]
    latest = {}
    for line in open(os.path.join(ROOT, 'build', 'data', 'price-history.jsonl'), encoding='utf-8'):
        d = json.loads(line)
        if d.get('store') != a.store:
            continue
        u = (d.get('source') or '').split('?')[0]
        if host not in u:
            continue
        day = (d.get('read_at') or '')[:10]
        if u not in latest or day > latest[u]:
            latest[u] = day
    urls = [u for u, day in latest.items() if not a.older_than or day < a.older_than]
    if a.skip:
        urls = urls[a.skip:]
    if a.limit:
        urls = urls[:a.limit]

    def one(u):
        time.sleep(0.35)
        try:
            return {'url': u, 'price': read_price(fetch(u))}
        except Exception as e:
            return {'url': u, 'price': None, 'error': str(e)[:60]}

    with cf.ThreadPoolExecutor(max_workers=2) as ex:
        rows = list(ex.map(one, urls))
    json.dump(rows, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    ok = sum(1 for r in rows if r['price'])
    print('%s: %d urls · %d read · %d failed' % (a.store, len(rows), ok, len(rows) - ok))


if __name__ == '__main__':
    main()
