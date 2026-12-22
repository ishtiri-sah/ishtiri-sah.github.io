#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A price that collapses against the page's own history is held back, not published.

Main, 22 Dec: the suspect number is not published before it is confirmed. The page keeps the last
confirmed price with that price's own date, and the new number goes to build/data/suspect-prices.jsonl
as a reading waiting for a second look. A wrong number on a page is worse than an old number with its
date, because the old one is still true about when it was read.

    python3 build/revert-suspect-prices.py [--apply]
"""
import datetime, glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
SHARE = 0.20
SUSPECT = os.path.join(ROOT, 'build', 'data', 'suspect-prices.jsonl')


def confirmed_before_today():
    """page -> (price, read_at) of the newest reading before today."""
    out = {}
    today = datetime.date.today().isoformat()
    for line in open(os.path.join(ROOT, 'build', 'data', 'price-history.jsonl'), encoding='utf-8'):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        p, price, at = o.get('page'), o.get('price'), (o.get('read_at') or '')
        if not p or not price or at[:10] >= today:
            continue
        if p not in out or at > out[p][1]:
            out[p] = (price, at)
    return out


def main():
    prev = confirmed_before_today()
    held = []
    for path in glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True):
        if path.endswith('index.html'):
            continue
        s = open(path, encoding='utf-8').read()
        if 'data-delisted="1"' in s:
            continue
        m = re.search(r'<p class="pnum"[^>]*>\s*([\d,]+)\s*جنيه', s.translate(AR))
        if not m:
            continue
        rel = os.path.relpath(path, ROOT)
        price = int(m.group(1).replace(',', ''))
        before = prev.get(rel)
        if not before or price >= SHARE * before[0]:
            continue
        old_price, old_at = before
        held.append({'page': rel, 'suspect': price, 'kept': old_price, 'kept_read_at': old_at,
                     'held_at': datetime.datetime.now().isoformat(timespec='seconds')})
        if APPLY:
            new = re.sub(r'(<p class="pnum"[^>]*>)\s*[\d,]+\s*(جنيه)',
                         r'\g<1>%s \g<2>' % '{:,}'.format(int(old_price)), s, count=1)
            new = re.sub(r'"price":\s*"?[\d.]+"?', '"price": "%d"' % int(old_price), new, count=1)
            open(path, 'w', encoding='utf-8').write(new)
    if APPLY and held:
        with open(SUSPECT, 'a', encoding='utf-8') as fh:
            for h in held:
                fh.write(json.dumps(h, ensure_ascii=False) + '\n')
    print('suspect prices held back: %d page(s)%s'
          % (len(held), '' if APPLY else ' (dry run)'))
    for h in held[:10]:
        print('  %s: %d held, %d kept' % (h['page'], h['suspect'], h['kept']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
