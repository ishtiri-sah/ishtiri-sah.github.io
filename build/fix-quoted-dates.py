#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Move a quoted price's date forward to the source page's newest read. Dates only, never a price.

A quote that is newer than the source page is left alone and reported: that means the quote and the
price history disagree about which read is the newest, and a human has to look.

    python3 build/fix-quoted-dates.py --only c18.html,c46.html [--apply]
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'build', 'data', 'price-history.jsonl')
STAMP = re.compile(r'(السعر مقروء\s*)(\d{1,2})(\s+)(\S+)(\s+)(\d{4})')
LINK = re.compile(r'<a href="(https?://[^"]+)"')
MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'ابريل': 4, 'مايو': 5, 'يونيو': 6,
          'يوليو': 7, 'أغسطس': 8, 'اغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'اكتوبر': 10,
          'نوفمبر': 11, 'ديسمبر': 12}
NAMES = {v: k for k, v in MONTHS.items()}


def iso(d, m, y):
    n = MONTHS.get(m)
    return None if not n else '%s-%02d-%02d' % (y, n, int(d))


def main():
    apply = '--apply' in sys.argv
    only = set(sys.argv[sys.argv.index('--only') + 1].split(',')) if '--only' in sys.argv else set()
    by_source, by_src_day = {}, {}
    for line in open(DATA, encoding='utf-8'):
        d = json.loads(line)
        src = (d.get('source') or '').split('?')[0].rstrip('/')
        if src:
            by_source[src] = d['page']
            by_src_day[src] = max(by_src_day.get(src, ''), (d.get('read_at') or '')[:10])

    def page_read(rel):
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            return ''
        txt = open(path, encoding='utf-8').read()
        found = {iso(m.group(1), m.group(2), m.group(3)) or ''
                 for m in re.finditer(r'مقروء\s*(\d{1,2})\s+(\S+)\s+(\d{4})', txt)}
        found = {f for f in found if f}
        return found.pop() if len(found) == 1 else ''
    fixed = skipped = 0
    for path in sorted(glob.glob(os.path.join(ROOT, '*.html'))) + \
            sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if only and rel not in only:
            continue
        t = open(path, encoding='utf-8').read()
        if 'السعر مقروء' not in t:
            continue
        out, last = [], 0
        for m in STAMP.finditer(t):
            lm = None
            for lm in LINK.finditer(t[:m.start()][-1500:]):
                pass
            if not lm:
                continue
            url = lm.group(1).split('?')[0].rstrip('/')
            owner = by_source.get(url)
            own = (page_read(owner) if owner else '') or by_src_day.get(url, '')
            if not own:
                continue
            quoted = iso(m.group(2), m.group(4), m.group(6))
            if not quoted or quoted >= own:
                skipped += 1
                continue
            y, mo, dd = own.split('-')
            out.append(t[last:m.start()])
            out.append('%s%d%s%s%s%s' % (m.group(1), int(dd), m.group(3), NAMES[int(mo)], m.group(5), y))
            last = m.end()
            fixed += 1
        if out:
            out.append(t[last:])
            if apply:
                open(path, 'w', encoding='utf-8').write(''.join(out))
    print('quoted dates: %d moved forward%s · %d left alone (quote already newer)'
          % (fixed, '' if apply else ' (dry run)', skipped))
    return 0


if __name__ == '__main__':
    sys.exit(main())
