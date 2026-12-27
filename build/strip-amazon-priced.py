#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Take the Amazon link off every page that prints a price, and keep the price where it belongs.

The user's decision, 27 Dec, relayed by main: «نفذ ٢» — on the 1,229 pages that showed another
shop's price beside an Amazon link, the Amazon link goes and the price stays with the shop it was
read from. No URL changes and no page is deleted.

The rule lives in build/amazon-rule.py; this applies it and, where a page's price has no shop link
to point at, adds the one the price was read from (build/data/price-history.jsonl holds the URL).
A price with no source at all is the one case the user kept the Amazon link for: that page loses
the price instead, and this prints every page it did that to.

    python3 build/strip-amazon-priced.py [--apply]
"""
import glob
import importlib.util
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
HISTORY = 'build/data/price-history.jsonl'

STORE_NAME = {'2b': '2B', 'raneen': 'رنين', 'btech': 'بي تك', 'samsung': 'سامسونج',
              'lg': 'إل جي', 'xiaomi': 'شاومي', 'hp': 'HP', 'lenovo': 'لينوفو'}


def _rule():
    spec = importlib.util.spec_from_file_location('amazon_rule',
                                                  os.path.join(ROOT, 'build', 'amazon-rule.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def sources():
    """page -> the shop URL its newest price was read from."""
    out = {}
    if not os.path.exists(HISTORY):
        return out
    for line in open(HISTORY, encoding='utf-8'):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get('page') and r.get('source'):
            out[r['page']] = r['source']
    return out


def store_label(url):
    host = re.sub(r'^https?://(?:www\.)?', '', url).split('/')[0]
    for key, name in STORE_NAME.items():
        if key in host:
            return name
    return host.split('.')[0]


def add_button(text, url):
    """Put the shop button back beside the price, in the markup the price block already uses."""
    label = store_label(url)
    btn = ('<a class="pbtn" href="%s" target="_blank" rel="noopener">شوف المنتج على %s</a>'
           % (url, label))
    m = re.search(r'(<p class="psrc">.*?</p>)', text, re.S)
    if m:
        return text[:m.end()] + btn + text[m.end():]
    m = re.search(r'(<p class="pnum"[^>]*>.*?</p>)', text, re.S)
    if m:
        return text[:m.end()] + btn + text[m.end():]
    return text


def main():
    rule = _rule()
    src = sources()
    stripped, buttoned, unpriced, left = [], [], [], []
    pages = (sorted(glob.glob('prices/**/*.html', recursive=True)) + sorted(glob.glob('c*.html'))
             + sorted(glob.glob('*.html')))
    for p in pages:
        if p.endswith('index.html'):
            continue
        text = open(p, encoding='utf-8').read()
        if not (rule.has_price(text) and rule.has_amazon(text)):
            if rule.has_amazon(text):
                left.append(p)
            continue
        if rule.has_pnum(text) and not rule.store_href(text) and not src.get(p):
            # the user's one exception: a price with nothing to point at keeps the Amazon link
            unpriced.append(p)
            continue
        out = rule.strip(text)
        if not rule.store_href(out) and src.get(p):
            out = add_button(out, src[p])
            buttoned.append(p)
        if rule.has_amazon(out):
            left.append(p)      # something Amazon still sits on the page; not counted as done
            continue
        stripped.append(p)
        if APPLY:
            open(p, 'w', encoding='utf-8').write(out)
    print('amazon strip: %d page(s) %s · %d given the shop button their price was read from · '
          '%d left with an Amazon link and no price to point at · %d still carrying an Amazon link'
          % (len(stripped), 'stripped' if APPLY else '[dry]', len(buttoned), len(unpriced),
             len(left)))
    for p in unpriced[:20]:
        print('  price with no source: ' + p)
    for p in left[:10]:
        print('  amazon still on: ' + p)
    return 0


if __name__ == '__main__':
    sys.exit(main())
