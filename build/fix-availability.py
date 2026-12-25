#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The structured data must say what the page says about stock.

Every product page prints its stock state in a «التوفر» row. The Offer in the page's
JSON-LD has to carry the same answer: InStock when the row says متوفر, OutOfStock when it
says ناقص. A page that told Google InStock while telling the reader «ناقص» is wrong data
published to a search engine, not a cosmetic bug.

    python3 build/fix-availability.py [--apply]
"""
import glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from availability_truth import page_says_out_of_stock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
SECTIONS = ['shoes', 'toys', 'sport', 'beauty', 'baby', 'kitchen', 'kitchen-tools', 'furniture']
# the section's own data file carries each product's read state; used when the page itself
# does not print a «التوفر» row
DATA = ['shoes-raneen.json', 'toys-raneen.json', 'sport-raneen.json', 'beauty-raneen.json',
        'baby-raneen.json', 'kitchen-raneen.json', 'furniture-prices-raneen.json']
STATE = re.compile(r'<th>التوفر</th><td>\s*([^<]+?)\s*</td>')
AVAIL = re.compile(r'"availability"\s*:\s*"https://schema\.org/(InStock|OutOfStock)"')
OFFER = re.compile(r'("@type"\s*:\s*"Offer"\s*,\s*)')


def wanted(state):
    s = state.strip()
    # the specs cell says «غير متوفر», which contains «متوفر»: testing the positive first read
    # every out-of-stock page as in stock and flagged 119 pages against their own schema
    if page_says_out_of_stock(s) or 'غير متوفر' in s or 'مش متوفر' in s:
        return 'OutOfStock'
    if 'متوفر' in s:
        return 'InStock'
    return None


def state_map():
    out = {}
    for name in DATA:
        path = os.path.join(ROOT, 'build', 'data', name)
        if not os.path.exists(path):
            continue
        try:
            d = json.load(open(path, encoding='utf-8'))
        except Exception:
            continue
        rows = d.get('rows') if isinstance(d, dict) else d
        for r in rows or []:
            if isinstance(r, dict) and r.get('slug') and r.get('state'):
                out[r['slug']] = r['state']
    return out


def history_map():
    """page -> the availability recorded with its newest price read."""
    out = {}
    path = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
    if not os.path.exists(path):
        return out
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except Exception:
            continue
        page, av = r.get('page'), (r.get('available') or '')
        # a read that came back without a stock line is not information about stock: it must not
        # overrule the page's own state either way (main, 25 Dec)
        if not page or not av or av == 'unknown':
            continue
        # A row with no source URL records no evidence of where the number came from. It may
        # never outrank a row that names its source, however late it was written: the 07:28 rows
        # of 25 Dec overruled 69 sourced reads and turned out-of-stock products back to in stock.
        sourced = bool(r.get('source'))
        prev = out.get(page)
        if prev is None:
            out[page] = (r.get('read_at') or '', av, sourced)
            continue
        prev_at, _, prev_sourced = prev
        if sourced and not prev_sourced:
            out[page] = (r.get('read_at') or '', av, sourced)
        elif sourced == prev_sourced and (r.get('read_at') or '') >= prev_at:
            out[page] = (r.get('read_at') or '', av, sourced)
    return {k: v[1] for k, v in out.items()}


def scan():
    """{section: [pages whose schema disagrees with the page's own state]}"""
    changed = {}
    by_slug = state_map()
    by_page = history_map()
    for sec in SECTIONS:
        for path in sorted(glob.glob(os.path.join(ROOT, 'prices', sec, '*.html'))):
            if os.path.basename(path) == 'index.html':
                continue
            s = open(path, encoding='utf-8').read()
            slug = os.path.basename(path)[:-5]
            m = STATE.search(s)
            if m:
                want = wanted(m.group(1))
            else:
                want = wanted(by_slug.get(slug, '')) if slug in by_slug else None
                if not want:
                    rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
                    av = by_page.get(rel, '')
                    want = 'OutOfStock' if 'out_of_stock' in av else ('InStock' if 'in_stock' in av else None)
            if not want:
                continue
            got = AVAIL.findall(s)
            if got and all(g == want for g in got):
                continue
            new = AVAIL.sub('"availability": "https://schema.org/%s"' % want, s)
            if not got:
                # the offer carries no availability at all: write it into every Offer object
                new = OFFER.sub(lambda mm: mm.group(1) + '"availability": "https://schema.org/%s", ' % want, new)
            if new != s:
                changed.setdefault(sec, []).append(os.path.basename(path))
                if APPLY:
                    open(path, 'w', encoding='utf-8').write(new)
    return changed


def main():
    changed = scan()
    total = sum(len(v) for v in changed.values())
    for sec in SECTIONS:
        if changed.get(sec):
            print('%-12s %d pages' % (sec, len(changed[sec])))
    print('availability: %d pages %s' % (total, 'written' if APPLY else '[dry]'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
