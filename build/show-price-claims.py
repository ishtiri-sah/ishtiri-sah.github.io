#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page that shows a dated price must not say anywhere that the price is not published.

main, 29 Dec: the strip pass used to hide a price older than 7 days, and the page's own words
(description, meta, source line, schema) were rewritten to say «السعر مش منشور». When the number
comes back those words have to come back with it, or the page contradicts itself — the reader
sees a number above a line saying there is no number.

One source: `pricetruth` resolves the record by the store link in the box. The number, the day,
the clock and the state all come from that record; nothing is typed.

    python3 build/show-price-claims.py [--apply]
"""
import glob
import html
import importlib.util
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location('pt', os.path.join(ROOT, 'build', 'pricetruth.py'))
pt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pt)

APPLY = '--apply' in sys.argv
BACK = {1: 'يناير', 2: 'فبراير', 3: 'مارس', 4: 'أبريل', 5: 'مايو', 6: 'يونيو', 7: 'يوليو',
        8: 'أغسطس', 9: 'سبتمبر', 10: 'أكتوبر', 11: 'نوفمبر', 12: 'ديسمبر'}
BOX = re.compile(r'<div class="pbx"[^>]*>(.*?)</div>', re.S)
PNUM = re.compile(r'<p class="pnum"[^>]*>\s*([\d,]+)\s*جنيه')
PLAB = re.compile(r'class="plab">(?:السعر على |سعر )([^<]+)')
PSRC = re.compile(r'<p class="psrc">.*?</p>', re.S)
PBTN = re.compile(r'class="pbtn" href="(https?://[^"]+)"')
STALE = ('مش منشور', 'السعر بيتحدّث', 'السعر غير معروض')
READ = re.compile(r'مقروء\s*\d{1,2}\s+\S+\s+\d{4}')
LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)


def arabic_moment(read_at):
    """«26 ديسمبر 2026» + «12:15 مساءً» from a record's read_at."""
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2}))?', read_at or '')
    if not m:
        return None
    y, mo, d, hh, mm = m.groups()
    day = '%d %s %s' % (int(d), BACK[int(mo)], y)
    if hh is None:
        return day, None, None
    h = int(hh)
    half = 'صباحاً' if h < 12 else 'مساءً'
    h12 = h % 12 or 12
    return day, '%d:%s' % (h12, mm), half


def main():
    recs = pt.load()
    fixed = looked = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        text = open(path, encoding='utf-8').read()
        boxes = list(BOX.finditer(text))
        if not boxes:
            continue
        out = text
        page_fixed = 0
        # newest box first: a page may carry more than one price box, and rewriting an earlier one
        # shifts the offsets of the later ones (29 Dec — a page with a stray box above its price
        # box was skipped entirely because only the first box was ever looked at)
        for m in reversed(boxes):
            box = m.group(1)
            # a hidden number whose record holds one is a hidden price, not a missing one: put the
            # number back from the record first, then the words below rebuild around it (29 Dec)
            if 'data-stale="1"' in box:
                b = PBTN.search(box)
                r0 = pt.newest_by_url(recs, b.group(1)) if b else None
                if r0 and r0.get('price'):
                    box = re.sub(r'<p class="pnum"[^>]*>.*?</p>',
                                 '<p class="pnum">%s جنيه</p>' % '{:,}'.format(int(r0['price'])),
                                 box, count=1, flags=re.S)
                    out = out[:m.start(1)] + box + out[m.end(1):]
                    m = BOX.search(out, 0)
                    boxes_now = list(BOX.finditer(out))
                    m = [x for x in boxes_now if x.start(1) <= m.start(1) + len(box)][0] if boxes_now else m
            num = PNUM.search(box)
            src = PSRC.search(box)
            if not num or not src:
                continue
            body_stale = 'السعر مش منشور على صفحة المتجر' in out
            if not any(w in src.group(0) for w in STALE) and READ.search(src.group(0)) and not body_stale:
                continue
            looked += 1
            btn = PBTN.search(box)
            rec = pt.newest_by_url(recs, btn.group(1)) if btn else None
            if not rec or not rec.get('price'):
                print('no record behind the box: %s' % os.path.relpath(path, ROOT))
                continue
            moment = arabic_moment(rec.get('read_at'))
            if not moment or not moment[0]:
                print('record has no read day: %s' % os.path.relpath(path, ROOT))
                continue
            day, clock, half = moment
            lab = PLAB.search(box)
            store = html.unescape(lab.group(1)).strip() if lab else 'المتجر'
            price = '{:,}'.format(int(rec['price']))
            state = 'مش متوفر وقت القراءة' if str(rec.get('available') or '').lower() in (
                'out', 'out_of_stock', 'unavailable') else 'متوفر وقت القراءة'
            when = ('مقروء %s الساعة %s %s بتوقيت القاهرة' % (day, clock, half)) if clock else ('مقروء %s' % day)
            line = ('<p class="psrc">%s · %s جنيه · %s · %s، من صفحة المنتج.</p>'
                    % (store, price, state, when))
            new_box = box[:src.start()] + line + box[src.end():]
            out = out[:m.start(1)] + new_box + out[m.end(1):]
            page_fixed += 1
        if page_fixed:
            # the body sentence that says there is no price at all, now that there is one
            first = re.search(r'<p class="pnum"[^>]*>\s*([\d,]+)\s*جنيه', out)
            lab2 = PLAB.search(out)
            store2 = html.unescape(lab2.group(1)).strip() if lab2 else 'المتجر'
            out = re.sub(r'<p>[^<]*السعر مش منشور على صفحة المتجر[^<]*</p>',
                         '<p>السعر على %s %s جنيه%s. المتجر بيغيّر سعره من غير إشعار، '
                         'فالرقم اللي بتحسم بيه هو اللي هتلاقيه على الصفحة يوم الشراء.</p>'
                         % (store2, first.group(1) if first else '', ''), out)

            def fix_ld(mm):
                try:
                    o = json.loads(mm.group(1))
                except Exception:
                    return mm.group(0)
                if not isinstance(o, dict) or o.get('@type') != 'Product':
                    return mm.group(0)
                off = o.get('offers')
                if isinstance(off, list):
                    off = off[0] if off else None
                if not isinstance(off, dict):
                    off = {'@type': 'Offer'}
                    o['offers'] = off
                firstn = re.search(r'<p class="pnum"[^>]*>\s*([\d,]+)\s*جنيه', out)
                if firstn:
                    off['price'] = firstn.group(1).replace(',', '')
                    off['priceCurrency'] = 'EGP'
                off['availability'] = ('https://schema.org/OutOfStock'
                                       if 'مش متوفر وقت القراءة' in out else 'https://schema.org/InStock')
                return '<script type="application/ld+json">' + json.dumps(o, ensure_ascii=False) + '</script>'
            out = LD.sub(fix_ld, out)
            fixed += page_fixed
            print('price claims rebuilt: %s' % os.path.relpath(path, ROOT))
            if APPLY:
                open(path, 'w', encoding='utf-8').write(out)
    print('price claims: %d box(es) contradicted the record · %d rebuilt%s'
          % (looked, fixed, '' if APPLY else ' (dry run)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
