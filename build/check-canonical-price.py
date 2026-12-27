#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Two pages that canonical to the same page must not show two prices for it."""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAN = re.compile(r'rel="canonical" href="https://ishtiri-sah\.github\.io/([^"]+)"')
PNUM = re.compile(r'<p class="pnum"(?![^>]*data-stale)[^>]*>\s*([\d,]+)\s*جنيه')


def main():
    price = {}
    faults = []
    for path in sorted(glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)):
        if '/.git/' in path:
            continue
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        t = open(path, encoding='utf-8').read()
        m = CAN.search(t)
        if not m or m.group(1) == rel:
            continue
        p = PNUM.search(t)
        if not p:
            continue
        own = int(p.group(1).replace(',', ''))
        price[rel] = (m.group(1), own)
    for rel, (target, own) in price.items():
        tp = os.path.join(ROOT, target)
        if not os.path.exists(tp):
            continue
        q = PNUM.search(open(tp, encoding='utf-8').read())
        if not q:
            continue
        canon = int(q.group(1).replace(',', ''))
        if canon != own:
            faults.append('%s shows %s but its canonical %s shows %s'
                          % (rel, '{:,}'.format(own), target, '{:,}'.format(canon)))
    for f in faults[:15]:
        print(' ', f)
    print('canonical price: %d duplicate pages checked · %d faults' % (len(price), len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
