#!/usr/bin/env python3
"""The one place a read is written to price-history.jsonl, and the only place it can be written twice.

Main, 22 Dec: apply-reads and record-price both logged the same read, a minute apart in spelling
("2026-12-22T20:05" and "2026-12-22T20:05:00") and with the store named two ways ("رنين" and
"raneen"). Every read became two rows, so a page's history counted two readings where a person
took one.

The rule is not "only one script writes" - a new script next month would break that again. It is
that writing is idempotent: the key is (page, price, minute) with the store normalised before the
key is built, and a row whose key is already there is a no-op.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
ALIAS = {
    'raneen': 'رنين',
    '2b': '2B',
    'samsung': 'سامسونج مصر',
    'سامسونج': 'سامسونج مصر',
}


def norm_store(store):
    s = (store or '').strip()
    return ALIAS.get(s.lower(), s)


def minute(read_at):
    """A read time cut to the minute, whatever spelling the writer used."""
    s = (read_at or '').strip()
    if len(s) >= 16:
        return s[:16]
    return s


def key(row):
    try:
        price = int(float(row.get('price') or 0))
    except (TypeError, ValueError):
        price = 0
    return (row.get('page'), price, minute(row.get('read_at')))


def load_keys():
    keys = set()
    if not os.path.exists(LOG):
        return keys
    for line in open(LOG, encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        try:
            o = json.loads(line)
        except ValueError:
            continue
        keys.add(key(o))
    return keys


def append(rows):
    """Write the rows whose key is new. Returns (written, skipped)."""
    keys = load_keys()
    written, skipped = 0, 0
    out = []
    updates = {}
    for row in rows:
        row = dict(row)
        row['store'] = norm_store(row.get('store'))
        row['read_at'] = minute(row.get('read_at'))
        k = key(row)
        if k in keys:
            # the same read, logged twice: if the later one knows the product is out of stock and
            # the stored row claims in stock, the stored row is corrected rather than left wrong
            if (row.get('available') or '') in ('out', 'out_of_stock', 'oos'):
                updates[k] = row
            skipped += 1
            continue
        keys.add(k)
        out.append(json.dumps(row, ensure_ascii=False))
        written += 1
    if out:
        with open(LOG, 'a', encoding='utf-8') as fh:
            for line in out:
                fh.write(line + '\n')
    if updates:
        lines = []
        for line in open(LOG, encoding='utf-8'):
            s = line.strip()
            if not s:
                continue
            try:
                o = json.loads(s)
            except ValueError:
                lines.append(s)
                continue
            k = key(o)
            if k in updates:
                o['available'] = updates[k].get('available')
                s = json.dumps(o, ensure_ascii=False)
                updates.pop(k)
            lines.append(s)
        with open(LOG, 'w', encoding='utf-8') as fh:
            fh.write('\n'.join(lines) + '\n')
    return written, skipped
