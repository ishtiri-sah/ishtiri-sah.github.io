#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The read stamps the price pages must print, taken from the data, never typed in.

Any page that quotes a price has to carry the date and time that price was read.
Hard-coding that date means every rebuild quietly republishes an old read, so the
builders ask here instead:

    from read_stamp import price_stamp, specs_stamp
    s = price_stamp()   # newest phone/appliance snapshot in build/data/prices/
    # s -> {iso, date, clock, half, source}

price_stamp() reads the newest TSV (appliance snapshots are their own cadence and
are excluded, matching build-prices.py) and takes the read time from the file's own
timestamp column. specs_stamp() takes the read date recorded in samsung-specs.json.
"""
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'build', 'data')
MONTHS = {1: 'يناير', 2: 'فبراير', 3: 'مارس', 4: 'أبريل', 5: 'مايو', 6: 'يونيو',
          7: 'يوليو', 8: 'أغسطس', 9: 'سبتمبر', 10: 'أكتوبر', 11: 'نوفمبر', 12: 'ديسمبر'}


def _stamp(iso_ts):
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})', iso_ts)
    if not m:
        raise SystemExit('read-stamp: unreadable timestamp %r' % iso_ts)
    y, mo, d, hh, mm = (int(x) for x in m.groups())
    return dict(iso='%04d-%02d-%02d' % (y, mo, d),
                date='%d %s %d' % (d, MONTHS[mo], y),
                clock='%d:%02d' % (hh, mm),
                half='صباحاً' if hh < 12 else 'مساءً')


def price_stamp():
    files = [f for f in glob.glob(os.path.join(DATA, 'prices', '*.tsv'))
             if 'appliances' not in os.path.basename(f)]
    if not files:
        raise SystemExit('read-stamp: no price snapshot in build/data/prices/')
    newest = sorted(files)[-1]
    with open(newest, encoding='utf-8') as f:
        for line in f:
            parts = line.rstrip('\n').split('\t')
            if len(parts) >= 6 and parts[4].strip():
                s = _stamp(parts[4].strip())
                s['source'] = os.path.basename(newest)
                return s
    raise SystemExit('read-stamp: %s has no timestamp column' % newest)


def specs_stamp():
    path = os.path.join(DATA, 'samsung-specs.json')
    rows = json.load(open(path, encoding='utf-8'))
    ts = [r.get('read_at') for r in rows if r.get('read_at')]
    if not ts:
        raise SystemExit('read-stamp: samsung-specs.json has no read_at')
    s = _stamp(max(ts))
    s['source'] = 'samsung-specs.json'
    return s


if __name__ == '__main__':
    print('price:', price_stamp())
    print('specs:', specs_stamp())
