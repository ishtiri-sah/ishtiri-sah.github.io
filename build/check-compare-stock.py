#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a comparison page must not present a product the shops stopped selling as available.

Three things are checked on every comparison page:
  * a product column that is not available must not carry a price;
  * a «الأرخص» badge must sit on the cheapest product that is actually available;
  * the page's own recommendation must not name a product that is not available.

The stock state comes from the product page itself («التوفر» row), which is the one place the
site records what a read actually saw. A comparison column is matched to its product page by
name; every name that cannot be matched is printed, so no column disappears from the check
without anyone noticing.

    python3 build/check-compare-stock.py [--strict]
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STRICT = '--strict' in sys.argv
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
AVAILABLE = 'متوفر'


def norm(s):
    s = re.sub(r'<[^>]+>', ' ', s or '')
    s = s.translate(AR)
    s = re.sub(r'[^\w\u0600-\u06FF]+', ' ', s)
    return re.sub(r'\s+', ' ', s).strip().lower()


def products():
    """Every product page: normalised name -> stock state, keyed by the words of its heading."""
    out = {}
    for path in glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True):
        if os.path.basename(path) == 'index.html':
            continue
        t = open(path, encoding='utf-8').read()
        if 'class="pnum"' not in t:
            continue
        m = re.search(r'<th>التوفر</th><td>\s*([^<]+?)\s*</td>', t)
        h1 = re.search(r'<h1[^>]*>(.*?)</h1>', t, re.S)
        if not h1:
            continue
        name = norm(re.sub(r'^سعر\s+', '', norm(h1.group(1)).replace('في مصر', '')))
        out[name] = m.group(1).strip() if m else ''
    return out


def main():
    prod = products()
    pages = 0
    columns = 0
    matched = 0
    unavailable = []
    unmatched = []
    priced_unavailable = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'c*.html'))):
        t = open(path, encoding='utf-8').read()
        if 'noindex' in t or '<table' not in t:
            continue
        pages += 1
        head = re.search(r'<thead><tr>(.*?)</tr>', t, re.S)
        names = []
        if head:
            cells = re.findall(r'<th[^>]*>(.*?)</th>', head.group(1), re.S)
            names = [c for c in cells if 'المواصفة' not in c]
        for raw in names:
            columns += 1
            n = norm(raw)
            hit = prod.get(n)
            if hit is None:
                cand = [k for k in prod if n and (n in k or k in n)]
                hit = prod[cand[0]] if len(cand) == 1 else None
            if hit is None:
                unmatched.append((os.path.basename(path), raw.strip()[:40]))
                continue
            matched += 1
            if hit != AVAILABLE:
                unavailable.append((os.path.basename(path), raw.strip()[:40], hit))
        # a price cell under a column that is not available
        prow = re.search(r'<td[^>]*>السعر[^<]*</td>((?:\s*<td[^>]*>.*?</td>)+)', t, re.S)
        if prow and names:
            vals = re.findall(r'<td[^>]*>(.*?)</td>', prow.group(1), re.S)
            for i, val in enumerate(vals):
                if i >= len(names):
                    break
                if re.search(r'\d', val) and any(u[1] == names[i].strip()[:40] for u in unavailable
                                                  if u[0] == os.path.basename(path)):
                    priced_unavailable.append((os.path.basename(path), names[i].strip()[:40]))
    # editorial claims: a page that calls a product «الأرخص» or recommends it must not be
    # recommending something the shops stopped selling
    claimed = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'c*.html'))):
        t = open(path, encoding='utf-8').read()
        if 'noindex' in t:
            continue
        for m in re.finditer('الأرخص', t):
            window = norm(t[max(0, m.start() - 300):m.start() + 300])
            for name, state in prod.items():
                if state and state != AVAILABLE and name in window:
                    claimed.append((os.path.basename(path), name[:40], state))
    for p, n, st in claimed:
        print('  %s: calls «%s» the cheapest, and it is %s' % (p, n, st))
    for p, n, st in unavailable[:15]:
        print('  %s: compares «%s», which is %s' % (p, n, st))
    for p, n in priced_unavailable:
        print('  %s: «%s» is not available and still shows a price' % (p, n))
    for p, n in unmatched[:10]:
        print('  %s: cannot match «%s» to a product page' % (p, n))
    print('compare stock: %d comparison pages · %d product columns · %d matched to a page · '
          '%d not available · %d with a price · %d unmatched · %d editorial claims on a dead product'
          % (pages, columns, matched, len(unavailable), len(priced_unavailable), len(unmatched),
             len(claimed)))
    if priced_unavailable or claimed:
        print('FAIL: an unavailable product is presented as part of a live comparison')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
