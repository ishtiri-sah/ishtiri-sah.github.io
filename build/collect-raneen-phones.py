#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Collect what a Raneen phone page publishes: its own image and its structured fields.

    python3 build/collect-raneen-phones.py [--limit N]

Reads build/data/raneen-stock.json (label mobile, available, with a price), and for each row
fetches the product page, takes og:image, downloads it to img/mobiles/<slug>.jpg, and records
only the fields the page actually publishes: the name, and the storage / RAM / network that
are part of that name. A field the store does not publish is left out, never guessed.
Writes build/data/mobiles-raneen.json and can be re-run: rows already collected are skipped.
"""
import json, os, re, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'build', 'data', 'mobiles-raneen.json')
IMGDIR = os.path.join(ROOT, 'img', 'mobiles')
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36',
      'Accept-Language': 'ar-EG,ar;q=0.9'}
LIMIT = int(sys.argv[sys.argv.index('--limit') + 1]) if '--limit' in sys.argv else 30


def get(url, binary=False):
    r = urllib.request.Request(url, headers=UA)
    data = urllib.request.urlopen(r, timeout=25).read()
    return data if binary else data.decode('utf-8', 'replace')


def slug_of(url):
    return re.sub(r'[^a-z0-9\-]+', '-', url.rstrip('/').split('/')[-1].lower()).strip('-')


def ld_product(html):
    for block in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S):
        try:
            d = json.loads(block)
        except Exception:
            continue
        stack = [d]
        while stack:
            n = stack.pop()
            if isinstance(n, dict):
                if n.get('@type') == 'Product':
                    return n
                stack.extend(n.values())
            elif isinstance(n, list):
                stack.extend(n)
    return {}


def specs_from_name(name):
    """Only what the name itself states."""
    out = []
    m = re.search(r'(\d+)\s*(?:جيجابايت|GB)\s*(?:رام|RAM)', name, re.I)
    ram = re.search(r'(\d+)\s*(?:جيجابايت|GB)\s*(?:رام|RAM)', name)
    st = re.search(r'(\d+)\s*(?:جيجابايت|GB)(?!\s*(?:رام|RAM))', name, re.I)
    if st:
        out.append(('التخزين', '%s جيجابايت' % st.group(1)))
    if ram:
        out.append(('الرام', '%s جيجابايت' % ram.group(1)))
    if re.search(r'الجيل الخامس|5G', name, re.I):
        out.append(('الشبكة', '5G'))
    elif re.search(r'الجيل الرابع|4G', name, re.I):
        out.append(('الشبكة', '4G'))
    return out


def main():
    stock = json.load(open(os.path.join(ROOT, 'build', 'data', 'raneen-stock.json'), encoding='utf-8'))
    rows = [r for r in stock if r.get('label') == 'mobile' and r.get('state') == 'متوفر' and r.get('price')]
    done = []
    if os.path.exists(OUT):
        done = json.load(open(OUT, encoding='utf-8'))
    have = {r['url'] for r in done}
    todo = [r for r in rows if r['url'] not in have][:LIMIT]
    os.makedirs(IMGDIR, exist_ok=True)
    added = 0
    for r in todo:
        slug = slug_of(r['url'])
        try:
            html = get(r['url'])
        except Exception as exc:
            print('skip', slug, str(exc)[:50])
            continue
        prod = ld_product(html)
        name = r.get('name') or prod.get('name') or ''
        img = re.search(r'property="og:image"\s+content="([^"]+)"', html) or \
              re.search(r'content="([^"]+)"\s+property="og:image"', html)
        if not img:
            print('no image', slug)
            time.sleep(0.7)
            continue
        src = img.group(1)
        path = os.path.join(IMGDIR, slug + '.jpg')
        try:
            if not os.path.exists(path):
                open(path, 'wb').write(get(src, binary=True))
        except Exception as exc:
            print('image failed', slug, str(exc)[:40])
            time.sleep(0.7)
            continue
        done.append({'slug': slug, 'name': name, 'ar': name, 'price': r['price'], 'state': r['state'],
                     'ts': r.get('read_at', ''), 'url': r['url'], 'store': 'رنين',
                     'img': {'src': 'img/mobiles/%s.jpg' % slug, 'w': 560, 'h': 560, 'source': src},
                     'specs': specs_from_name(name)})
        added += 1
        time.sleep(0.7)
    json.dump(done, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('collected %d, total %d of %d available' % (added, len(done), len(rows)))


if __name__ == '__main__':
    main()
