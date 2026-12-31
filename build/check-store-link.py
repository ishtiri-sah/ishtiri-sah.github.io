#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a page that shows a store price must let the reader reach that product.

main, 31 Dec: 189 pages printed «السعر على رنين 554 جنيه» and offered nothing to click — the only
store link on them was an image on the store's CDN. A price the reader cannot act on is a dead end:
it says what the thing costs and then leaves them to search for it.

So: every page carrying a price box with a number in it must carry `<a class="pbtn" href="...">`
pointing at the store the price is attributed to. A page that says the price is not available, or
whose box names no store, is out of scope.

    python3 build/check-store-link.py
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

BOX = re.compile(r'<div class="pbx".*?</div>', re.S)
PNUM = re.compile(r'class="pnum"[^>]*>\s*[\d,٠-٩]')
LABEL = re.compile(r'class="plab"[^>]*>([^<]*)')
SRC = re.compile(r'class="psrc"[^>]*>([^<]*)')
PBTN = re.compile(r'<a class="pbtn"[^>]*href="(https?://[^"]+)"')

# the store a price is attributed to, and the host its product link must be on. A label not in
# this map only has to link somewhere off this site: guessing a host would fail pages that are fine.
HOSTS = {
    '2b': ('2b.com.eg',),
    'رنين': ('raneen.com',),
    'raneen': ('raneen.com',),
    'سامسونج مصر': ('samsung.com',),
    'متجر سامسونج مصر': ('samsung.com',),
    'btech': ('btech.com',),
    'أمازون': ('amazon.',),
    'amazon': ('amazon.',),
    'نون': ('noon.com',),
    'jumia': ('jumia.',),
}


def host_ok(label, url):
    key = label.strip().lower()
    for name, hosts in HOSTS.items():
        if name in key or key in name:
            return any(h in url for h in hosts)
    return True


def main():
    checked = 0
    faults = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        if path.endswith('index.html'):
            continue
        text = open(path, encoding='utf-8', errors='replace').read()
        m = BOX.search(text)
        if not m:
            continue
        box = m.group(0)
        if not PNUM.search(box):
            continue                      # no number shown: nothing to reach
        checked += 1
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        lab = LABEL.search(box)
        label = lab.group(1) if lab else ''
        # an out-of-stock page quotes the last price it saw; it is not offering the reader a buy,
        # so it is not the defect this gate is about
        if 'آخر سعر' in label:
            checked -= 1
            continue
        # a page the store is not selling shows the last price it saw; it is not offering a buy,
        # so a missing button is the honest state, not the defect this gate is about
        if 'مش متوفر وقت القراءة' in box or 'غير متوفر حاليًا' in box:
            checked -= 1
            continue
        if not label:
            src = SRC.search(box)
            label = (src.group(1).split('·')[0] if src else '').strip()
        btns = PBTN.findall(box) or PBTN.findall(text)
        if not btns:
            faults.append('%s: shows a price on «%s» with no product link' % (rel, label.strip()))
            continue
        if label and not any(host_ok(label, u) for u in btns):
            faults.append('%s: price is «%s» but the link goes to %s' % (rel, label.strip(), btns[0]))
    for f in faults[:25]:
        print('FAULT ' + f)
    print('store link: %d page(s) show a store price · %d fault(s)' % (checked, len(faults)))
    if checked == 0:
        print('FAULT store link: no priced page was read, so this run proves nothing')
        return 1
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
