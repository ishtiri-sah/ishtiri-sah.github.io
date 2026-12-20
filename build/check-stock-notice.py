#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: a page that says «ناقص» must show the notice before the price box.

    python3 build/check-stock-notice.py
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SECTIONS = ['shoes', 'toys', 'sport', 'beauty', 'baby', 'kitchen', 'kitchen-tools', 'furniture']
STATE = re.compile(r'<th>التوفر</th><td>\s*([^<]+?)\s*</td>')


def main():
    bad = []
    for sec in SECTIONS:
        for path in sorted(glob.glob(os.path.join(ROOT, 'prices', sec, '*.html'))):
            if os.path.basename(path) == 'index.html':
                continue
            s = open(path, encoding='utf-8').read()
            m = STATE.search(s)
            if not m or 'ناقص' not in m.group(1):
                continue
            i_note = s.find('<div class="unavail"')
            i_box = s.find('<div class="pbx">')
            if i_note < 0:
                bad.append((os.path.relpath(path, ROOT), 'no notice'))
            elif i_box > 0 and i_note > i_box:
                bad.append((os.path.relpath(path, ROOT), 'notice sits below the price box'))
    if bad:
        print('stock notice: %d pages missing it' % len(bad))
        for p, why in bad[:15]:
            print('  %s  %s' % (p, why))
        print('FAIL: an unavailable product must say so before the price')
        return 1
    print('stock notice: every unavailable page says so above the price')
    return 0


if __name__ == '__main__':
    sys.exit(main())
