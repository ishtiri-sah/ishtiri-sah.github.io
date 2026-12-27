#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page for something the store is not selling must say so before the price.

The price box is green and carries a buy button; on an out-of-stock product that reads as a
live offer. This puts the same notice build-baby.py writes, above the price box, on every
page whose own «التوفر» row says it is not available.

    python3 build/add-stock-notice.py [--apply]
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
# every section: the whitelist left out-of-stock pages in other sections without a notice
SECTIONS = None
STATE = re.compile(r'<th>التوفر</th><td>\s*([^<]+?)\s*</td>')
PRICE = re.compile(r'class="pnum">\s*([\d,]+)')
READ = re.compile(r'مقروء\s*(\d{1,2}\s+\S+\s+\d{4})\s*،?\s*الساعة\s*(\d{1,2}:\d{2}(?::\d{2})?)\s*(صباحاً|مساءً)')
HAS = '<div class="unavail"'
NOTE = ('<div class="unavail" style="border:2px solid #b45309;background:#fff7ed;border-radius:12px;'
        'padding:12px 14px;margin:10px 0 14px"><b style="color:#b45309">غير متوفر حاليًا</b> — '
        'المتجر مش عارضه للبيع. آخر سعر مقروء %s جنيه بتاريخ %s، الساعة %s %s بتوقيت القاهرة، '
        'ومش سعر بيع دلوقتي.</div>')


def main():
    done = 0
    paths = sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)) \
        if SECTIONS is None else [p for sec in SECTIONS
                                  for p in sorted(glob.glob(os.path.join(ROOT, 'prices', sec, '*.html')))]
    for path in paths:
            if os.path.basename(path) == 'index.html':
                continue
            s = open(path, encoding='utf-8').read()
            m = STATE.search(s)
            if not m or 'ناقص' not in m.group(1) and 'غير متوفر' not in m.group(1):
                continue
            if HAS in s:
                continue
            p = PRICE.search(s)
            r = READ.search(s)
            if not (p and r):
                continue
            note = NOTE % (p.group(1), r.group(1), r.group(2), r.group(3))
            i = s.find('<div class="pbx">')
            if i < 0:
                continue
            done += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(s[:i] + note + s[i:])
    print('stock notice: %d pages %s' % (done, 'written' if APPLY else '[dry]'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
