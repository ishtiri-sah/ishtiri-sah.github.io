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
import glob, html, importlib.util, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')

PNUM = re.compile(r'class="pnum"[^>]*>(.*?)</', re.S)
H1 = re.compile(r'<h1[^>]*>(.*?)</h1>', re.S)
READ = re.compile(r'مقروء\s+(\d{1,2})\s+(\S+)\s+(\d{4})')
STORE = re.compile(r'من صفحة المنتج على\s*([^.<،]+)')
TABLE = re.compile(r'(<table class="cmp".*?</table>)', re.S)
LINK = re.compile(r'<a href="([^"#]+\.html)"')


ROWRE = re.compile(r'<tr[^>]*>.*?</tr>', re.S)


def _sitemaps():
    """The module that decides whether a page is part of the site's own page list."""
    path = os.path.join(ROOT, 'build', 'build-sitemaps.py')
    spec = importlib.util.spec_from_file_location('build_sitemaps', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def offered(rel_path):
    """True when the sitemap offers this page: not a redirect, not noindex, and it is its own
    canonical. A page that fails one of those is a copy of another page, and a hub row that
    links it sends a reader to a page Google is told to ignore (main, 27 Dec: five section rows
    linked exactly that — one baby redirect stub and four charger copies of accessories pages)."""
    sm = _sitemaps()
    try:
        return not (sm.is_redirect(rel_path) or sm.is_noindex(rel_path)
                    or sm.points_elsewhere(rel_path))
    except OSError:
        return False


def copy_in_folder(tgt, folder):
    """True when this folder holds a page that is a copy of tgt (its canonical names tgt).

    The chargers table carried the accessories EC309 cable as a row of its own next to the
    chargers copy of the same page. Once that copy left (it is the accessories page's duplicate),
    the row was the only thing keeping chargers at 178 rows against 177 pages: the row and the
    copy are one product twice. A row pointing at another section with no copy here is a real
    cross-reference and stays.
    """
    want = 'https://ishtiri-sah.github.io/' + os.path.relpath(tgt, ROOT).replace(os.sep, '/')
    for p in glob.glob(os.path.join(folder, '*.html')):
        if os.path.basename(p) == 'index.html':
            continue
        try:
            m = re.search(r'<link rel="canonical" href="([^"]+)"',
                          open(p, encoding='utf-8', errors='replace').read())
        except OSError:
            continue
        if m and m.group(1).rstrip('/') == want.rstrip('/'):
            return True
    return False


def prune(text, folder, removed):
    """Drop rows that link a page this section does not own: a copy the sitemap does not offer,
    or a page that already has a row in its own section."""
    def one(m):
        r = m.group(0)
        l = LINK.search(r)
        if not l or not l.group(1).endswith('.html'):
            return r
        tgt = os.path.normpath(os.path.join(folder, l.group(1)))
        if not os.path.exists(tgt):
            return r
        if os.path.dirname(tgt) != os.path.normpath(folder):
            if copy_in_folder(tgt, folder):
                removed.append(os.path.basename(tgt) + ' (this section holds a copy of it)')
                return ''
            return r
        if offered(tgt):
            return r
        removed.append(os.path.basename(tgt))
        return ''
    return ROWRE.sub(one, text)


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
    pruned = []
    for hub in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', 'index.html'), recursive=True)):
        folder = os.path.dirname(hub)
        text = open(hub, encoding='utf-8').read()
        tm = TABLE.search(text)
        if not tm:
            continue
        table = tm.group(1)
        # every table on the page, not just the first: a hub split into price bands keeps most
        # of its rows in the later tables, and reading only the first made all of them "missing"
        before = len(pruned)
        text = prune(text, folder, pruned)
        if len(pruned) > before and APPLY:
            open(hub, 'w', encoding='utf-8').write(text)
        have = {os.path.normpath(os.path.join(folder, h))
                for t in TABLE.findall(text) for h in LINK.findall(t)}
        new_rows = []
        for p in sorted(glob.glob(os.path.join(folder, '*.html'))):
            if os.path.basename(p) == 'index.html' or os.path.normpath(p) in have:
                continue
            if not offered(p):
                continue      # a redirect stub or a copy of another page is not a product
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
    print('%d rows added across %d hubs · %d duplicate row(s) removed%s'
          % (added, hubs, len(pruned), '' if APPLY else ' (dry run)'))
    for g in pruned[:10]:
        print('  removed row: ' + g)


if __name__ == '__main__':
    main()
