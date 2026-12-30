#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A read that found no published price is a fact, and it is not a price row.

main, 30 Dec: the 344L fridge was read on a store that publishes no price, and the read was
hand-written into price-history.jsonl with price null. That one row killed check-one-price with
float(None) and the one-price gate could not run at all. A price row must carry a price; a read
that settled nothing goes here instead, with the page, the date and what the store showed.

    python3 build/log-no-price-read.py --page prices/x.html --read-at 2026-12-30T00:00 \
        --reason "المتجر مش ناشر سعر" [--source URL] [--apply]
"""
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'build', 'data', 'no-price-reads.jsonl')


def arg(name):
    for i, a in enumerate(sys.argv):
        if a == name and i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return None


def main():
    page, read_at, reason = arg('--page'), arg('--read-at'), arg('--reason')
    if not page or not read_at or not reason:
        print('need --page, --read-at and --reason')
        return 2
    row = {'page': page, 'read_at': read_at[:16], 'reason': reason,
           'source': arg('--source') or '',
           'logged_at': datetime.datetime.now().isoformat(timespec='seconds')}
    print('no price read: %s at %s — %s' % (page, row['read_at'], reason))
    if '--apply' in sys.argv:
        with open(OUT, 'a', encoding='utf-8') as f:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')
        print('written to build/data/no-price-reads.jsonl')
    return 0


if __name__ == '__main__':
    sys.exit(main())
