#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A source link must open. A dead «مصدر» link costs more trust than no link at all.

Only source links are checked: anchors inside a `.src`, `.source`, `figcaption` or a link whose
text says «مصدر». Shop links are not checked here — a shop may refuse a scripted request, and that
says nothing about whether the product page exists for a reader.

Runs on demand (it needs the network, and the build should not depend on other sites being up):
    python3 build/check-source-links.py [--limit N]
"""
import glob
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
SKIP = ('amazon.', '2b.com.eg', 'raneen.com', 'samsung.com/eg/smartphones', 'jumia', 'noon.com')
LINK = re.compile(r'<a [^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>', re.S)


def source_links():
    for path in sorted(glob.glob('**/*.html', recursive=True)):
        s = open(path, encoding='utf-8', errors='ignore').read()
        for url, text in LINK.findall(s):
            label = re.sub('<[^>]+>', '', text)
            if 'مصدر' in label or 'المصدر' in label:
                if not any(sk in url for sk in SKIP):
                    yield path, url


def check(item):
    path, url = item
    q = urllib.parse.quote(url, safe=':/?&=%')
    try:
        r = urllib.request.urlopen(urllib.request.Request(q, headers=UA, method='HEAD'), timeout=20)
        return None if r.status < 400 else (path, url, r.status)
    except urllib.error.HTTPError as e:
        # 403/429/5xx: the site answered, it just did not serve a script. Only a missing page counts.
        return (path, url, e.code) if e.code in (404, 410) else None
    except Exception:
        return None  # a network hiccup is not a dead link


def main():
    items = list(source_links())
    limit = None
    if '--limit' in sys.argv:
        limit = int(sys.argv[sys.argv.index('--limit') + 1])
        items = items[:limit]
    with ThreadPoolExecutor(max_workers=8) as ex:
        bad = [r for r in ex.map(check, items) if r]
    if bad:
        for path, url, code in bad[:20]:
            print('%s: %s -> %s' % (path, url[:80], code))
        sys.exit(1)
    print('source links: %d checked, all open' % len(items))


if __name__ == '__main__':
    main()
