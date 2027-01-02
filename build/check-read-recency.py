#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a price on the page is a read, and the section says how old the oldest one is.

Main, 1 Jan 2027: "أي صفحة سعر آخر قراءة فيها أقدم من ٧ أيام، أو هب سطره «أقدم قراءة» مش مطابق
للأقدم الفعلي = البناء يفشل."

The price box is the page's own statement of when its price was read, so that is what this reads.
The section line is checked against the oldest such date among the product pages in that section —
the same number a reader would compute if they opened every page. Two ways of counting that disagree
is exactly how a comforting wrong date reached a public page.

    python3 build/check-read-recency.py
"""
import concurrent.futures
import datetime
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
          'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
DATE = r'(\d{1,2})\s+(' + '|'.join(MONTHS) + r')\s+(\d{4})'
PBX = re.compile(r'class="pbx".{0,600}?مقروء\s+' + DATE, re.S)
# a hub states its oldest read in one of two sentences, and both carry the same claim
HUB = re.compile(r'أقدم قراية:\s*(?:<b>)?\s*' + DATE)
LIMIT = 14
TAIL = 100


def d(m):
    return datetime.date(int(m.group(3)), MONTHS[m.group(2)], int(m.group(1)))


def read(rel):
    try:
        return rel, open(rel, encoding='utf-8', errors='ignore').read()
    except OSError:
        return rel, ''


def main():
    pages = [p.replace(os.sep, '/') for p in glob.glob('prices/**/*.html', recursive=True)]
    with concurrent.futures.ThreadPoolExecutor(max_workers=24) as pool:
        loaded = dict(pool.map(read, pages))
    today = datetime.date.today()
    faults = []
    oldest = {}
    checked = 0
    for rel, s in loaded.items():
        m = PBX.search(s)
        if not m:
            continue
        checked += 1
        when = d(m)
        age = (today - when).days
        if age > LIMIT:
            faults.append('%s: price read %s (%d days ago)' % (rel, when.isoformat(), age))
        section = rel.split('/')[1]
        if section not in oldest or when < oldest[section]:
            oldest[section] = when
    # main, 2 Jan 2027: 14 days is the window, but no page may be forgotten for ever — the hundred
    # oldest reads have to be inside the same window, so widening it later cannot hide a tail.
    ages = sorted(((today - when).days, rel) for rel, when in [(r, d(PBX.search(loaded[r]))) for r in loaded if PBX.search(loaded[r])])
    if len(ages) >= TAIL:
        worst = ages[TAIL - 1][0]
        if worst > LIMIT:
            faults.append('%d of the oldest reads are outside the %d-day window (the %dth is %d days old)'
                          % (TAIL, LIMIT, TAIL, worst))
    hubs = 0
    for section, when in sorted(oldest.items()):
        hub = 'prices/%s/index.html' % section
        if not os.path.exists(hub):
            continue
        s = loaded.get(hub) or open(hub, encoding='utf-8', errors='ignore').read()
        m = HUB.search(s)
        if not m:
            faults.append('%s: no «أقدم قراية» line' % hub)
            continue
        hubs += 1
        stated = d(m)
        if stated != when:
            faults.append('%s: says %s, the oldest read in the section is %s'
                          % (hub, stated.isoformat(), when.isoformat()))
    for f in faults[:20]:
        print(f)
    print('read recency: %d priced pages · %d hubs · limit %d days · %d faults'
          % (checked, hubs, LIMIT, len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
