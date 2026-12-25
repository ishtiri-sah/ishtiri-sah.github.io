#!/usr/bin/env python3
"""Gate: a "نزل من X لـY" sentence must be a change the log can actually support.

Main, 22 Dec: the iphone page announced a fall from 63,299 to 3,516 in one day - a 94% drop that
never happened, produced by a history row with no source and no store. A change claim needs:
  - the direction to match the two numbers,
  - the drop to stay above 40% of the old price (a deeper one-step fall is a bad read until a
    second read confirms it, and it must not be published as a price movement),
  - both readings to come from the same store and the same product URL,
  - the newest reading to be the price on the page.
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
CHANGE = re.compile(r'آخر تغيير:\s*(نزل|طلع) من ([\d,]+) لـ([\d,]+) جنيه')
FLOOR = 0.40
CEILING = 2.50  # a one-step rise beyond this is a bad earlier row, not a price movement
STORE_ALIAS = {'رنين': 'raneen', 'سامسونج': 'samsung', 'سامسونج مصر': 'samsung'}


def store_of(o):
    s = (o.get('store') or '').strip().lower()
    return STORE_ALIAS.get(s, s)


def url_of(o):
    return (o.get('source') or '').strip().rstrip('/')


def main():
    hist = {}
    for line in open(LOG, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        o = json.loads(line)
        if str(o.get('page', '')).startswith('prices/') and not (o.get('source') or '').strip() \
                and not (o.get('store') or '').strip():
            continue
        hist.setdefault(o['page'], []).append(o)
    for v in hist.values():
        v.sort(key=lambda o: o['read_at'])

    checked, faults = 0, []
    for p in glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True):
        if p.endswith('index.html'):
            continue
        rel = os.path.relpath(p, ROOT)
        html = open(p, encoding='utf-8').read()
        m = CHANGE.search(html)
        if not m:
            continue
        checked += 1
        direction, old, new = m.group(1), int(m.group(2).replace(',', '')), int(m.group(3).replace(',', ''))
        if direction == 'نزل' and new >= old:
            faults.append('%s: says it fell from %d to %d' % (rel, old, new))
        if direction == 'طلع' and new <= old:
            faults.append('%s: says it rose from %d to %d' % (rel, old, new))
        if direction == 'نزل' and old and new < FLOOR * old:
            faults.append('%s: claims a %.0f%% one-step fall (%d to %d) - a read like that needs confirming'
                          % (rel, 100.0 * (old - new) / old, old, new))
        if direction == 'طلع' and old and new > CEILING * old:
            faults.append('%s: claims a %.1fx one-step rise (%d to %d) - an earlier read like that is wrong'
                          % (rel, 1.0 * new / old, old, new))
        rows = hist.get(rel, [])
        if len(rows) >= 2:
            # «آخر تغيير» is the last change, not the last two rows: a page read twice at the
            # same price has two rows and no change between them (25 Dec, after the log was
            # deduplicated and every one of these sentences started to look wrong)
            b = rows[-1]
            a = None
            for o in reversed(rows[:-1]):
                if o.get('price') != b.get('price'):
                    a = o
                    break
            if a is None:
                a = rows[-2]
            if store_of(a) and store_of(b) and store_of(a) != store_of(b):
                faults.append('%s: the change mixes two stores (%s then %s)'
                              % (rel, a.get('store'), b.get('store')))
            if url_of(a) and url_of(b) and url_of(a) != url_of(b):
                faults.append('%s: the change mixes two product URLs' % rel)
            if a.get('price') != old or b.get('price') != new:
                faults.append('%s: the sentence says %d to %d, the log says %s to %s'
                              % (rel, old, new, a.get('price'), b.get('price')))
    if faults:
        print('change claims: %d fault(s) in %d page(s)' % (len(faults), checked))
        for f in faults[:20]:
            print('  ' + f)
        return 1
    print('change claims: %d page(s) announce a change, every one matches the log and the direction' % checked)
    return 0


if __name__ == '__main__':
    sys.exit(main())
