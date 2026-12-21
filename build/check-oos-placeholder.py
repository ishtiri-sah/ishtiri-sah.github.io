#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""An out-of-stock page keeps its dated price: a «السعر بيتحدّث» placeholder on it is a fault."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'build', 'data', 'unavailable-now.json')


def main():
    data = json.load(open(DATA, encoding='utf-8'))
    checked = faults = 0
    for key in data:
        path = os.path.join(ROOT, 'prices', key + '.html')
        if not os.path.exists(path):
            continue
        checked += 1
        t = open(path, encoding='utf-8').read()
        if 'data-stale="1"' in t:
            faults += 1
            if faults <= 15:
                print('  prices/%s.html keeps a placeholder instead of its dated price' % key)
    print('out-of-stock pages: %d checked · %d with a placeholder' % (checked, faults))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
