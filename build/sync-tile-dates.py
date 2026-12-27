#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A comparison tile quotes a shop page: its date is that product's newest logged read.

The tile's stamp is written by hand when the comparison page is built, and three things then fight
over it — the page's own read date, the shop page's date, and the log. c46/c60/c82 went back to
15 December on every build because five of their tiles quoted products with no read in the log
after that day while the page itself had been stamped later. One source, the log, is the fix.

    python3 build/sync-tile-dates.py [--apply]      # fix the tiles
    python3 build/sync-tile-dates.py --check        # the gate: exit 1 if a tile disagrees
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'ابريل': 4, 'مايو': 5, 'يونيو': 6,
          'يوليو': 7, 'أغسطس': 8, 'اغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'اكتوبر': 10,
          'نوفمبر': 11, 'ديسمبر': 12}
NAMES = {v: k for k, v in MONTHS.items()}
TILE = re.compile(r'<div class="priceline">.*?<a href="(https?://[^"]+)"[^>]*>[^<]*</a>'
                  r'<span class="stamp">(.*?)</span>', re.S)
STAMP = re.compile(r'(السعر مقروء\s*)(\d{1,2})\s+(\S+)\s+(\d{4})')


def iso(day, month, year):
    n = MONTHS.get(month)
    return None if not n else '%s-%02d-%02d' % (year, n, int(day))


def main():
    check = '--check' in sys.argv
    apply = '--apply' in sys.argv
    newest = {}
    for line in open(LOG, encoding='utf-8'):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        src = (o.get('source') or '').split('?')[0].rstrip('/')
        if not src:
            continue
        d = (o.get('read_at') or '')[:10]
        if d > newest.get(src, ''):
            newest[src] = d
    wrong, fixed, orphan, pages = [], 0, [], 0
    for path in sorted(glob.glob(os.path.join(ROOT, '*.html'))) + \
            sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        t = open(path, encoding='utf-8').read()
        if 'class="priceline"' not in t:
            continue
        pages += 1
        out, last, touched = [], 0, False
        for m in TILE.finditer(t):
            url = m.group(1).split('?')[0].rstrip('/')
            want = newest.get(url)
            stamp = m.group(2)
            sm = STAMP.search(stamp)
            if not want or not sm:
                if not want:
                    orphan.append((rel, url))
                continue
            have = iso(sm.group(2), sm.group(3), sm.group(4))
            if have == want:
                continue
            y, mo, dd = want.split('-')
            new_stamp = STAMP.sub(lambda s: '%s%d %s %s' % (s.group(1), int(dd), NAMES[int(mo)], y),
                                  stamp, count=1)
            wrong.append((rel, url, have, want))
            if apply:
                start = m.start(2)
                out.append(t[last:start])
                out.append(new_stamp)
                last = m.start(2) + len(stamp)
                touched = True
        if apply and touched:
            out.append(t[last:])
            open(path, 'w', encoding='utf-8').write(''.join(out))
            fixed += 1
    for rel, url, have, want in wrong[:12]:
        print(' %s -> %s: tile says %s, the log says %s' % (rel, url[-40:], have, want))
    print('tiles: %d pages, %d with a date that is not the logged read, %d files rewritten, %d without a log row%s'
          % (pages, len(wrong), fixed, len(orphan), ' (dry run)' if not apply else ''))
    if check and wrong:
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
