#!/usr/bin/env python3
"""Egyptian price snapshot, machine-readable sources only.

Every price is written with the exact date and time it was read.
Writes build/data/prices/YYYY-MM-DD.tsv, one row per model per store:
  source <TAB> model <TAB> store <TAB> price_egp <TAB> read_at <TAB> url
"""
import re, json, subprocess, datetime, os
import os as _os
ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
OUT_DIR = ROOT + '/build/data/prices'

def fetch(url):
    r = subprocess.run(['curl', '-s', '-A', UA, '-L', '--max-time', '30', url],
                       capture_output=True, text=True, errors='ignore')
    return r.stdout

def samsung_eg():
    url = 'https://www.samsung.com/eg/smartphones/all-smartphones/'
    h = fetch(url)
    if len(h) < 50000:
        return [], 'samsung.com/eg fetch too small (%d bytes)' % len(h)
    out, seen = [], set()
    for block in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', h, re.S):
        try:
            data = json.loads(block)
        except Exception:
            continue
        stack = [data]
        while stack:
            node = stack.pop()
            if isinstance(node, list):
                stack.extend(node)
                continue
            if not isinstance(node, dict):
                continue
            offers = node.get('offers')
            if isinstance(offers, list):
                offers = offers[0] if offers else None
            if isinstance(offers, dict) and offers.get('priceCurrency') == 'EGP' and offers.get('price'):
                name = node.get('name') or node.get('model')
                if name:
                    key = ' '.join(str(name).split())
                    if key not in seen:
                        seen.add(key)
                        out.append({'name': key,
                                    'price': float(str(offers['price']).replace(',', '')),
                                    'url': node.get('url') or offers.get('url') or url,
                                    'store': 'samsung.com/eg'})
            for v in node.values():
                if isinstance(v, (dict, list)):
                    stack.append(v)
    return out, None

SOURCES = [('samsung-eg', samsung_eg)]

def main():
    now = datetime.datetime.now().astimezone()
    stamp = now.strftime('%Y-%m-%dT%H:%M:%S%z')
    day = now.strftime('%Y-%m-%d')
    os.makedirs(OUT_DIR, exist_ok=True)
    rows, notes = [], []
    for key, fn in SOURCES:
        items, err = fn()
        if err:
            notes.append('%s: %s' % (key, err))
        for it in items:
            rows.append([key, it['name'], it['store'], '%.0f' % it['price'], stamp, it['url']])
    path = os.path.join(OUT_DIR, day + '.tsv')
    with open(path, 'w', encoding='utf-8') as f:
        for r in rows:
            f.write('\t'.join(r) + '\n')
    print('wrote %s: %d rows at %s' % (path, len(rows), stamp))
    for n in notes:
        print('NOTE', n)
    for r in rows:
        print('  %-32s %9s' % (r[1], r[3]))

if __name__ == '__main__':
    main()
