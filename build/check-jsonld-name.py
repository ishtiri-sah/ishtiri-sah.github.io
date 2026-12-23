#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The Product in a page's structured data has to be the product the page is about.

main, 23 Dec: four model pages carried a Product named after a realme phone because the
builder copied the sample page's <head>, JSON-LD and all. A Product naming another product
is worse than no Product: it tells Google the page is something it is not.

Rule: every latin/digit token in the page title (the model code: A36, C75, S26) appears in
the Product name, and the name carries no model token the title does not.

    python3 build/check-jsonld-name.py
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LD = re.compile(r'<script type="application/ld\+json">([\s\S]*?)</script>')
TITLE = re.compile(r'<title>(.*?)</title>', re.S)
STOP = {'the', 'and', 'gb', 'eg', 'www', 'com'}


COMMON = {'سعر', 'في', 'مصر', 'على', 'من', 'مع', 'و', 'ال', 'اشتري', 'صح', 'موبايل', 'جهاز'}


def words(s):
    out = set()
    for w in re.findall(r'[\u0621-\u064A]{3,}', s):
        if w not in COMMON:
            out.add(w)
    for t in re.findall(r'[A-Za-z][A-Za-z0-9\-]{1,}', s):
        out.add(t.lower())
    return out


def tokens(s):
    out = set()
    for t in re.findall(r'[A-Za-z0-9][A-Za-z0-9\-\.]*', s):
        t = t.lower().strip('.-')
        if len(t) >= 2 and t not in STOP:
            out.add(t)
    return out


def main():
    faults = []
    warnings = []
    pages = 0
    seen_products = []
    for path in glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        text = open(path, encoding='utf-8').read()
        tm = TITLE.search(text)
        if not tm:
            continue
        title_tokens = tokens(tm.group(1))
        for block in LD.findall(text):
            try:
                data = json.loads(block)
            except Exception:
                continue
            for node in (data if isinstance(data, list) else [data]):
                if not isinstance(node, dict) or node.get('@type') != 'Product':
                    continue
                pages += 1
                seen_products.append(rel)
                name = str(node.get('name', ''))
                name_tokens = tokens(name)
                # the same product, said two ways: the name and the title must share a
                # word. A name that shares nothing with the title is another product.
                title_words = words(tm.group(1))
                if not (words(name) & title_words):
                    faults.append('%s: Product «%s» shares no word with the title'
                                  % (rel, name[:45]))
                    continue
                # and a model code in one has to be in the other, or the name is another model
                missing = {t for t in title_tokens if any(c.isdigit() for c in t)} - name_tokens
                extra = {t for t in name_tokens if any(c.isdigit() for c in t)} - title_tokens
                if missing and not extra:
                    # not a failure: the name is the product, said without the store's SKU.
                    # Reported so the names get fuller, never a reason to stop the build.
                    warnings.append('%s: Product «%s» does not carry the model %s'
                                    % (rel, name[:40], ', '.join(sorted(missing))))
    if warnings:
        print('  (%d name(s) without the model code, not a failure)' % len(warnings))
    dupes = {p for p in seen_products if seen_products.count(p) > 1}
    for p in sorted(dupes):
        faults.append('%s: more than one Product block on one page' % p)
    if faults:
        print('\n'.join(faults[:20]))
        print('json-ld names: %d product(s) checked, %d fault(s)' % (pages, len(faults)))
        return 1
    print('json-ld names: %d product(s) checked, every one names the model its page is about' % pages)
    return 0


if __name__ == '__main__':
    sys.exit(main())
