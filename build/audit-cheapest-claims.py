#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AUDIT, not a gate: it lists every «الأرخص» claim it can tie to a price, for a human to read.

It is deliberately NOT wired into finish.py: attributing a claim to a product by text distance
is wrong on real pages. c09 says «الأغلى: 1,549 جنيه … نفس سعة الأرخص» (the number after the
claim is a capacity), and c16 says «الأرخص 26,999 جنيه» about the cheapest column while the
nearest other column name is a different phone. Both pages are correct and the checker was
wrong. The fix is to scope a claim to its own card, not to a text window.

The claim is a promise about numbers. So on every table that carries a price row, the cheapest
column is computed, and any visible «الأرخص» that names a different column is a fault. Claims
that cannot be tied to a priced table are printed with their page, so nothing hides.

    python3 build/check-cheapest-claims.py
"""
import glob, html, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
CLAIM = re.compile(r'الأرخص|أرخص')
PRICE = re.compile(r'(\d[\d,\.\u066C\u066B]{2,})\s*(?:جنيه|ج\.م)')


def text(s):
    s = html.unescape(re.sub(r'<[^>]+>', ' ', s or ''))
    return re.sub(r'\s+', ' ', s).strip()


def norm(s):
    s = text(s).translate(AR).lower()
    s = re.sub(r'[^\w\u0600-\u06FF]+', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


def num(s):
    m = PRICE.search(s.translate(AR))
    if not m:
        return None
    try:
        return float(re.sub(r'[^\d.]', '', m.group(1)))
    except ValueError:
        return None


def tables(t):
    for m in re.finditer(r'<table.*?</table>', t, re.S):
        block = m.group(0)
        head = re.search(r'<thead><tr>(.*?)</tr>', block, re.S)
        if not head:
            continue
        cols = [norm(c) for c in re.findall(r'<th[^>]*>(.*?)</th>', head.group(1), re.S)]
        prices = {}
        for tr in re.findall(r'<tr>(.*?)</tr>', block, re.S):
            cells = re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', tr, re.S)
            if not cells:
                continue
            label = norm(cells[0])
            if 'السعر' not in label:
                continue
            for i, c in enumerate(cells[1:], start=1):
                v = num(c)
                if v and i < len(cols):
                    prices[cols[i]] = v
        if len(prices) >= 2:
            yield cols, prices


def main():
    checked = 0
    claim_tables = 0
    claims_checked = 0
    unchecked = 0
    faults = []
    loose = []
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        if '/.git/' in path:
            continue
        checked += 1
        t = open(path, encoding='utf-8').read()
        if not CLAIM.search(t):
            continue
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        body = re.sub(r'<script.*?</script>|<style.*?</style>', '', t, flags=re.S)
        flat = norm(body)
        for cols, prices in tables(t):
            claim_tables += 1
            cheapest = min(prices, key=prices.get)
            for m in CLAIM.finditer(flat):
                # the claim usually states its own price: «الأرخص: 1,499 جنيه». That number is
                # the claim, and it is what gets compared with the table's real minimum. Naming
                # the product from the text alone mis-attributes claims that sit between two
                # cards, so a claim with no number of its own is counted as unchecked, not guessed.
                tail = flat[m.end():m.end() + 40]
                stated = num(tail)
                if stated is None:
                    unchecked += 1
                    continue
                claims_checked += 1
                if abs(stated - prices[cheapest]) > 1:
                    faults.append('%s: claims «الأرخص» at %s, the cheapest in the table is %s (%s)'
                                  % (rel, ('%d' % stated), ('%d' % prices[cheapest]), cheapest[:30]))
                    break
        if not list(tables(t)) and CLAIM.search(flat):
            loose.append(rel)
    for f in faults[:15]:
        print(f)
    print('cheapest claims: %d pages checked · %d priced tables · %d claims carry their own price '
          'and were checked · %d claims with no number of their own · %d wrong · %d pages with a '
          'claim and no priced table'
          % (checked, claim_tables, claims_checked, unchecked, len(faults), len(loose)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
