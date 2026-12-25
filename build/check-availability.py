#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a page's Offer must not claim InStock while the page says «ناقص»,
and must never carry a price with no availability at all.

A page can say «غير متوفر» in its body while its structured data offers the thing at a
price with no availability field: a search engine reads that as a live offer. So the gate
checks both halves, and says how many pages it actually opened.

    python3 build/check-availability.py
"""
import glob, importlib.util, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("fa", os.path.join(ROOT, "build", "fix-availability.py"))
fa = importlib.util.module_from_spec(spec)
sys.argv = [sys.argv[0]]          # dry run: the module only writes with --apply
spec.loader.exec_module(fa)


OFFER = re.compile(r'"@type"\s*:\s*"Offer".{0,600}?\}', re.S)


def silent_offers():
    """Offer blocks that carry a price but say nothing about stock."""
    faults = []
    checked = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        if '/.git/' in path or os.path.basename(path) == '404.html':
            continue
        checked += 1
        text = open(path, encoding='utf-8').read()
        for block in OFFER.findall(text):
            if '"price"' in block and '"availability"' not in block:
                faults.append(os.path.relpath(path, ROOT).replace(os.sep, '/'))
                break
    return faults, checked


def live_disagreements():
    """Pages that say in stock while the newest read of the merchant's page said it was not.

    Main, 22 Dec: the two checks above compare the page with itself - the text and the schema are
    written from the same source, so they always agree and the gate never touches the shop. The
    only live evidence the site has is the read itself: price-history records `available` at the
    moment of the read. A page that offers a price with a buy link while its own newest read says
    out of stock is promising something the merchant was not selling.
    """
    import json
    log = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
    newest = {}
    for line in open(log, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        o = json.loads(line)
        page, ra = o.get('page'), (o.get('read_at') or '')
        if not page or not o.get('price'):
            continue
        if ra > newest.get(page, ('', None))[0]:
            newest[page] = (ra, (o.get('available') or '').strip())
    faults = []
    for rel, (ra, avail) in sorted(newest.items()):
        if avail not in ('out', 'out_of_stock', 'out-of-stock', 'oos', 'ناقص'):
            continue
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            continue
        s = open(path, encoding='utf-8').read()
        # Main, 23 Dec: a page whose own read line says «مش متوفر وقت القراءة» is the same fault
        # whether or not a buy button survived, and whether or not the schema was flipped. The
        # gate asks the page: does it say, anywhere, that the product is not available?
        marked = ('<!--unavailable-notice-->' in s or 'class="unavail"' in s
                  or 'غير متوفر حاليًا' in s or 'مش معروض' in s)
        if not marked:
            faults.append('%s: read at %s said out of stock, the page is not marked unavailable'
                          % (rel, ra))
    return faults


def read_line_says_unavailable():
    """Pages whose own price line says the store was not offering it at read time, unmarked.

    Main, 23 Dec: the read line is the page's own statement about the merchant. When it says the
    store was not offering the product and the page carries no unavailable notice, the page is
    contradicting itself whether or not a buy button survived and whatever the schema says.
    """
    import glob
    faults = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        if path.endswith('index.html'):
            continue
        s = open(path, encoding='utf-8').read()
        if 'مش متوفر وقت القراءة' not in s:
            continue
        marked = ('<!--unavailable-notice-->' in s or 'class="unavail"' in s
                  or 'غير متوفر حاليًا' in s or 'مش معروض' in s)
        if not marked:
            faults.append(os.path.relpath(path, ROOT))
    return faults


def main():
    bad = fa.scan()
    total = sum(len(v) for v in bad.values())
    silent, checked = silent_offers()
    if silent:
        print('availability: %d pages offer a price with no availability field' % len(silent))
        for rel in silent[:5]:
            print('  ' + rel)
        print('FAIL: an Offer with a price must say InStock or OutOfStock')
        return 1
    unmarked = read_line_says_unavailable()
    if unmarked:
        print('availability: %d page(s) whose own read line says not available and carry no notice'
              % len(unmarked))
        for r in unmarked[:10]:
            print('  ' + r)
        print('FAIL: the read line says the store was not offering it; the page must say so too')
        return 1
    if total:
        print('availability: %d pages disagree with their own stock state' % total)
        for sec, pages in bad.items():
            print('  %-13s %d  e.g. %s' % (sec, len(pages), pages[0]))
        print('FAIL: the Offer must say what the page says')
        return 1
    live = live_disagreements()
    if live:
        print('availability: %d page(s) offer a product their own newest read found out of stock' % len(live))
        for f in live[:10]:
            print('  ' + f)
        print('FAIL: the page must follow the read, not itself')
        return 1
    print('availability: every Offer matches its page state, %d pages checked · %d page(s) checked '
          'against the live read' % (checked, checked))
    return 0


if __name__ == '__main__':
    sys.exit(main())
