#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Remove buy buttons that point at a merchant page which no longer exists.

    python3 build/drop-dead-buy-links.py --page prices/x.html --url https://... [--apply]

Takes explicit pages, never a glob. A dead merchant URL leaves the page with its last
read price and its date; what it must not keep is a button that lands on a 404.
"""
import argparse, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--page', action='append', required=True)
    ap.add_argument('--url', action='append', required=True)
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()
    total = 0
    for rel in a.page:
        path = os.path.join(ROOT, rel)
        s = open(path, encoding='utf-8').read()
        n = 0
        for url in a.url:
            pat = re.compile(r'<a [^>]*href="%s"[^>]*>.*?</a>\s*' % re.escape(url), re.S)
            s, k = pat.subn('', s)
            n += k
        print('%s: %d link(s) %s' % (rel, n, 'removed' if a.apply else 'would go'))
        total += n
        if a.apply and n:
            open(path, 'w', encoding='utf-8').write(s)
    print('%d links' % total)


if __name__ == '__main__':
    main()
