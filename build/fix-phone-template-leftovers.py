#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Remove the phone template's leftovers from non-phone section pages.

    python3 build/fix-phone-template-leftovers.py [--apply]

Pages built by cloning prices/mobiles/vivo-y05e-2b.html kept its spec table and its
editorial note, so a vacuum cleaner showed «الشاشة 6.7 بوصة» and «بطارية 5150 مللي أمبير».
For every page that still carries that signature outside the mobiles section:
  * the spec table is rebuilt from the page's own record in build/data/section-*.json
    (a field the record does not publish is written «مش منشورة على صفحة المنتج»);
  * the copied note block is emptied — no invented replacement.
Pages with no record are listed and left alone.
"""
import glob, html, importlib.util, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = '--apply' in sys.argv
SIGNATURE = ('OriginOS', 'Unisoc T7225', '5150 مللي أمبير')
TABLE_RE = re.compile(r'<table class="cmp(?: spec)?"><tbody>.*?</tbody></table>', re.S)
NOTE_RE = re.compile(r'(<!-- note:start -->).*?(<!-- note:end -->)', re.S)


def _bpb():
    sp = importlib.util.spec_from_file_location('bpb', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build-phones-brands.py'))
    mod = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(mod)
    return mod


def load_records():
    recs = {}
    for p in glob.glob(os.path.join(ROOT, 'build', 'data', 'section-*.json')):
        section = os.path.basename(p).replace('section-', '').replace('.json', '')
        try:
            data = json.load(open(p, encoding='utf-8'))
        except Exception:
            continue
        if isinstance(data, list):
            for r in data:
                if isinstance(r, dict) and r.get('slug'):
                    recs[(section, r['slug'])] = r
    return recs


def main():
    recs = load_records()
    fixed = missing = 0
    for page_path in sorted(glob.glob(os.path.join(ROOT, 'prices', '*', '*.html'))):
        rel = os.path.relpath(page_path, ROOT)
        parts = rel.split('/')
        if len(parts) != 3 or parts[2] == 'index.html' or parts[1] == 'mobiles':
            continue
        page = open(page_path, encoding='utf-8').read()
        noisy = 'اختار من الفئات' in page or 'MPN' in page
        if not (any(sig in page for sig in SIGNATURE) or noisy):
            continue
        rec = recs.get((parts[1], parts[2][:-len('.html')]))
        if not rec:
            print('no record, left alone:', rel)
            missing += 1
            continue
        rows = _bpb().spec_rows(rec.get('specs', []))
        table = '<table class="cmp spec"><tbody>' + ''.join(
            '<tr><th>%s</th><td>%s</td></tr>' % (html.escape(k), html.escape(v)) for k, v in rows) + '</tbody></table>'
        new = TABLE_RE.sub(table, page, count=1)
        new = NOTE_RE.sub(lambda m: m.group(1) + m.group(2), new, count=1)
        if new != page:
            fixed += 1
            print(('fixed ' if APPLY else 'would fix ') + rel)
            if APPLY:
                open(page_path, 'w', encoding='utf-8').write(new)
    print('%d pages %s · %d without a record' % (fixed, 'fixed' if APPLY else 'would be fixed', missing))


if __name__ == '__main__':
    main()
