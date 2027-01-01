#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""«أقدم قراية» on a section page is the oldest read among that section's product pages.

Main, 1 Jan 2027: the mobiles hub claimed an oldest read of 25 December while six pages under it
said 19 December. The line existed and was computed, but from a narrower set than the pages a reader
can actually open, so the number on the hub was not the number on the pages. This writer and
check-read-recency.py read the same thing — each product page's own price box — so they cannot
disagree again.

    python3 build/hub-oldest-from-pages.py [--apply]
"""
import datetime
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
          'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
DATE = r'(\d{1,2})\s+(' + '|'.join(MONTHS) + r')\s+(\d{4})'
PBX = re.compile(r'class="pbx".{0,600}?مقروء\s+' + DATE, re.S)
LINE = re.compile(r'(أقدم قراية:\s*(?:<b>)?\s*)' + DATE + r'((?:\s*</b>)?)')


def ar(d):
    months = {v: k for k, v in MONTHS.items()}
    return '%d %s %d' % (d.day, months[d.month], d.year)


def main():
    oldest = {}
    for p in glob.glob('prices/**/*.html', recursive=True):
        parts = p.split('/')
        if len(parts) < 3 or parts[-1] == 'index.html':
            continue
        s = open(p, encoding='utf-8', errors='ignore').read()
        m = PBX.search(s)
        if not m:
            continue
        when = datetime.date(int(m.group(3)), MONTHS[m.group(2)], int(m.group(1)))
        sec = parts[1]
        if sec not in oldest or when < oldest[sec]:
            oldest[sec] = when
    changed = 0
    for sec, when in sorted(oldest.items()):
        hub = 'prices/%s/index.html' % sec
        if not os.path.exists(hub):
            continue
        s = open(hub, encoding='utf-8').read()
        m = LINE.search(s)
        if not m:
            # some hubs were written with the phrase and no date at all: "أقدم قراية: ."
            empty = re.search(r'(أقدم قراية:\s*)(?=\s*(?:\.|</p>|·))', s)
            if not empty:
                # the phrase was dropped entirely and the sentence ends on a bare "· ."
                broken = re.search(r'(<p class="sub readline">[^<]*?)·\s*\.\s*</p>', s)
                if broken:
                    new = (s[:broken.start()] + broken.group(1) + '· أقدم قراية: <b>'
                           + ar(when) + '</b>.</p>' + s[broken.end():])
                    changed += 1
                    if APPLY:
                        open(hub, 'w', encoding='utf-8').write(new)
                    continue
            if not empty:
                continue
            new = s[:empty.end()] + '<b>' + ar(when) + '</b>' + s[empty.end():]
            changed += 1
            if APPLY:
                open(hub, 'w', encoding='utf-8').write(new)
            continue
        stated = '%s %s %s' % (m.group(2), m.group(3), m.group(4))
        if stated == ar(when):
            continue
        new = s[:m.start()] + m.group(1) + ar(when) + (m.group(5) or '') + s[m.end():]
        if new != s:
            changed += 1
            if APPLY:
                open(hub, 'w', encoding='utf-8').write(new)
    print('hub oldest %s: %d section pages' % ('written' if APPLY else '[dry]', changed))


if __name__ == '__main__':
    main()
