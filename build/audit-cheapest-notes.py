#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit the «أرخص» sentences in build/data/product-notes.json against the pages they talk about.

A note is written once and lives forever; the prices it compares do not. This reads every note
that makes a comparison or a cheapest claim, works out the arithmetic from the prices printed on
the pages themselves, and prints the notes whose numbers no longer add up.

Two shapes are checked:
  * «X موديل مختلف بـN جنيه، يعني أرخص M جنيه» — M must equal |this page − N|
  * «أرخص … في الصفحة/القسم: N جنيه» — N must equal the lowest price in that section

It never edits: it prints the faults so each one can be read before it is changed.

    python3 build/audit-cheapest-notes.py [--all]
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOTES = os.path.join(ROOT, 'build', 'data', 'product-notes.json')
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
ALL = '--all' in sys.argv


def to_num(s):
    s = s.translate(AR).replace('٬', '').replace('٫', '.').replace(',', '')
    try:
        return float(s)
    except ValueError:
        return None


def page_price(rel):
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        return None
    t = open(p, encoding='utf-8', errors='replace').read()
    m = re.search(r'<p class="pnum">([\d,٬]+(?:[.٫]\d+)?)', t)
    return to_num(m.group(1)) if m else None


def section_min(rel, cap=None):
    folder = os.path.dirname(rel)
    lows = []
    for p in glob.glob(os.path.join(ROOT, folder, '*.html')):
        if p.endswith('index.html'):
            continue
        t = open(p, encoding='utf-8', errors='replace').read()
        if cap:
            h = re.search(r'<h1>([^<]*)</h1>', t)
            title = (h.group(1) if h else '').translate(AR).replace(' ', '')
            if cap.replace(' ', '') not in title:
                continue
        m = re.search(r'<p class="pnum">([\d,٬]+(?:[.٫]\d+)?)', t)
        if m:
            v = to_num(m.group(1))
            if v:
                lows.append((v, os.path.basename(p)))
    return min(lows) if lows else (None, None)


def main():
    notes = json.load(open(NOTES, encoding='utf-8'))
    faults, checked = [], 0
    for rel, body in sorted(notes.items()):
        if 'أرخص' not in body:
            continue
        mine = page_price(rel)
        txt = re.sub(r'<[^>]+>', ' ', body).replace('**', '').translate(AR)
        txt = re.sub(r'\s+', ' ', txt)
        # shape 1: «بـN جنيه، يعني أرخص M جنيه»
        for m in re.finditer(r'بـ\s*([\d,]+(?:\.\d+)?)\s*جنيه[^.]{0,80}?أرخص\s*([\d,]+(?:\.\d+)?)\s*جنيه', txt):
            ref, delta = to_num(m.group(1)), to_num(m.group(2))
            if not ref or not delta or not mine:
                continue
            checked += 1
            want = abs(mine - ref)
            if abs(want - delta) > 1:
                faults.append('%s: الصفحة %g، المرجع %g، المفروض فرق %g والمكتوب %g' %
                              (rel, mine, ref, want, delta))
        # shape 2: «أرخص … : N جنيه» inside a section page
        for m in re.finditer(r'أرخص[^:]{0,40}:\s*([\d,]+(?:\.\d+)?)\s*جنيه', txt):
            claimed = to_num(m.group(1))
            # a claim scoped by capacity ("أرخص 128 جيجا") is only wrong if a page with the same
            # capacity is cheaper; comparing it with a 64 GB drive would be a false alarm
            cap = re.search(r'(\d+)\s*(جيجا|تيرا)', m.group(0))
            low, who = section_min(rel, cap.group(0).replace(' ', '') if cap else None)
            if not claimed or not low:
                continue
            checked += 1
            if claimed > low + 1:
                faults.append('%s: بيقول «أرخص … %g جنيه» وأرخص سعر في القسم %g (%s)' %
                              (rel, claimed, low, who))
    for f in faults:
        print(f)
    print('notes audited: %d claims checked, %d faults' % (checked, len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
