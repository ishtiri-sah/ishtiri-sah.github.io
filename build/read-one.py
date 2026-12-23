#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read one store page over plain HTTP, the way a person's browser would.

Calm by construction: one request, then a pause. The store rules are in
build/data/read-incidents.json — never parallel, never a retry on a block.

    python3 build/read-one.py <url> [--wait 5]
"""
import json
import re
import sys
import time
import urllib.error
import urllib.request

UA = ('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/122.0 Safari/537.36')
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')


def main():
    url = [a for a in sys.argv[1:] if a.startswith('http')][0]
    wait = 5
    if '--wait' in sys.argv:
        wait = int(sys.argv[sys.argv.index('--wait') + 1])
    req = urllib.request.Request(url, headers={
        'User-Agent': UA,
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'ar,en;q=0.9',
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            code = r.getcode()
            body = r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        print(json.dumps({'url': url, 'http': e.code, 'blocked': e.code in (403, 405, 429)},
                         ensure_ascii=False))
        time.sleep(wait)
        return 1
    text = body.translate(AR)
    title = re.search(r'<title>(.*?)</title>', text, re.S)
    price = re.search(r'"price"\s*:\s*"?([\d.]+)', text) or \
        re.search(r'class="[^"]*price[^"]*"[^>]*>\s*([\d,]+)', text)
    out_of_stock = bool(re.search(r'نفدت الكمية|غير متوفر|out of stock|OutOfStock', text, re.I))
    print(json.dumps({
        'url': url,
        'http': code,
        'title': (title.group(1).strip()[:120] if title else ''),
        'price': price.group(1) if price else None,
        'out_of_stock': out_of_stock,
    }, ensure_ascii=False))
    time.sleep(wait)
    return 0


if __name__ == '__main__':
    sys.exit(main())
