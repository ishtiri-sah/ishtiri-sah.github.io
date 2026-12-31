#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Make every section hub list the pages that are actually in its folder.

Two faults this closes, both seen live on /prices/mobiles/:
  * a page in the folder that the hub never links is an orphan: it sits in the sitemap and
    nobody reading the hub can reach it;
  * the "عدد الموديلات المعروضة" number was read off the hub's table rows, so it counted the
    rows the table happened to carry (23) instead of the models the section has (169).

The folder is the truth. This pass links every product page the hub is missing and recomputes
the count, the cheapest, the dearest, the middle and the newest read from the pages themselves.

    python3 build/hub-index.py --apply     write the missing links and the numbers
    python3 build/hub-index.py --check     exit 1 on an unlinked page or a wrong count
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
CHECK = '--check' in sys.argv

AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
ISO = re.compile(r'[A-Za-z][A-Za-z0-9 .+\-]*[A-Za-z0-9]|[A-Za-z]')
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
     'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}

PNUM = re.compile(r'class="pnum"[^>]*>(.*?)</', re.S)
H1 = re.compile(r'<h1[^>]*>(.*?)</h1>', re.S)
READ = re.compile(r'مقروء\s+(\d{1,2})\s+(\S+)\s+(\d{4})')
DEPTH = re.compile(r'<div class="depth">.*?</div>\s*', re.S)
BLOCK = re.compile(r'<!--hub-all:start-->.*?<!--hub-all:end-->\s*', re.S)
COUNT = re.compile(r'(عدد الموديلات المعروضة:\s*)([\d,]+)')


def iso(text):
    return ISO.sub(lambda m: '<span dir="ltr" style="unicode-bidi:isolate">%s</span>' % m.group(0), text)


def plain(html):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', html)).strip()


def page_facts(path):
    """Name, price and read date from a product page; None when the page shows no price."""
    text = open(path, encoding='utf-8').read()
    m = PNUM.search(text)
    if not m:
        return None
    t = plain(m.group(1)).translate(AR)
    mp = re.search(r'([\d,]+\.?\d*)\s*جنيه', t)
    if not mp:
        return None
    price = int(round(float(mp.group(1).replace(',', ''))))
    name = plain(H1.search(text).group(1)) if H1.search(text) else os.path.basename(path)
    name = re.sub(r'^سعر\s+', '', name)
    name = re.sub(r'\s+في مصر$', '', name)
    date = ''
    md = READ.search(plain(text))
    if md and md.group(2) in M:
        date = '%d %s %s' % (int(md.group(1)), md.group(2), md.group(3))
        sort = (int(md.group(3)), M[md.group(2)], int(md.group(1)))
    else:
        sort = None
    return {'path': path, 'name': name, 'price': price, 'date': date, 'sort': sort}


def hubs():
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', 'index.html'), recursive=True)):
        yield path


def main():
    faults, linked_total, written = [], 0, 0
    for hub in hubs():
        folder = os.path.dirname(hub)
        rel = os.path.relpath(hub, ROOT)
        pages = [p for p in sorted(glob.glob(os.path.join(folder, '*.html')))
                 if os.path.basename(p) != 'index.html']
        facts = []
        for p in pages:
            if 'noindex' in open(p, encoding='utf-8', errors='replace').read()[:600]:
                continue      # a redirect stub is not a product
            f = page_facts(p)
            if f:
                facts.append(f)
        text = open(hub, encoding='utf-8').read()
        # one product per page: a hub can show the same model in the «متوفر» table and again
        # under its price band, and the row price is the newest read for that product
        by_path = {os.path.normpath(f['path']): f for f in facts}
        prod, seen_rows = [], set()
        for attrs, body in re.findall(r'<tr\b([^>]*)>(.*?)</tr>', text, re.S):
            lk = re.search(r'<a href="([^"#]+\.html)"', body)
            if not lk:
                continue
            p = os.path.normpath(os.path.join(folder, lk.group(1)))
            if p in seen_rows:
                continue
            seen_rows.add(p)
            dp = re.search(r'data-p="(\d+)"', attrs)
            f = by_path.get(p)
            if f is None:
                # a product page whose price block this reader cannot parse still counts as a
                # product when its row carries the price
                if not dp or not os.path.exists(p):
                    continue
                page_text = open(p, encoding='utf-8').read()
                mh = H1.search(page_text)
                nm = plain(mh.group(1)) if mh else os.path.basename(p)
                nm = re.sub(r'^سعر\s+', '', re.sub(r'\s+في مصر$', '', nm)).strip()
                md2 = READ.search(plain(page_text))
                dt = '%d %s %s' % (int(md2.group(1)), md2.group(2), md2.group(3)) if md2 and md2.group(2) in M else ''
                f = {'path': p, 'name': nm, 'price': int(dp.group(1)), 'date': dt, 'sort': None}
            elif dp:
                f = dict(f, price=int(dp.group(1)))
            prod.append(f)
        for f in facts:
            if os.path.normpath(f['path']) not in seen_rows:
                prod.append(f)
        facts = prod
        # the products the hub lists, including one whose page shows no price right now
        n_products = len(seen_rows) if seen_rows else len(facts)
        if len(facts) < 3:          # not a section hub: nothing to index
            continue
        linked = set()
        for h in re.findall(r'href="([^"]+)"', text):
            h = h.split('#')[0].split('?')[0]
            if not h.endswith('.html'):
                continue
            linked.add(os.path.normpath(os.path.join(folder, h)))
        missing = [f for f in facts if os.path.normpath(f['path']) not in linked]

        if missing:
            faults.append('%s: %d of %d pages are not linked from the hub (first: %s)'
                          % (rel, len(missing), len(facts), os.path.basename(missing[0]['path'])))
        else:
            linked_total += len(facts)

        # the number the hub prints must be the number of products it lists, and a product
        # repeated in a second table (متوفر + its price band) is still one product
        uniq = set()
        for attrs, body in re.findall(r'<tr\b([^>]*)>(.*?)</tr>', text, re.S):
            lk = re.search(r'<a href="([^"#]+\.html)"', body)
            if lk:
                uniq.add(os.path.normpath(os.path.join(folder, lk.group(1))))
        n_products = len(uniq) if uniq else len(facts)
        mc = COUNT.search(text)
        if mc and int(mc.group(2).replace(',', '')) != n_products:
            faults.append('%s: hub says %s models, it lists %d'
                          % (rel, mc.group(2), n_products))
        for label, pat in (('title', r'<title>(.*?)</title>'),
                           ('description', r'<meta name="description" content="([^"]*)"')):
            m = re.search(pat, text, re.S)
            if not m:
                continue
            c = re.search(r'(\d+)\s*(موديلات|موديل|منتج)', m.group(1).translate(AR))
            if c and int(c.group(1)) != n_products:
                faults.append('%s %s: says %s موديل، the page lists %d'
                              % (rel, label, c.group(1), n_products))

        if not APPLY:
            continue

        new = text
        if not missing and BLOCK.search(new):
            # every page has a row now, so the leftover link list would just repeat them
            new = BLOCK.sub('', new, count=1)
        if missing:
            rows = ['<li><a href="%s">%s</a>، %s جنيه%s</li>'
                    % (os.path.basename(f['path']), iso(f['name']), '{:,}'.format(f['price']),
                       '، مقروء %s' % iso(f['date']) if f['date'] else '') for f in missing]
            block = ('<!--hub-all:start-->\n<div class="hub-all">\n'
                     '<h2>باقي الموديلات في القسم</h2>\n<ul>\n%s\n</ul>\n</div>\n'
                     '<!--hub-all:end-->\n' % '\n'.join(rows))
            if BLOCK.search(new):
                new = BLOCK.sub(block, new, count=1)
            else:
                anchor = re.search(r'</main>', new) or re.search(r'<footer', new)
                if not anchor:
                    faults.append('%s: no </main> or <footer to put the link list before' % rel)
                    continue
                new = new[:anchor.start()] + block + new[anchor.start():]

        # main, 31 Dec: the number the page prints is the number of rows the visitor can see, not
        # the number of pages in the folder. The two drifted (chargers: folder 169, table 168) and
        # the gate was right to fail: a page that says 169 and shows 168 contradicts itself. The
        # table is the truth, and it is counted the same way check-index-claims counts it.
        row_links = set()
        for _attrs, _body in re.findall(r'<tr\b([^>]*)>(.*?)</tr>', new, re.S):
            _lk = re.search(r'<a href="([^"#]+\.html)"', _body)
            if _lk:
                row_links.add(os.path.normpath(os.path.join(folder, _lk.group(1))))
        if row_links:
            n_products = len(row_links)

        # the depth block is recomputed from the folder, not from the table rows
        if DEPTH.search(new):
            prices = sorted(f['price'] for f in facts)
            n = len(prices)
            mid = prices[n // 2] if n % 2 else (prices[n // 2 - 1] + prices[n // 2]) // 2
            cheap = min(facts, key=lambda f: f['price'])
            dear = max(facts, key=lambda f: f['price'])
            # main, 25 Dec: the line and the row must take the name from one field. The row
            # carries its own label in data-n; the record's name is a different string for the
            # same product («سامسونج بيسپوك ... 659 لتر» vs the page title), and the hub gate is
            # right to fail when the line names a model no row shows.
            row_names = {}
            for m in re.finditer(r'data-n="([^"]*)"(.*?)</tr>', new, re.S):
                pz = re.search(r'([\d,]+)\s*(?:جنيه|ج\.م)', m.group(2))
                if pz:
                    row_names[int(pz.group(1).replace(',', ''))] = m.group(1)
            cheap_name = row_names.get(cheap['price'], cheap['name'])
            dear_name = row_names.get(dear['price'], dear['name'])
            dated = [f for f in facts if f['sort']]
            lines = ['<div class="depth">', '<h2>الصورة الكبيرة</h2>', '<ul>',
                     '<li>عدد الموديلات المعروضة: %d</li>' % n_products,
                     '<li>أرخص موديل: %s بسعر %s جنيه</li>' % (iso(cheap_name), '{:,}'.format(cheap['price'])),
                     '<li>أغلى موديل: %s بسعر %s جنيه</li>' % (iso(dear_name), '{:,}'.format(dear['price'])),
                     '<li>نص المدى: %s جنيه — يعني نص الموديلات تحت الرقم ده ونصها فوقه</li>'
                     % '{:,}'.format(mid)]
            if dated:
                newest = max(dated, key=lambda f: f['sort'])
                lines.append('<li>أحدث قراية سعر في القسم: %s</li>' % iso(newest['date']))
            lines += ['</ul>', '</div>']
            new = DEPTH.sub('\n'.join(lines) + '\n', new, count=1)

        new = COUNT.sub(lambda m: m.group(1) + str(n_products), new)

        if new != text:
            open(hub, 'w', encoding='utf-8').write(new)
            written += 1

    # a section hub is itself a page of its parent: an unlinked one is an orphan one level up
    for hub in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', 'index.html'), recursive=True)):
        folder = os.path.dirname(hub)
        if os.path.normpath(folder) == os.path.normpath(os.path.join(ROOT, 'prices')):
            continue
        pages = [p for p in glob.glob(os.path.join(folder, '*.html')) if os.path.basename(p) != 'index.html']
        parent = os.path.join(os.path.dirname(folder), 'index.html')
        rel = os.path.relpath(hub, ROOT).replace(os.sep, '/')
        if not os.path.exists(parent):
            faults.append('%s: its parent folder has no index.html' % rel)
            continue
        ptext = open(parent, encoding='utf-8').read()
        plinks = set()
        for h in re.findall(r'href="([^"]+)"', ptext):
            plinks.add(os.path.normpath(os.path.join(os.path.dirname(folder), h.split('#')[0].split('?')[0])))
        if os.path.normpath(hub) in plinks or os.path.normpath(folder) in plinks:
            continue
        # a hub with no pages of its own is not a section yet, unless something links it as one
        if pages:
            faults.append('%s: not linked from %s' % (rel, os.path.relpath(parent, ROOT).replace(os.sep, '/')))

    if CHECK:
        for f in faults:
            print(f)
        print('%d faults' % len(faults))
        return 1 if faults else 0
    print('%d hubs rewritten · %d product pages reachable from their hub%s'
          % (written, linked_total, '' if APPLY else ' (dry run)'))
    for f in faults[:10]:
        print('  ' + f)
    return 0


if __name__ == '__main__':
    sys.exit(main())
