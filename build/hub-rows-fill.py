#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Give a section hub a row for every product page in its folder.

The mobiles hub linked 23 models while the folder held 169: 146 pages were in the sitemap and
unreachable from the hub a reader walks. The count, the cheapest line and the table were all
talking about 23 models while the section had 169.

A row here repeats what the page says: the name, the shop, the price and the day it was read.
Rows that already exist are left to sync-hub-rows.py; this only fills what is missing.

    python3 build/hub-rows-fill.py [--apply]
"""
import glob, html, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')

PNUM = re.compile(r'class="pnum"[^>]*>(.*?)</', re.S)
H1 = re.compile(r'<h1[^>]*>(.*?)</h1>', re.S)
READ = re.compile(r'مقروء\s+(\d{1,2})\s+(\S+)\s+(\d{4})')
STORE = re.compile(r'من صفحة المنتج على\s*([^.<،]+)')
TABLE = re.compile(r'(<table class="cmp".*?</table>)', re.S)
LINK = re.compile(r'<a href="([^"#]+\.html)"')


def plain(s):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', s)).strip()


def facts(path):
    text = open(path, encoding='utf-8').read()
    m = PNUM.search(text)
    if not m:
        return None
    t = plain(m.group(1)).translate(AR)
    mp = re.search(r'([\d,]+\.?\d*)\s*جنيه', t)
    if not mp:
        return None
    name = plain(H1.search(text).group(1)) if H1.search(text) else os.path.basename(path)
    name = re.sub(r'\s+في مصر$', '', re.sub(r'^سعر\s+', '', name)).strip()
    d = READ.search(plain(text).translate(AR))
    date = '%d %s %s' % (int(d.group(1)), d.group(2), d.group(3)) if d else ''
    s = STORE.search(plain(text))
    store = s.group(1).strip() if s else ''
    return dict(name=name, price=int(round(float(mp.group(1).replace(',', '')))), date=date, store=store)


def row(f, slug):
    name = html.escape(f['name'], quote=True)
    key = re.sub(r'[^0-9a-z\u0621-\u064a ]+', ' ', f['name'].lower())
    key = re.sub(r'\s+', ' ', key).strip()
    store = html.escape(f['store'] or 'المتجر', quote=True)
    return ('<tr data-n="%s" data-s="%s" data-p="%d" data-d="" data-nl="%s">'
            '<td><a href="%s">%s</a></td><td>%s</td>'
            '<td class="num">%s جنيه</td><td>%s</td>'
            '<td><a href="%s">السعر والمواصفات</a></td></tr>'
            % (name.lower(), store, f['price'], key, slug, name, store,
               '{:,}'.format(f['price']), html.escape(f['date'], quote=True), slug))



H2 = re.compile(r'<h2[^>]*>(.*?)</h2>', re.S)
_UNUSED_BAND_H = re.compile(r'<h2[^>]*>(.*?)</h2>\s*(?:<[^>]+>\s*)*?(<table class="cmp".*?</table>)', re.S)
NUM = re.compile(r'([\d,]+)\s*(ألف)?')


def band_bounds(label):
    """The price range a band heading names, or None when the heading is not a price band."""
    t = label.translate(AR)
    nums = []
    t = t.replace('٬', ',')
    thousand = 'ألف' in t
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
    lo, hi = None, None
    if re.search(r'أقل من|تحت|أرخص من', t):
        lo, hi = 0, nums[0]
    elif re.search(r'فوق|أكثر من|أعلى من', t):
        lo, hi = nums[0], float('inf')
    elif re.search(r'من|لـ|إلى', t):
        lo, hi = nums[0], (nums[1] if len(nums) > 1 else float('inf'))
    if lo is None:
        return None
    return lo, hi


def band_tables(text):
    """[(lo, hi, table_html)] for every price band heading that owns a table.

    The heading and its table are found by walking the headings in order and taking the table
    inside that heading's own segment: a regex that reaches for the next table can cross into
    another band's table and put rows under the wrong heading.
    """
    heads = [(m.start(), plain(m.group(1))) for m in H2.finditer(text)]
    out = []
    for i, (pos, label) in enumerate(heads):
        end = heads[i + 1][0] if i + 1 < len(heads) else len(text)
        seg = text[pos:end]
        tm = TABLE.search(seg)
        b = band_bounds(label)
        if tm and b:
            out.append((b[0], b[1], tm.group(0)))
    return out


def table_for_price(bands, price, fallback):
    for lo, hi, tbl in bands:
        if lo <= price < hi:
            return tbl
    return fallback

def main():
    added = hubs = 0
    for hub in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', 'index.html'), recursive=True)):
        folder = os.path.dirname(hub)
        text = open(hub, encoding='utf-8').read()
        tm = TABLE.search(text)
        if not tm:
            continue
        table = tm.group(1)
        # every table on the page, not just the first: a hub split into price bands keeps most
        # of its rows in the later tables, and reading only the first made all of them "missing"
        have = {os.path.normpath(os.path.join(folder, h))
                for t in TABLE.findall(text) for h in LINK.findall(t)}
        new_rows = []
        for p in sorted(glob.glob(os.path.join(folder, '*.html'))):
            if os.path.basename(p) == 'index.html' or os.path.normpath(p) in have:
                continue
            if 'noindex' in open(p, encoding='utf-8', errors='replace').read()[:600]:
                continue      # a redirect stub is not a product
            f = facts(p)
            if f:
                new_rows.append(row(f, os.path.basename(p)))
        if not new_rows:
            continue
        hubs += 1
        added += len(new_rows)
        if APPLY:
            # a hub split into price bands must keep every row in its own band: dropping the
            # missing rows into the first table put a 25,839 EGP cot under "أقل من 500 جنيه"
            bands = band_tables(text)
            if bands:
                for r in new_rows:
                    m = re.search(r'data-p="(\d+)"', r)
                    price = int(m.group(1)) if m else 0
                    tbl = table_for_price(bands, price, table)
                    if tbl not in text:
                        continue
                    text = text.replace(tbl, tbl.replace('</tbody>', r + '\n</tbody>', 1), 1)
                    bands = band_tables(text)     # the table changed; re-read the bands
                    table = bands[0][2] if bands else table
            else:
                new_table = table.replace('</tbody>', '\n'.join(new_rows) + '\n</tbody>', 1) \
                    if '</tbody>' in table else table.replace('</table>', '\n'.join(new_rows) + '\n</table>', 1)
                text = text.replace(table, new_table, 1)
            open(hub, 'w', encoding='utf-8').write(text)
    print('%d rows added across %d hubs%s' % (added, hubs, '' if APPLY else ' (dry run)'))


if __name__ == '__main__':
    main()
