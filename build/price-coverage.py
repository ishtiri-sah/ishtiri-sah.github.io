#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One line for the daily report: how many product pages show a price, how many are hidden, how many have none."""
import glob
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PNUM = re.compile(r'<p class="pnum"[^>]*>([^<]*)')


def main():
    shown = hidden = none = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        if path.endswith('/index.html'):
            continue
        t = open(path, encoding='utf-8').read()
        m = PNUM.search(t)
        if not m:
            continue
        if 'data-stale="1"' in m.group(0):
            hidden += 1
        elif re.search(r'\d', m.group(1)):
            shown += 1
        else:
            none += 1
    print('price coverage: %d pages show a price · %d hidden as older than 48h · %d without a price'
          % (shown, hidden, none))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
