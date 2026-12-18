#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read-only audit of every section index: links, prices, bands and title claims.

    python3 build/audit-hubs.py

Reports, per hub page:
  * a row or card whose link points at a missing file or a noindex redirect stub
  * a row price/date that disagrees with the product page it links to
  * a heading band with a table or grid that has no rows
  * a title/description count or cheapest-price claim the table does not back
  * a product page in the section that no hub links to
Nothing is written.
"""
import glob, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NUM = r'([\d,]+)'
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')


def load(rel):
    return open(os.path.join(ROOT, rel), encoding='utf-8').read()


def page_facts(path):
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


if __name__ == '__main__':
    main()
