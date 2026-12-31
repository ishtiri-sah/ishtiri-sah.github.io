#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""An alternatives block belongs on an out-of-stock page only: next to a live price it says «this ran out»."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'build', 'data', 'unavailable-now.json')


def main():
    data = json.load(open(DATA, encoding='utf-8'))
    faults = checked = 0
    for path in __import__('glob').glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        t = open(path, encoding='utf-8').read()
        if '<!--alternatives:start-->' not in t and '<!--alt-current-->' not in t:
            continue
        checked += 1
        key = rel[len('prices/'):-len('.html')]
        if key not in data:
            faults += 1
            print('  %s carries an alternatives block but is not out of stock' % rel)
    print('alternatives scope: %d pages with a block · %d faults' % (checked, faults))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
