#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Put every row of a price-band hub back in the band its own price belongs to.

A filler used to append each missing row to the first table, so «أقل من 500 جنيه» on the baby hub
carried 183 rows reaching 25,839 EGP. Rebuilding the section is the clean fix, but the published
HTML is the source of truth for the frozen sections, so this repairs the page in place from the
prices the rows already carry: collect every row, keep one per product, and write each into the
band table its price falls in.

    python3 build/fix-hub-bands.py [--apply]
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
H2 = re.compile(r'<h2[^>]*>(.*?)</h2>', re.S)
TABLE = re.compile(r'<table class="cmp">.*?</table>', re.S)
ROW = re.compile(r'<tr\b[^>]*>.*?</tr>', re.S)
NUM = re.compile(r'([\d,]+)\s*(ألف)?')


def plain(s):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', s)).strip()


def bounds(label):
    t = label.translate(AR).replace('٬', ',')
    nums = []
    for m in NUM.finditer(t):
        digits = m.group(1).replace(',', '')
        if not digits:
            continue
        v = float(digits)
        if m.group(2) or 'ألف' in t:
            v *= 1000
        nums.append(v)
    if not nums:
        return None
    if re.search(r'أقل من|تحت|أرخص من', t):
        return 0, nums[0]
    if re.search(r'فوق|أكثر من|أعلى من', t):
        return nums[0], float('inf')
    if re.search(r'من|لـ|إلى', t) and len(nums) > 1:
        return nums[0], nums[1]
    return None


def price_of(row):
    m = re.search(r'data-p="(\d+)"', row)
    if m:
        return int(m.group(1))
    m = re.search(r'class="num">\s*([\d,]+)', row)
    return int(m.group(1).replace(',', '')) if m else None


def link_of(row):
    m = re.search(r'<a href="([^"#]+\.html)"', row)
    if not m:
        return None
    # «./x.html» and «x.html» are the same page: a duplicate check on the raw href misses it
    return re.sub(r'^\./', '', m.group(1))


def main():
    fixed = moved = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', 'index.html'), recursive=True)):
        text = open(path, encoding='utf-8').read()
        heads = [(m.start(), plain(m.group(1))) for m in H2.finditer(text)]
        bands = []
        for i, (pos, label) in enumerate(heads):
            end = heads[i + 1][0] if i + 1 < len(heads) else len(text)
            seg = text[pos:end]
            tm = TABLE.search(seg)
            b = bounds(label)
            if tm and b:
                bands.append({'start': pos + tm.start(), 'end': pos + tm.end(),
                              'lo': b[0], 'hi': b[1], 'table': tm.group(0)})
        if len(bands) < 2:
            continue
        # every row the page carries, one per product, in the band its price names
        rows = {}
        home = {}
        for i, b in enumerate(bands):
            for r in ROW.finditer(b['table']):
                href = link_of(r.group(0))
                if not href:
                    continue
                if href not in rows:
                    rows[href] = r.group(0)
                    home[href] = i
        buckets = {i: [] for i in range(len(bands))}
        for href, r in rows.items():
            price = price_of(r)
            if price is None:
                # a row without a readable price stays where it was: dropping it would leave
                # its product page unreachable from the hub
                buckets[home[href]].append(r)
                continue
            for i, b in enumerate(bands):
                if b['lo'] <= price < b['hi']:
                    buckets[i].append(r)
                    break
        changed = False
        for i, b in enumerate(bands):
            old_rows = [r.group(0) for r in ROW.finditer(b['table'])]
            if old_rows == buckets[i]:
                continue
            body = b['table']
            open_tag = re.search(r'<tbody[^>]*>', body)
            close_tag = '</tbody>'
            if not open_tag or close_tag not in body:
                continue
            head = body[:open_tag.end()]
            tail = body[body.rindex(close_tag):]
            new_table = head + '\n'.join(buckets[i]) + tail
            bands[i]['table'] = new_table
            changed = True
            moved += abs(len(old_rows) - len(buckets[i]))
        # a table without a band heading can still list one product twice: keep the first row
        for m in list(TABLE.finditer(text)):
            seen = set()      # within one table only: a summary table may repeat a product on purpose
            tbl = m.group(0)
            rows_here = [r.group(0) for r in ROW.finditer(tbl)]
            keep = []
            dropped = False
            for r in rows_here:
                href = link_of(r)
                if href and href in seen:
                    dropped = True
                    continue
                if href:
                    seen.add(href)
                keep.append(r)
            if dropped:
                body = tbl
                open_tag = re.search(r'<tbody[^>]*>', body)
                close_tag = '</tbody>'
                if open_tag and close_tag in body:
                    new_tbl = body[:open_tag.end()] + '\n'.join(keep) + body[body.rindex(close_tag):]
                    text = text.replace(tbl, new_tbl, 1)
                    changed = True
                    moved += 1
        if not changed:
            continue
        for b in reversed(bands):
            text = text[:b['start']] + b['table'] + text[b['end']:]
        if APPLY:
            open(path, 'w', encoding='utf-8').write(text)
        fixed += 1
    print('hub bands %s: %d pages, %d rows moved'
          % ('repaired' if APPLY else 'would repair', fixed, moved))
    return 0


if __name__ == '__main__':
    sys.exit(main())
