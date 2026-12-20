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


def main():
    added = hubs = 0
    for hub in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', 'index.html'), recursive=True)):
        folder = os.path.dirname(hub)
        text = open(hub, encoding='utf-8').read()
        tm = TABLE.search(text)
        if not tm:
            continue
        table = tm.group(1)
        have = {os.path.normpath(os.path.join(folder, h)) for h in LINK.findall(table)}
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
            new_table = table.replace('</tbody>', '\n'.join(new_rows) + '\n</tbody>', 1) \
                if '</tbody>' in table else table.replace('</table>', '\n'.join(new_rows) + '\n</table>', 1)
            open(hub, 'w', encoding='utf-8').write(text.replace(table, new_table, 1))
    print('%d rows added across %d hubs%s' % (added, hubs, '' if APPLY else ' (dry run)'))


if __name__ == '__main__':
    main()
