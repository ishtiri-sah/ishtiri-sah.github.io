#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pages that are about to go stale: six days without a read, seven is the line.

Main, 22 Dec: if raneen stays blocked, the pages read on 21 December pass seven days on 28 Dec.
This reports the size of that risk before it happens, per day, so the daily report can say how many
pages would be hidden tomorrow if nothing were read.

    python3 build/stale-soon.py [--limit 10]
"""
import datetime, glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIMIT = 10
for i, a in enumerate(sys.argv):
    if a == '--limit' and i + 1 < len(sys.argv):
        LIMIT = int(sys.argv[i + 1])


def main():
    today = datetime.date.today()
    newest = {}
    for line in open(os.path.join(ROOT, 'build', 'data', 'price-history.jsonl'), encoding='utf-8'):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        p, s = o.get('page'), (o.get('source') or '')
        if not p or not o.get('price') or not s.startswith('http'):
            continue
        d = (o.get('read_at') or '')[:10]
        if d > newest.get(p, ''):
            newest[p] = d
    on_site = set()
    for p in glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True):
        rel = os.path.relpath(p, ROOT)
        s = open(p, encoding='utf-8').read()
        if 'data-delisted="1"' in s:
            continue
        if re.search(r'class="pnum"', s):
            on_site.add(rel)
    buckets = {}
    soon = []
    for p in sorted(on_site):
        d = newest.get(p)
        if not d:
            buckets['never read'] = buckets.get('never read', 0) + 1
            continue
        age = (today - datetime.date(*map(int, d.split('-')))).days
        buckets[age] = buckets.get(age, 0) + 1
        if age >= 6:
            soon.append((age, p, d))
    soon.sort(reverse=True)
    print('stale soon: %d pages on the site, %d at six days or more'
          % (len(on_site), len(soon)))
    for age, p, d in soon[:LIMIT]:
        print('  %d days  %s  (read %s)' % (age, p, d))
    if soon:
        days = sorted({a for a, _, _ in soon})
        print('  ages present: %s' % ', '.join(str(d) for d in days))
    return 0


if __name__ == '__main__':
    sys.exit(main())
