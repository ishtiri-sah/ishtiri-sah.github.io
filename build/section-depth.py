#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Give every price section a short "الصورة الكبيرة" block built from its own table.

Nothing here is new information: the count, the cheapest, the dearest, the middle and the
newest read date are all read off the rows the page already shows. It gives a section page
something worth reading at the top instead of a bare list of prices.

    python3 build/section-depth.py [--apply]
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ISO = re.compile(r'[A-Za-z][A-Za-z0-9 .+\-]*[A-Za-z0-9]|[A-Za-z]')


def iso(text):
    """Wrap Latin runs so an RTL line does not reorder them into the numbers."""
    return ISO.sub(lambda m: '<span dir="ltr" style="unicode-bidi:isolate">%s</span>' % m.group(0), text)

APPLY = '--apply' in sys.argv
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
     'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
ROW = re.compile(r'<tr\b[^>]*>(.*?)</tr>', re.S)   # hub rows carry data-* attributes
ROWATTR = re.compile(r'<tr\b([^>]*)>(.*?)</tr>', re.S)
BLOCK = re.compile(r'<div class="depth">.*?</div>\s*', re.S)


def cells(row):
    return [re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', c)).strip()
            for c in re.findall(r'<td[^>]*>(.*?)</td>', row, re.S)]


def at(store):
    """« عند btech» only when the store column really holds a store.

    main, 29 Dec: prices/index.html printed «بسعر 99 جنيه عند 99 جنيه» — the column the writer read
    as the store was a second copy of the price. A value with a digit in it is not a store name.
    """
    name = (store or '').strip()
    if not name or re.search(r'\d', name):
        return ''
    return ' عند ' + name


def main():
    done = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', 'index.html'), recursive=True)):
        text = open(path, encoding='utf-8').read()
        if '<table' not in text:
            continue
        items = []
        # A tagged row carries the price the table shows (data-p, written by the hub filter
        # pass from the newest read); an untagged row is read from its own cells.
        for attrs, r in ROWATTR.findall(text):
            c = cells(r)
            if len(c) < 3:
                continue
            mp = re.search(r'data-p="(\d+)"', attrs)
            price = int(mp.group(1)) if mp else None
            date = ''
            for cell in c:
                t = cell.translate(AR)
                if price is None:
                    # a shop can quote a decimal ("53,998.92 جنيه"): read it, then round to pounds
                    m = re.match(r'([\d,]+\.?\d*)\s*جنيه', t.strip())
                    if m:
                        price = int(round(float(m.group(1).replace(',', ''))))
                        continue
                if not date and re.search(r'\d{4}', t):
                    date = t
            if price is None:
                continue
            items.append((price, c[0], c[1], date))
        if not items:
            for r in ROW.findall(text):
                c = cells(r)
                if len(c) < 3:
                    continue
                # The price cell is the one that starts with a number and "جنيه"; a spec cell
                # ("46 مم", "5 سرعات") starts with a number too, so column order is not enough.
                price = None
                date = ''
                for cell in c:
                    t = cell.translate(AR)
                    if price is None:
                        # the price cell also carries the row's buy link text, so match the
                        # number at the start of the cell rather than the whole cell
                        m = re.match(r'([\d,]+)\s*جنيه', t.strip())
                        if m:
                            price = int(m.group(1).replace(',', ''))
                            continue
                    if not date and re.search(r'\d{4}', t):
                        date = t
                if price is None:
                    continue
                items.append((price, c[0], c[1], date))
        if not items:
            continue
        # the price lines must be computed from exactly the rows check-price-conflicts reads:
        # a row that links a product page and carries a num price cell. Anything else — a
        # comparison row, a row whose price is a spec number — makes the two disagree.
        gate_prices = []
        for _row in ROW.findall(text):
            if not re.search(r'<a href="[^"#]+\.html"', _row):
                continue
            _m = re.search(r'class="num"[^>]*>\s*([\d,]+)', _row.translate(AR))
            if _m:
                gate_prices.append(int(_m.group(1).replace(',', '')))
        prices = sorted(gate_prices or [i[0] for i in items])
        cheap = min(items, key=lambda i: i[0])
        dear = max(items, key=lambda i: i[0])
        n = len(prices)
        mid = prices[n // 2] if n % 2 else (prices[n // 2 - 1] + prices[n // 2]) // 2
        dates = [i[3].translate(AR) for i in items if re.search(r'\d{4}', i[3].translate(AR))]
        newest = ''
        for d in dates:
            m = re.search(r'(\d{1,2})\s+(\S+)\s+(\d{4})', d)
            if m and m.group(2) in M:
                t = (int(m.group(3)), M[m.group(2)], int(m.group(1)))
                if not newest or t > newest[0]:
                    newest = (t, m.group(0))
        # a model is a row that links to a product page, counted once: a row with no price is
        # still a model the hub shows, and a model repeated in two tables is still one model
        seen_links = []
        for row in ROW.findall(text):
            lk = re.search(r'<a href="([^"#]+\.html)"', row)
            if lk and lk.group(1) not in seen_links:
                seen_links.append(lk.group(1))
        model_count = len(seen_links) or len(items)
        lines = ['<div class="depth">', '<h2>الصورة الكبيرة</h2>', '<ul>',
                 '<li>عدد الموديلات المعروضة: %d</li>' % model_count,
                 '<li>أرخص موديل: %s بسعر %s جنيه%s</li>' % (iso(cheap[1]), '{:,}'.format(cheap[0]), at(cheap[2])),
                 '<li>أغلى موديل: %s بسعر %s جنيه%s</li>' % (iso(dear[1]), '{:,}'.format(dear[0]), at(dear[2])),
                 '<li>نص المدى: %s جنيه — يعني نص الموديلات تحت الرقم ده ونصها فوقه</li>' % '{:,}'.format(mid)]
        if newest:
            lines.append('<li>أحدث قراية سعر في القسم: %s</li>' % newest[1])
        lines += ['</ul>', '</div>']
        block = '\n'.join(lines) + '\n'
        if BLOCK.search(text):
            new = BLOCK.sub(block, text, count=1)
        else:
            m = re.search(r'<p class="sub readline">.*?</p>', text, re.S)
            if not m:
                continue
            new = text[:m.end()] + '\n' + block + text[m.end():]
        if new != text:
            done += 1
            if APPLY:
                open(path, 'w', encoding='utf-8').write(new)
    print('%d section pages given a summary block%s' % (done, '' if APPLY else ' (dry run)'))


if __name__ == '__main__':
    main()
