#!/usr/bin/env python3
"""Gate: no read is logged twice.

Main, 22 Dec: apply-reads and record-price each wrote a row for the same read, a minute apart in
spelling and with the store named two ways, so 1,715 rows were duplicates of reads that already
existed and every history block counted more readings than anyone took. Writes now go through
build/readlog.py, whose key is (page, price, minute) with the store normalised first. This gate
holds the file to that rule: any two rows sharing a key inside the last 24 hours fails the build.
"""
import datetime
import importlib.util
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
WINDOW_HOURS = 24


def main():
    spec = importlib.util.spec_from_file_location('readlog', os.path.join(ROOT, 'build', 'readlog.py'))
    rl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rl)

    cutoff = (datetime.datetime.now() - datetime.timedelta(hours=WINDOW_HOURS)).isoformat()[:16]
    seen, dups = {}, []
    total = 0
    for line in open(LOG, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        total += 1
        o = json.loads(line)
        if rl.minute(o.get('read_at')) < cutoff:
            continue
        k = rl.key(o)
        if k in seen:
            dups.append('%s %s at %s (rows %s and %s)' % (k[0], k[1], k[2], seen[k], o.get('logged_at')))
        else:
            seen[k] = o.get('logged_at')
    if dups:
        print('duplicate reads: %d in the last %dh, of %d rows' % (len(dups), WINDOW_HOURS, total))
        for d in dups[:15]:
            print('  ' + d)
        return 1
    print('duplicate reads: 0 in the last %dh (%d rows in the log)' % (WINDOW_HOURS, total))
    return 0


if __name__ == '__main__':
    sys.exit(main())
