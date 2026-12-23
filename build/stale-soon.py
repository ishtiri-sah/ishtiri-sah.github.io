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
    # main, 22 Dec: the first version of this counted prices/**/*.html with a price box and nothing
    # else, so 62 guide pages that print a price and a read date were invisible to it and it said
    # "0 at six days" while 9 of them were a week old. Every page that shows a price is counted
    # now, and the kind is reported so a wrong number can be traced to the pages it came from.
    on_site, kinds = set(), {}
    GUIDE_DATE = re.compile(r'مقروء \d{1,2} (يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر) \d{4}')
    for p in glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True):
        rel = os.path.relpath(p, ROOT)
        if rel.startswith('build' + os.sep) or rel.startswith('.'):
            continue
        s = open(p, encoding='utf-8').read()
        if 'data-delisted="1"' in s:
            continue
        # a box marked data-stale shows no number - it says "السعر بيتحدّث، شوفه على المتجر" - so
        # the page is not showing a price and does not belong in this count (main, 22 Dec: the
        # number must mean what it says)
        has_box = bool(re.search(r'class="pnum"(?![^>]*data-stale)[^>]*>\s*[\d,]+\s*جنيه', s))
        # a guide shows its prices in priceline blocks; the date alone proves nothing, since a
        # page with a hidden price still carries the sentence "مقروء <date>"
        has_guide_price = 'class="priceline"' in s and bool(GUIDE_DATE.search(s))
        if not (has_box or has_guide_price):
            continue
        on_site.add(rel)
        if rel.startswith('prices' + os.sep):
            kinds[rel] = 'section' if rel.endswith('index.html') else 'product'
        else:
            kinds[rel] = 'guide'
    # a guide's age is the oldest stamp on the prices it shows, not its own history line: main,
    # 23 Dec - c61.html was reported 8 days old while both of its pricelines had been read that
    # morning, because the guide's own log entry was a week old and the prices were not
    MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
              'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
    STAMP = re.compile(r'class="stamp">[^<]*?(\d{1,2})\s+(\S+)\s+(\d{4})')
    for rel in on_site:
        if kinds.get(rel) != 'guide':
            continue
        text = open(os.path.join(ROOT, rel), encoding='utf-8').read()
        shown = ['%s-%02d-%02d' % (y, MONTHS[m], int(d)) for d, m, y in STAMP.findall(text) if m in MONTHS]
        if shown:
            newest[rel] = min(shown)   # the oldest price the page still shows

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
    by_kind = {}
    for p in on_site:
        k = kinds.get(p, 'other')
        by_kind.setdefault(k, [0, 0])
        by_kind[k][0] += 1
    for age, p, d in soon:
        by_kind.setdefault(kinds.get(p, 'other'), [0, 0])[1] += 1
    print('stale soon: %d pages show a price (%s), %d at six days or more'
          % (len(on_site), ', '.join('%s %d' % (k, v[0]) for k, v in sorted(by_kind.items())), len(soon)))
    if soon:
        print('  at six days or more by kind: %s'
              % ', '.join('%s %d' % (k, v[1]) for k, v in sorted(by_kind.items()) if v[1]))
    for age, p, d in soon[:LIMIT]:
        print('  %d days  %s  (read %s)' % (age, p, d))
    if soon:
        days = sorted({a for a, _, _ in soon})
        print('  ages present: %s' % ', '.join(str(d) for d in days))
    return 0


if __name__ == '__main__':
    sys.exit(main())
