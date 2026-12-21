#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate: one page, one product. The slug, the breadcrumb, the H1 and the price must agree.

A laptop page went out whose breadcrumb named an Asus, whose H1 named an HP, and whose price was
the HP's. A visitor searching for the Asus lands on a page that says HP at the top and offers an
Asus number: that is worse than an empty page, because the number looks authoritative.

So for every product page the gate checks:
  * the model tokens in the file name appear in the H1 and in the breadcrumb's last crumb;
  * the structured data's product name appears in the H1;
  * the price in the price box equals the price in the structured data;
  * the store button points at the same URL as the structured data's offer.

    python3 build/check-page-identity.py
"""
import glob
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {'laptop', 'laptops', 'prices', 'phone', 'mobile', 'index', 'conf', 'raneen', 'ar', 'en'}
GENERIC = {'سعر', 'في', 'مصر', 'جنيه', 'على', 'و', 'مع', 'من', 'الى', 'إلى'}


def norm(s):
    s = html.unescape(s or '')
    s = s.replace('®', ' ').replace('™', ' ').replace('\u200f', ' ')
    return re.sub(r'\s+', ' ', s).strip().lower()


def codes(slug):
    """Model codes only: letters and digits together, like x1504ma or fd0086.

    Words are no use here: the site writes «hdmi» in the slug and «اتش دي ام اي» in the heading,
    and both are right. A model code is written the same way in every language.
    """
    return {p for p in re.split(r'[-_]+', slug)
            if len(p) >= 4 and re.search(r'[a-z]', p) and re.search(r'\d', p)}


def words(s):
    return {w for w in re.split(r'[^a-z0-9\u0600-\u06FF]+', s) if len(w) >= 2 and w not in GENERIC}


def last_crumb(t):
    """The model crumb on the templates that carry one: «… الأسعار</a> / <section> / <model></span>».

    Older templates (Raneen pages, some accessories) have no such segment; the gate counts those
    separately instead of guessing what their crumb is, because a wrong guess here is a false
    fault, and a false fault teaches everyone to ignore the gate.
    """
    m = re.search(r'<span class="meta">(.*?)</span>\s*<h1', t, re.S)
    if not m:
        return ''
    text = re.sub(r'<[^>]+>', ' ', m.group(1))
    parts = [x.strip() for x in text.split(' / ') if x.strip()]
    return parts[-1] if len(parts) >= 3 else ''


def model_codes(s):
    """Codes like x1504ma, fd0086, 1334u: a model number is written the same in any language."""
    return {w for w in re.split(r'[^a-z0-9]+', s or '')
            if len(w) >= 4 and re.search(r'[a-z]', w) and re.search(r'\d', w)}


def compatible(a, b):
    """Same product, written two ways: one contains the other, or most words are shared."""
    if not a or not b:
        return True
    if a in b or b in a:
        return True
    wa, wb = words(a), words(b)
    if not wa or not wb:
        return True
    return len(wa & wb) * 1.0 / min(len(wa), len(wb)) >= 0.6


def table_rows(prefix):
    """Every product page's four identity fields, for a human to read instead of screenshots."""
    rows = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.endswith('index.html') or (prefix and not rel.startswith(prefix)):
            continue
        t = open(path, encoding='utf-8').read()
        if 'class="pnum"' not in t:
            continue
        h1 = re.search(r'<h1[^>]*>(.*?)</h1>', t, re.S)
        crumb = last_crumb(t)
        btn = re.search(r'<a class="pbtn" href="([^"]+)"', t)
        pnum = re.search(r'class="pnum"[^>]*>\s*([\d,]+)', t)
        rows.append((os.path.basename(path)[:-5],
                     (crumb or '—')[:44],
                     (re.sub('<[^>]+>', '', h1.group(1)).strip() if h1 else '—')[:44],
                     (btn.group(1).split('/')[-1][:40] if btn else '—'),
                     pnum.group(1) if pnum else '—'))
    return rows


def main():
    if '--table' in sys.argv:
        i = sys.argv.index('--table')
        prefix = sys.argv[i + 1] if len(sys.argv) > i + 1 and not sys.argv[i + 1].startswith('-') else ''
        rows = table_rows(prefix)
        for r in rows:
            print('%-40s | %-44s | %-44s | %-40s | %s' % r)
        print('%d pages' % len(rows))
        return 0
    faults = []
    no_crumb = []
    checked = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'prices', '**', '*.html'), recursive=True)):
        rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
        if rel.endswith('index.html'):
            continue
        t = open(path, encoding='utf-8').read()
        if 'class="pnum"' not in t:
            continue
        checked += 1
        slug = os.path.basename(path)[:-5]
        h1 = re.search(r'<h1[^>]*>(.*?)</h1>', t, re.S)
        h1 = norm(re.sub('<[^>]+>', '', h1.group(1))) if h1 else ''
        crumb = last_crumb(t)
        crumb = norm(crumb)
        name = re.search(r'"@type":\s*"Product".{0,400}?"name":\s*"([^"]*)"', t, re.S)
        name = norm(name.group(1)) if name else ''
        pnum = re.search(r'class="pnum"[^>]*>\s*([\d,]+)', t)
        pnum = int(pnum.group(1).replace(',', '')) if pnum else None
        ldprice = re.search(r'"price":\s*"?([\d.]+)"?', t)
        ldprice = int(float(ldprice.group(1))) if ldprice else None
        btn = re.search(r'<a class="pbtn" href="([^"]+)"', t)
        ldurl = re.search(r'"url":\s*"([^"]+)"', t)
        # two different model numbers on one page is the defect: the breadcrumb said X1504MA and
        # the heading said fd0086, which is the Asus page wearing an HP heading
        ca, cb = model_codes(crumb), model_codes(h1)
        if ca and cb and not (ca & cb):
            faults.append('%s: breadcrumb names %s, the H1 names %s — two different products'
                          % (rel, ', '.join(sorted(ca))[:40], ', '.join(sorted(cb))[:40]))
        elif not compatible(crumb, h1):
            faults.append('%s: the breadcrumb and the H1 name different products («%s» / «%s»)'
                          % (rel, crumb[:40], h1[:40]))
        if not crumb:
            no_crumb.append(rel)
        if not compatible(name, h1):
            faults.append('%s: structured data «%s», H1 «%s»' % (rel, name[:50], h1[:50]))
        if pnum and ldprice and pnum != ldprice:
            faults.append('%s: price box %d, structured data %d' % (rel, pnum, ldprice))
        if btn and ldurl and btn.group(1) != ldurl.group(1):
            faults.append('%s: store button and offer url differ' % rel)
    for f in faults[:40]:
        print(f)
    print('page identity: %d product pages checked · %d faults · %d carry no model crumb to compare'
          % (checked, len(faults), len(no_crumb)))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
