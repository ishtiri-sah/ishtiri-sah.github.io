#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A price row says how it was read, and a fetch that never ran the page's script is not a read.

On 26 Dec the same 2B URL answered two ways: web_fetch at 06:19 gave 11,599 / 31%, the browser at
06:26 gave 12,999 / 30% — the store renders its price with JavaScript, so a fetched copy is a
different page. The article and the product page were corrected, but nothing in the build could
have caught the row, because a row did not say how it was read.

Rules:
  - a row read after the cutoff on a JavaScript store must carry `method`;
  - `method: web_fetch` on such a store is a fault: it has to be confirmed in a browser first.

Rows written before the cutoff carry no method and cannot be attributed; they are counted, not
failed, so the old data is visible without stopping the build.

    python3 build/check-read-method.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
CUTOFF = '2026-12-26T07:00'
JS_STORES = ('2b', 'btech', 'samsung')


def main():
    faults = []
    old_unattributed = 0
    new_ok = 0
    for line in open(LOG, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        store = str(r.get('store') or '').lower()
        if store not in JS_STORES:
            continue
        when = str(r.get('read_at') or '')
        method = r.get('method')
        if when < CUTOFF:
            if not method:
                old_unattributed += 1
            continue
        if not method:
            faults.append('%s: read at %s on %s and the row does not say how it was read'
                          % (r.get('page'), when, store))
        elif method == 'web_fetch':
            faults.append('%s: read at %s with web_fetch on %s — %s renders its price, '
                          'so this row is not a read until a browser confirms it'
                          % (r.get('page'), when, store, store))
        else:
            new_ok += 1
    print('read method: %d row(s) since the cutoff carry a method · %d row(s) before it carry none '
          '(unattributable) · %d fault(s)' % (new_ok, old_unattributed, len(faults)))
    for f in faults[:15]:
        print('  ' + f)
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
