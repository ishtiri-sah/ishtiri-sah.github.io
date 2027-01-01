#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page's own read date, everywhere the page states it.

Main, 1 Jan 2027: six mobiles pages showed «آخر قراية ١٩ ديسمبر ٢٠٢٦» in their description while the
price box on the same page said the price was read on 31 December. The read happened; the sentence
that describes it was written before it and never rewritten. A page that understates its own read is
as wrong as one that overstates it — it tells the reader the price is older than it is.

The price box is the page's statement of its newest read (the reader sees it), so every other date
phrase on the page — meta description, og description, JSON-LD text — is brought up to it. Nothing is
moved backwards, and a page with no price box is left alone.

    python3 build/sync-read-dates.py [--apply]
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
APPLY = '--apply' in sys.argv
MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
          'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
DATE = r'\d{1,2}\s+(?:' + '|'.join(MONTHS) + r')\s+\d{4}'
PBX = re.compile(r'class="pbx".{0,600}?مقروء\s+(' + DATE + r')', re.S)


def key(d):
    m = re.match(r'(\d{1,2})\s+(\S+)\s+(\d{4})', d.strip())
    return (int(m.group(3)), MONTHS[m.group(2)], int(m.group(1))) if m else (0, 0, 0)


def main():
    changed = 0
    for dp, dn, fn in os.walk('.'):
        dn[:] = [d for d in dn if d not in {'.git', 'assets', 'img', 'node_modules', 'downloads', 'build'}]
        for f in fn:
            if not f.endswith('.html'):
                continue
            rel = os.path.join(dp, f)[2:].replace(os.sep, '/')
            if not rel.startswith('prices/') or rel.endswith('index.html'):
                continue
            s = open(rel, encoding='utf-8', errors='ignore').read()
            m = PBX.search(s)
            if not m:
                continue
            newest = m.group(1)
            out = s
            for phrase in ('آخر قراية', 'آخر قراءة', 'مقروء', 'مقروءة'):
                pat = re.compile(r'(' + phrase + r'\s*)(' + DATE + r')')
                def rep(mm):
                    return mm.group(1) + (newest if key(mm.group(2)) < key(newest) else mm.group(2))
                out = pat.sub(rep, out)
            if out != s:
                changed += 1
                if APPLY:
                    open(rel, 'w', encoding='utf-8').write(out)
    print('read dates %s: %d pages' % ('synced' if APPLY else '[dry]', changed))


if __name__ == '__main__':
    main()
