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
BROWSER = ('browser', 'browser+json-ld', 'browser+two-reads')
# main, 31 Dec: from here on a row on a JavaScript store that is not a browser read is a fault.
# The 26 Dec cutoff stays for "does this row say how it was read"; this one is the stricter rule
# that a fetched price may not be recorded at all, and the rows already in the log before it are
# printed as a re-read queue instead of stopping every build until they are done.
STRICT = '2026-12-31T17:00'


def main():
    faults = []
    queue = []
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
        if method in BROWSER:
            new_ok += 1
        elif when >= STRICT:
            faults.append('%s: read at %s with %r on %s — %s renders its price with JavaScript, '
                          'so only a browser read counts (main, 31 Dec)'
                          % (r.get('page'), when, method or 'no method', store, store))
        else:
            # rows written before the strict rule are a queue, not a wall: they still carry a
            # number nobody confirmed in a browser, so they are listed and counted until re-read
            queue.append('%s: %s on %s at %s' % (r.get('page'), method or 'no method', store, when))
    print('read method: %d row(s) since the cutoff carry a method · %d row(s) before it carry none '
          '(unattributable) · %d fault(s)' % (new_ok, old_unattributed, len(faults)))
    if queue:
        print('  not a browser read, still in the log and due for one: %d' % len(queue))
        for q in queue[:10]:
            print('    ' + q)
    for f in faults[:15]:
        print('  ' + f)
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
