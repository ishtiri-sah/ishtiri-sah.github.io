#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a page that says «ناقص» must show the notice before the price box.

    python3 build/check-stock-notice.py
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = re.compile(r'<th>التوفر</th><td>\s*([^<]+?)\s*</td>')
BOX = re.compile(r'<div class="pbx"')


def main():
    bad = []
    checked = 0
    unavailable = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        if os.path.basename(path) == 'index.html':
            continue
        checked += 1
        s = open(path, encoding='utf-8').read()
        m = STATE.search(s)
        says_out = bool(m) and ('ناقص' in m.group(1) or 'غير متوفر' in m.group(1))
        i_note = s.find('<div class="unavail"')
        if not says_out and i_note < 0:
            continue
        unavailable += 1
        box = BOX.search(s)
        i_box = box.start() if box else -1
        if i_note < 0:
            bad.append((os.path.relpath(path, ROOT), 'no notice'))
        elif i_box > 0 and i_note > i_box:
            bad.append((os.path.relpath(path, ROOT), 'notice sits below the price box'))
    if bad:
        print('stock notice: %d pages missing it, %d unavailable of %d checked'
              % (len(bad), unavailable, checked))
        for p, why in bad[:15]:
            print('  %s  %s' % (p, why))
        print('FAIL: an unavailable product must say so before the price')
        return 1
    print('stock notice: every unavailable page (%d) says so above the price, %d pages checked'
          % (unavailable, checked))
    return 0


if __name__ == '__main__':
    sys.exit(main())
