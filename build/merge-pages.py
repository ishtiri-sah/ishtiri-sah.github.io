#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Two URLs for one product: keep one page, turn the other into a redirect.

raneen-2 and raneen-a100c-2-65 were the same Anker-priced Itel A100c at the same price, one of
them read through Raneen's catalog view; raneen-el1158746dbl-conf and raneen-el1158746dbl were
one Samsung A08 under two store URLs. Two pages for one SKU split its signals and both look
thin, so the loser becomes a noindex stub that points at the page that stays.

The list lives in build/data/merged-pages.json, and this runs after the builders so a re-read
that writes the page again gets the stub back.

    python3 build/merge-pages.py [--apply]
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
BASE = 'https://ishtiri-sah.github.io/'
SRC = os.path.join(ROOT, 'build', 'data', 'merged-pages.json')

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
<body data-delisted="1">
<main>
<p>الصفحة دي اتنقلت. المنتج بقى في صفحة واحدة:</p>
<p><a href="{target}">{target}</a></p>
</main>
</body>
</html>
'''


def main():
    pairs = json.load(open(SRC, encoding='utf-8'))
    written = 0
    for old, target in pairs.items():
        path = os.path.join(ROOT, old)
        # the target is a sibling page: the link must be relative to the stub, not to the root
        rel_target = target
        want = STUB.format(target=rel_target)
        cur = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
        if cur.strip() == want.strip():
            continue
        written += 1
        if APPLY:
            open(path, 'w', encoding='utf-8').write(want)
    print('%d merged pages stubbed%s' % (written, '' if APPLY else ' (dry run)'))


if __name__ == '__main__':
    main()
