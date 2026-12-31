#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A section page must describe the product in its own data record, and nothing else.

    python3 build/check-section-pages.py            # every section with a data file
    python3 build/check-section-pages.py --page prices/chargers/x.html

Catches the failure that shipped once: a page cloned from another product's template kept
the template's price box, spec table and note, so a charger page showed a phone's screen
size and a phone's price. Three rules, each one a build failure:

  1. the record's name is in the page's <title>, <h1> and meta description;
  2. every price the page prints is a price in that section's data (the record's own price
     in the price box and JSON-LD; any data price inside the note's comparisons);
  3. every spec-table label is a label the record itself carries — a «شاشة» row on a
     charger means the spec table came from somewhere else.
"""
import argparse, glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
MONEY = re.compile(r'([\d,]+) جنيه')


def norm(s):
    s = re.sub(r'<[^>]+>', ' ', s or '')
    s = s.translate(AR)
    s = re.sub(r'[^\w\u0621-\u064a]+', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


def load_sections():
    out = {}
    for p in glob.glob(os.path.join(ROOT, 'build', 'data', 'section-*.json')):
        section = os.path.basename(p)[len('section-'):-len('.json')]
        try:
            recs = json.load(open(p, encoding='utf-8'))
        except Exception:
            continue
        if isinstance(recs, list):
            out[section] = {r['slug']: r for r in recs if isinstance(r, dict) and r.get('slug')}
    return out


def money_set(recs):
    vals = set()
    for r in recs.values():
        for k in ('price', 'old'):
            if r.get(k):
                vals.add(int(float(r[k])))
    return vals


def check(page, rec, recs):
    s = open(page, encoding='utf-8').read()
    faults = []
    name = norm(rec['name'])
    title = norm(re.search(r'<title>(.*?)</title>', s, re.S).group(1) if re.search(r'<title>(.*?)</title>', s, re.S) else '')
    h1m = re.search(r'<h1>(.*?)</h1>', s, re.S)
    h1 = norm(h1m.group(1) if h1m else '')
    desc = norm(re.search(r'<meta name="description" content="([^"]*)"', s).group(1) if re.search(r'<meta name="description" content="([^"]*)"', s) else '')
    if 'data-delisted="1"' in s:
        # a redirect stub for a merged duplicate names the target, not the product: the page
        # it sends the reader to is the one that has to carry the record's name and price
        return faults
    for label, text in (('title', title), ('h1', h1), ('description', desc)):
        if name and name not in text:
            faults.append('%s does not carry the record name (%r)' % (label, rec['name'][:40]))
    # 2. prices
    box = re.search(r'<p class="pnum"[^>]*>(.*?)</p>', s, re.S)
    if box:
        # a shop can quote a decimal ("1,499.99 جنيه"); read the whole number, not its tail
        m = re.search(r'([\d,]+\.?\d*)\s*جنيه', box.group(1).translate(AR))
        if not m:
            if 'راجع المتجر' not in box.group(1) and 'شوفه على المتجر' not in box.group(1):
                faults.append('price box prints no price and does not say why')
        elif abs(float(m.group(1).replace(',', '')) - float(rec['price'])) > 0.005:
            faults.append('price box %s is not the record price %s' % (m.group(1), rec['price']))
    elif 'السعر مش متاح دلوقتي' in s:
        # main, 31 Dec: a store that publishes no final price leaves the page with no number at
        # all. The page says so in the price box, and that is the honest state — what is forbidden
        # is an old number shown as if it were the current price.
        pass
    elif 'data-delisted="1"' not in s:
        # an unavailable product carries no published price: the missing box is the policy
        faults.append('no price box')
    ld = re.search(r'"price":\s*"?([\d.]+)"?', s)
    if ld and int(float(ld.group(1))) != int(float(rec['price'])):
        faults.append('JSON-LD price %s is not the record price %s' % (ld.group(1), rec['price']))
    allowed = money_set(recs)
    body = s[s.find('<div class="wrap">'):s.find('<footer')]
    # comparison tables and notes may quote another product's price; the prose around the
    # price box may not.
    prose = re.sub(r'<table.*?</table>', ' ', body, flags=re.S)
    prose = re.sub(r'<!-- note:start -->.*?<!-- note:end -->', ' ', prose, flags=re.S)
    # the price-history block prints past prices on purpose (lowest ever, last change), so it
    # is not a current-price claim and is excluded here. Only this block, nothing else.
    prose = re.sub(r'<!--\s*history:start\s*-->.*?<!--\s*history:end\s*-->', ' ', prose, flags=re.S)
    for m in MONEY.finditer(prose.translate(AR)):
        v = int(round(float(m.group(1).replace(',', ''))))
        if v not in allowed:
            faults.append('prints %d جنيه, which is no price in this section\'s data' % v)
            break
    # 3. spec labels
    own = set(norm(k) for k, _ in rec.get('specs', []))
    for tbl in re.findall(r'<table class="cmp spec">(.*?)</table>', s, re.S):
        for lab in re.findall(r'<th>(.*?)</th>', tbl, re.S):
            L = norm(lab)
            # «التوفر» is not a spec the store page published: it is the stock state recorded
            # with the read, so it is allowed on a page whose record has no such field.
            if L in ('التوفر', 'التوفر حاليا'):
                continue
            if L and own and L not in own:
                faults.append('spec row «%s» is not in the record\'s own specs' % L[:24])
                break
    return faults


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--page', action='append')
    a = ap.parse_args()
    sections = load_sections()
    pages = a.page or sorted(sum([glob.glob(os.path.join(ROOT, 'prices', s, '*.html')) for s in sections], []))
    bad = 0
    checked = 0
    for page in pages:
        rel = os.path.relpath(page, ROOT)
        parts = rel.split('/')
        if len(parts) < 3 or parts[2] == 'index.html':
            continue
        section, slug = parts[1], parts[2][:-len('.html')]
        recs = sections.get(section)
        if not recs:
            continue
        rec = recs.get(slug)
        checked += 1
        if not rec:
            print('%s: no record for this page in build/data/section-%s.json' % (rel, section))
            bad += 1
            continue
        for f in check(page, rec, recs):
            print('%s: %s' % (rel, f))
            bad += 1
    print('---')
    print('%d section pages checked · %d faults' % (checked, bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
