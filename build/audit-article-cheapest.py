#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit the «أرخص» sentences in the article pages (c*.html) against the prices on the page.

The articles print a price per model and then talk about the gap between them. When one of those
prices is re-read and the sentence is not, the gap becomes a wrong number that reads as a fact.
This checks the three shapes that carry a number:

  * «أرخص سعر: N»               N must be the lowest block price on the page
  * «أرخصهم وأغلاهم N»          N must be highest − lowest
  * «أرخص بـN جنيه»             N must be one of the gaps between the page's own prices, or the
                                gap against a page it links to

It never edits: it prints what does not add up so each line can be read before it is changed.

Only the shapes with one unambiguous number are matched. Looser wording («أرخص تلاتة بـN») carries
a number that can be a price, a gap or a wattage, so it is left for a human read rather than
guessed at by a regex — a gate that cries wolf gets switched off.

    python3 build/audit-article-cheapest.py
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
BLOCK = re.compile(r'class="priceline"><b>([\d,]+)')
CELL = re.compile(r'<td[^>]*>\s*([\d,]+)\s*(?:ج\.م|جنيه)')
PNUM = re.compile(r'<p class="pnum">([\d,]+)')


def to_num(s):
    try:
        return float(s.replace(',', ''))
    except ValueError:
        return None


def linked_prices(t):
    """prices of the site pages this article links to: a gap can be measured against them."""
    out = []
    for href in set(re.findall(r'href="(prices/[^"#?]+\.html)"', t)):
        p = os.path.join(ROOT, href)
        if not os.path.exists(p):
            continue
        m = PNUM.search(open(p, encoding='utf-8', errors='replace').read())
        if m:
            v = to_num(m.group(1))
            if v:
                out.append(v)
    return out


def main():
    faults, checked = [], 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'c*.html'))):
        rel = os.path.basename(path)
        t = open(path, encoding='utf-8', errors='replace').read()
        if 'أرخص' not in t:
            continue
        blocks = [to_num(x) for x in BLOCK.findall(t) + CELL.findall(t)]
        blocks = [b for b in blocks if b]
        if not blocks:
            continue
        txt = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', t)).translate(AR)
        low, high = min(blocks), max(blocks)
        for m in re.finditer(r'أرخص سعر\s*:?\s*(\d[\d,]*)\s*جنيه', txt):
            v = to_num(m.group(1))
            checked += 1
            if v and abs(v - low) > 1:
                faults.append('%s: «أرخص سعر: %g» وأرخص سعر في الصفحة %g' % (rel, v, low))
        for m in re.finditer(r'أرخصهم وأغلاهم\s*(\d[\d,]*)\s*جنيه', txt):
            v = to_num(m.group(1))
            checked += 1
            if v and abs(v - (high - low)) > 1:
                faults.append('%s: «أرخصهم وأغلاهم %g» والفرق الفعلي %g' % (rel, v, high - low))
        for m in re.finditer(r'الفرق بين الأرخص والأغلى\s*(\d[\d,]*)\s*جنيه', txt):
            v = to_num(m.group(1))
            checked += 1
            if v and abs(v - (high - low)) > 1:
                faults.append('%s: «الفرق بين الأرخص والأغلى %g» والفرق الفعلي %g' % (rel, v, high - low))
        for m in re.finditer(r'أرخص(?:ة|ه)?\s+(\d[\d,]*)\s*جنيه', txt):
            v = to_num(m.group(1))
            checked += 1
            if not v:
                continue
            pairs = {round(abs(a - b)) for a in blocks for b in blocks if a != b}
            if not any(abs(v - b) < 1 for b in blocks) and int(v) not in pairs:
                faults.append('%s: «أرخص %g جنيه» مش سعر في الصفحة ولا فرق بين سعرين فيها' % (rel, v))
        others = linked_prices(t)
        for m in re.finditer(r'أرخص بـ(\d[\d,]*)\s*جنيه', txt):
            v = to_num(m.group(1))
            checked += 1
            if not v:
                continue
            gaps = {round(abs(a - b)) for a in blocks for b in blocks if a != b}
            gaps |= {round(abs(a - b)) for a in blocks for b in others}
            if int(v) not in gaps:
                faults.append('%s: «أرخص بـ%g جنيه» ومفيش فرق بالسعر ده (الفروق: %s)'
                              % (rel, v, sorted(gaps)[:6]))
    for f in faults:
        print(f)
    print('article claims: %d checked, %d faults' % (checked, len(faults)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
