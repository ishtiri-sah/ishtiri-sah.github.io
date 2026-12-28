#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Two sentences on a price page that are about that product and nothing else.

A section of 190 pages that all carry the same eleven template sentences reads to a search
engine as one page repeated (28 Dec: only 3 of 12 sentences on a chargers page were unique to
it). This writes two facts the page already holds: how its price sits among the section's other
priced pages, and one published spec of its own. Nothing is invented — the price is the page's
own number and the spec line quotes the page's own spec table — and no section average is
printed, because that is a price the page's record does not carry.

    python3 build/add-unique-notes.py [--apply]
    python3 build/add-unique-notes.py --folder prices/chargers [--apply]
"""
import argparse
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START, END = '<!-- unique:start -->', '<!-- unique:end -->'
PRICE = re.compile(r'<p class="pnum"[^>]*>\s*([\d,]+)\s*جنيه')
H1 = re.compile(r'<h1[^>]*>(.*?)</h1>', re.S)
SPEC = re.compile(r'<tr><th>([^<]{1,40})</th><td>([^<]{1,80})</td></tr>')
LABELS = {
    'chargers': 'الشواحن', 'storage': 'التخزين', 'mobiles': 'الموبايلات', 'audio': 'السماعات',
    'cases': 'الجرابات', 'accessories': 'الإكسسوارات', 'baby': 'مستلزمات البيبي',
    'beauty': 'التجميل', 'sport': 'الرياضة', 'shoes': 'الأحذية', 'watches': 'الساعات',
    'kitchen-tools': 'أدوات المطبخ', 'laptops': 'اللابتوبات', 'dishwashers': 'غسالات الأطباق',
    'microwaves': 'الميكروويف', 'fans': 'المراوح', 'irons': 'المكاوي', 'printers': 'الطابعات',
    'monitors': 'الشاشات', 'routers': 'الراوترات', 'dispensers': 'مبردات المياه',
    'blenders': 'الخلاطات', 'vacuums': 'المكانس', 'toys': 'الألعاب', 'furniture': 'الأثاث',
    'kitchen': 'أجهزة المطبخ', 'appliances': 'الأجهزة المنزلية',
}


def name_of(html):
    m = H1.search(html)
    if not m:
        return ''
    t = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', m.group(1))).strip()
    t = re.sub(r'^سعر\s+', '', t)
    return re.sub(r'\s+في مصر\s*$', '', t)


def number_of(specs, key_words):
    for k, v in specs:
        if any(w in k for w in key_words):
            m = re.search(r'([\d.]+)', v.replace(',', ''))
            if m:
                return float(m.group(1)), k, v
    return None, None, None


def run_one(folder, apply):
    folder = folder.rstrip('/')
    files = [p for p in glob.glob(os.path.join(ROOT, folder, '**', '*.html'), recursive=True)
             if not p.endswith('index.html')]
    pages = {}
    for p in files:
        html = open(p, encoding='utf-8').read()
        m = PRICE.search(html)
        if not m:
            continue
        pages[p] = {'html': html, 'price': int(m.group(1).replace(',', '')),
                    'name': name_of(html), 'specs': SPEC.findall(html)}
    if len(pages) < 5:
        print('%s: %d priced page(s), too few to compare' % (folder, len(pages)))
        return 0
    prices = [v['price'] for v in pages.values()]
    written = 0
    for p, rec in sorted(pages.items()):
        dearer = sum(1 for x in prices if x < rec['price'])
        share = round(dearer * 100.0 / max(1, len(prices) - 1))
        # the digits match the price box beside it, which writes 1,949 and not ١٬٩٤٩
        place = 'أعلى من %d%% من أسعار القسم' % share
        # a spec earns its place only when it fits in a short natural clause: a store's own
        # phrasing («فئة 15–20 لتر (المقاس 15 لتر)») is not a sentence this site would write
        lead = ''
        for key_words, phrase in ((('القدرة',), 'وقدرته'), (('السعة',), 'وسعته'), (('المنافذ', 'منفذ'), 'ومنافذه')):
            mine, k, v = number_of(rec['specs'], key_words)
            if mine is None:
                continue
            v = v.strip()
            if len(v) > 18 or '(' in v or 'فئة' in v or '—' in v or '–' in v:
                continue
            lead = '، %s %s' % (phrase, v)
            break
        block = (START + '<p class="uniq">%s سعره %s جنيه، %s%s.</p>' % (
            rec['name'], '{:,}'.format(rec['price']), place, lead) + END)
        html = rec['html']
        if START in html:
            new = re.sub(re.escape(START) + '.*?' + re.escape(END), block, html, flags=re.S)
        else:
            # after the store note when the page has one, else after the price box: two heater
            # pages carry no note and were left without a block
            i = html.find('<p class="note">')
            if i >= 0:
                j = html.find('</p>', i) + 4
            else:
                # no store note: sit just before the price history, which every price page has.
                # the price box closes differently on pages that carry a buy button, so the
                # history marker is the anchor that holds on both.
                j = html.find('<!--history:start-->')
                if j < 0:
                    continue
            new = html[:j] + block + html[j:]
        if new != html:
            written += 1
            if apply:
                open(p, 'w', encoding='utf-8').write(new)
    print('%s: %d page(s), %d %s' % (folder, len(pages), written, 'written' if apply else 'would change'))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--folder')
    ap.add_argument('--folders-file', default=os.path.join(ROOT, 'build', 'data', 'unique-notes-folders.txt'))
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()
    if a.folder:
        folders = [a.folder]
    elif os.path.exists(a.folders_file):
        folders = [l.strip() for l in open(a.folders_file, encoding='utf-8')
                   if l.strip() and not l.startswith('#')]
    else:
        sys.exit('no folder given and no folders file to read')
    for f in folders:
        run_one(f, a.apply)
    return 0


if __name__ == '__main__':
    sys.exit(main())
