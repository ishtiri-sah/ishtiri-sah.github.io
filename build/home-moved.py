#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The five prices/home pages moved into their own sections; keep them as redirect stubs.

build-home.py still writes a full product page for each of these slugs, so any run of it puts
the duplicate back — with a price, without noindex, and the sitemap then lists it again. This
step runs after the builders in finish and restores the stub, so the redirect survives whoever
runs what. Idempotent: a stub that already says the right thing is left alone.

Run from the repo root: python3 build/home-moved.py [--apply]
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
BASE = 'https://ishtiri-sah.github.io/prices/'
MOVED = {
    'prices/home/index.html': '../',
    'prices/home/ultra-steam-iron-2b.html': 'irons/ultra-ui1500-2b.html',
    'prices/home/bosch-series6-vacuum-2b.html': 'vacuums/bosch-series-6-2b.html',
    'prices/home/hyundai-vacuum-2400w-2b.html': 'vacuums/hyundai-2400-5l-2b.html',
    'prices/home/koldair-water-dispenser-2b.html': 'dispensers/koldair-kwd-a2-1-2b.html',
    'prices/home/ultra-ceiling-fan-56-2b.html': 'fans/ultra-ceiling-56-2b.html',
}

STUB = '''<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>الصفحة اتنقلت | اشتري صح</title>
<meta name="robots" content="noindex,follow">
<link rel="canonical" href="{target}">
<meta http-equiv="refresh" content="0; url={target}">
<style>body{{font-family:system-ui,-apple-system,"Segoe UI",Tahoma,sans-serif;background:#f7f8f7;color:#1d2b23;margin:0;padding:40px 20px;line-height:1.8}}main{{max-width:640px;margin:0 auto;background:#fff;border:1px solid #e3e7e4;border-radius:14px;padding:26px}}a{{color:#1f7a4d}}</style>
</head>
<body>
<main>
<p>الصفحة دي اتنقلت. المنتج بقى في قسمه:</p>
<p><a href="{target}">{target}</a></p>
</main>
<script>location.replace("{target}");</script>
</body>
</html>
'''


def main():
    changed = 0
    for rel, target in MOVED.items():
        path = os.path.join(ROOT, rel)
        url = BASE + target if not target.startswith('..') else 'https://ishtiri-sah.github.io/prices/'
        want = STUB.format(target=url)
        have = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
        if have == want:
            continue
        if APPLY:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path, 'w', encoding='utf-8').write(want)
        print(('stub ' if APPLY else 'would stub ') + rel + ' -> ' + target)
        changed += 1
    print('home redirect stubs: %d checked, %d written' % (len(MOVED), changed))


if __name__ == '__main__':
    main()
