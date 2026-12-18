#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit every section index against the pages it links to. A report, not a gate.

A section index is a table of promises: this model, at this price, read on this day. Every one
of those promises is a claim about another page we own, so it can be checked instead of trusted.
The watch index shipped «أرخص موديل ١ جنيه» — a row whose price had nothing to do with the page
it pointed at — and a gate would have caught it before a reader did.

Checks, per index:
  1. a row linking to a page that does not exist, or to a page marked noindex
  2. a row whose price differs from the price on the page it links to
  3. a row whose read date differs from that page's read date
  4. a price band with an empty heading
  5. a title or description promising a model count or a price the table does not contain

Non-blocking on purpose: a mismatch can be a real, deliberate difference (a store changed one
page before the other), so this prints and keeps going. The hard gates stay in check-*.py.

    python3 build/audit-hubs.py            # print the report
    python3 build/audit-hubs.py --json     # write build/data/hub-audit.json
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')  # + ٬ below: the Arabic thousands mark
M = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'مايو': 5, 'يونيو': 6,
     'يوليو': 7, 'أغسطس': 8, 'سبتمبر': 9, 'أكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
PRICE = re.compile(r'([\d,]+)\s*(?:جنيه|ج\.م)')
DATE = re.compile(r'(\d{1,2})\s+(' + '|'.join(M) + r')\s+(\d{4})')
NUMCELL = re.compile(r'class="num">\s*([\d,]+)')
ROW = re.compile(r'<tr[^>]*>(.*?)</tr>', re.S)
LINK = re.compile(r'<a href="([^"#]+\.html)"')


def indexes():
    out = []
    for pat in ('prices/*/index.html', 'prices/appliances/*/index.html',
                'prices/*/*/index.html', 'prices/index.html', 'prices/brands/index.html'):
        out += glob.glob(os.path.join(ROOT, pat))
    return sorted(set(out))


def page_facts(path):
<<<<<<< HEAD
    s = open(path, encoding='utf-8').read()
    price = re.search(r'<p class="pnum">(\d[\d,]*(?:\.\d+)?) جنيه', s)
    date = re.search(r'مقروء (\d{1,2} [^\s<]+ \d{4})', s)
    h1 = re.search(r'<h1>(.*?)</h1>', s, re.S)
    name = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', h1.group(1))).strip() if h1 else ''
    return {'noindex': 'content="noindex' in s,
            'redirect': 'http-equiv="refresh"' in s,
            'price': float(price.group(1).replace(',', '')) if price else None,
            'date': date.group(1) if date else None,
            'name': name}


def main():
    hubs = sorted(glob.glob(os.path.join(ROOT, 'prices', '**', 'index.html'), recursive=True))
    facts = {}
    problems = 0
    for hub in hubs:
        rel = os.path.relpath(hub, ROOT)
        s = open(hub, encoding='utf-8').read()
        base = os.path.dirname(hub)
        linked = set()
        rows = re.findall(r'<tr>.*?</tr>', s, re.S)
        cards = re.findall(r'<article class="card">.*?</article>', s, re.S)
        priced = []
        for row in rows:
            m = re.search(r'href="([^"#]+\.html)"', row)
            if not m:
                continue
            tgt = os.path.normpath(os.path.join(base, m.group(1)))
            linked.add(tgt)
            if not os.path.exists(tgt):
                print('%s: missing target %s' % (rel, m.group(1)))
                problems += 1
                continue
            f = facts.setdefault(tgt, page_facts(tgt))
            if f['noindex']:
                print('%s: links to noindex stub %s' % (rel, m.group(1)))
                problems += 1
            f2 = facts.get(tgt) or facts.setdefault(tgt, page_facts(tgt))
            if f2.get('redirect'):
                print('%s: links to redirect page %s' % (rel, m.group(1)))
                problems += 1
            linktext = re.search(r'<a [^>]*href="[^"]+"[^>]*>(.*?)</a>', row, re.S)
            if linktext:
                linktext = re.match(r'(.*)', re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', linktext.group(1))).strip())
            if linktext and f2.get('name'):
                toks = lambda x: set(re.findall(r'[\u0621-\u064a0-9A-Za-z]{4,}', re.sub(r'^\s*سعر\s+', '', x)))
                a, b = toks(linktext.group(1)), toks(f2['name'])
                if a and b and not (a & b):
                    print('%s: row name %r vs page %r (%s)' % (rel, linktext.group(1)[:30], f2['name'][:30], m.group(1)))
                    problems += 1
            if re.search(r'<td class="num">\d[\d,]*(\.\d+)? جنيه', row) and f2.get('price') is None:
                print('%s: row shows a price but the page has none (%s)' % (rel, m.group(1)))
                problems += 1
            cell = re.search(r'<td class="num">(\d[\d,]*(?:\.\d+)?) جنيه', row)
            if cell and f['price'] is not None:
                shown = float(cell.group(1).replace(',', ''))
                priced.append(shown)
                if shown != f['price']:
                    print('%s: row price %s vs page %s (%s)' % (rel, shown, f['price'], m.group(1)))
                    problems += 1
            d = re.search(r'<td>(\d{1,2} [^<]*?(?:يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر)[^<]*?)</td>', row)
            if d and f['date'] and d.group(1).split('،')[0].strip() != f['date']:
                print('%s: row date %r vs page %r (%s)' % (rel, d.group(1)[:22], f['date'], m.group(1)))
                problems += 1
        seen_t = {}
        for row in rows:
            m = re.search(r'href="([^"#]+\.html)"', row)
            if m:
                seen_t[m.group(1)] = seen_t.get(m.group(1), 0) + 1
        for t, n in seen_t.items():
            if n > 1:
                print('%s: %s listed %d times' % (rel, t, n))
                problems += 1
        for card in cards:
            m = re.search(r'href="([^"#]+\.html)"', card)
            if not m:
                continue
            tgt = os.path.normpath(os.path.join(base, m.group(1)))
            linked.add(tgt)
            if not os.path.exists(tgt):
                print('%s: missing card target %s' % (rel, m.group(1)))
                problems += 1
            elif facts.setdefault(tgt, page_facts(tgt))['noindex']:
                print('%s: card points at noindex stub %s' % (rel, m.group(1)))
                problems += 1
        # empty bands
        for band in re.findall(r'<div class="sec-h"><h2>([^<]+)</h2></div>\s*(?:<table[^>]*><thead>.*?</thead><tbody>\s*</tbody></table>|<div class="grid">\s*</div>)', s, re.S):
            print('%s: empty band %r' % (rel, band))
            problems += 1
        # title claims
        title = re.search(r'<title>([^<]*)</title>', s).group(1)
        words = {'موديل واحد': 1, 'موديلين': 2, 'تلات موديلات': 3, 'أربع موديلات': 4, 'خمس موديلات': 5}
        claimed = None
        m = re.search(r'(\d+) موديل', title)
        if m:
            claimed = int(m.group(1))
        else:
            for w, n in words.items():
                if w in title:
                    claimed = n
        if claimed is not None and priced and claimed != len(priced):
            print('%s: title claims %d models, table has %d' % (rel, claimed, len(priced)))
            problems += 1
        cheap = re.search(r'أرخصهم ' + NUM + r' جنيه', s)
        if cheap and priced and int(cheap.group(1).replace(',', '')) != min(priced):
            print('%s: says cheapest %s, table min %d' % (rel, cheap.group(1), min(priced)))
            problems += 1
        # orphans in this section
        section = os.path.dirname(rel)
        pages = [p for p in glob.glob(os.path.join(base, '*.html')) if os.path.basename(p) != 'index.html']
        for p in pages:
            if os.path.basename(p) in ('all.html', 'comps.html'):
                continue
            if os.path.normpath(p) not in linked:
                f = facts.setdefault(os.path.normpath(p), page_facts(os.path.normpath(p)))
                if not f['noindex']:
                    print('%s: page not linked from its hub: %s' % (rel, os.path.basename(p)))
                    problems += 1
    print('---')
    print('%d hubs checked · %d problems' % (len(hubs), problems))
=======
    """The price and the read date a product page states, if it states any."""
    try:
        t = open(path, encoding='utf-8', errors='replace').read()
    except OSError:
        return None
    flat = t.translate(AR).replace('\u066c', ',').replace('\u066c', ',')
    price = re.search(r'class="pnum">\s*([\d,]+)', flat)
    date = re.search(r'مقروء\s*(\d{1,2})\s+(\S+)\s+(\d{4})', flat)
    return dict(price=int(price.group(1).replace(',', '')) if price else None,
                date=date.groups() if date else None,
                noindex='noindex' in flat)


def audit(path):
    rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
    t = open(path, encoding='utf-8', errors='replace').read()
    flat = t.translate(AR).replace('\u066c', ',').replace('\u066c', ',')
    faults = []
    checked = 0
    for row in ROW.findall(t):
        link = LINK.search(row)
        if not link:
            continue
        target = os.path.normpath(os.path.join(os.path.dirname(path), link.group(1)))
        target = target.replace(os.sep, '/')
        name = re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', row)).strip()[:60]
        if not os.path.exists(target):
            faults.append('%s: row points at a page that does not exist — %s' % (rel, name))
            continue
        facts = page_facts(target)
        if not facts:
            continue
        checked += 1
        if facts['noindex']:
            faults.append('%s: row points at a noindex page — %s' % (rel, name))
        row_price = re.search(r'class="num">\s*([\d,]+)', row.translate(AR))
        if row_price and facts['price'] is not None:
            if int(row_price.group(1).replace(',', '')) != facts['price']:
                faults.append('%s: row says %s، the page says %s — %s'
                              % (rel, format(int(row_price.group(1).replace(',', '')), ','),
                                 format(facts['price'], ','), name))
        row_date = DATE.search(re.sub('<[^>]+>', ' ', row).translate(AR))
        if row_date and facts['date']:
            a = (int(row_date.group(1)), M[row_date.group(2)], int(row_date.group(3)))
            b = (int(facts['date'][0]), M.get(facts['date'][1], 0), int(facts['date'][2]))
            if a != b:
                faults.append('%s: row read date %s/%s/%s، the page says %s/%s/%s — %s'
                              % (rel, a[0], a[1], a[2], b[0], b[1], b[2], name))
    for m in re.finditer(r'<div class="sec-h"><h2>\s*</h2>', t):
        faults.append('%s: a price band has an empty heading' % rel)
    prices = [int(v.replace(',', '')) for v in NUMCELL.findall(flat)]
    models = len(prices)  # a row with no price still says so in its own cell
    if prices:
        ti = re.search(r'<title>([^<]*)', flat)
        de = re.search(r'<meta name="description" content="([^"]*)', flat)
        for label, blob in (('title', ti.group(1) if ti else ''),
                            ('description', de.group(1) if de else '')):
            c = re.search(r'(\d+)\s*(?:موديلات|موديل|منتج)', blob)
            p = re.search(r'من\s*([\d,]+)\s*جنيه', blob)
            if rel == 'prices/models/index.html':
                continue  # this index lists every model, priced or not: 48 models, 42 with a price
            if c and int(c.group(1)) != models:
                faults.append('%s: %s promises %s models، the table lists %d'
                              % (rel, label, c.group(1), models))
            if p and int(p.group(1).replace(',', '')) != min(prices):
                faults.append('%s: %s promises from %s، the table starts at %s'
                              % (rel, label, p.group(1), format(min(prices), ',')))
    return rel, checked, faults


def main():
    total_rows = 0
    all_faults = []
    for p in indexes():
        rel, n, faults = audit(p)
        total_rows += n
        all_faults += faults
        if faults:
            print('%s: %d rows, %d faults' % (rel, n, len(faults)))
            for f in faults[:6]:
                print('   ' + f)
    for f in all_faults:
        print(f)
    print('hub audit: %d indexes · %d linked rows checked · %d faults'
          % (len(indexes()), total_rows, len(all_faults)))
    if '--json' in sys.argv:
        out = os.path.join(ROOT, 'build', 'data', 'hub-audit.json')
        json.dump({'indexes': len(indexes()), 'rows': total_rows, 'faults': all_faults},
                  open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('wrote build/data/hub-audit.json')
    return 0
>>>>>>> 5c2f0929 (wip)


if __name__ == '__main__':
    sys.exit(main())
