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
    if total:
        print('availability: %d pages disagree with their own stock state' % total)
        for sec, pages in bad.items():
            print('  %-13s %d  e.g. %s' % (sec, len(pages), pages[0]))
        print('FAIL: the Offer must say what the page says')
        return 1
    print('availability: every Offer matches its page state, %d pages checked' % checked)
    return 0


if __name__ == '__main__':
    sys.exit(main())
